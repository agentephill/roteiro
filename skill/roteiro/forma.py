#!/usr/bin/env python3
# Numbers for the "form" of a short video, and the delivery helpers.
#   python3 forma.py plan <dur> <beats.txt> [min_frames]       frame times, one per line
#   python3 forma.py poucos <dur> <cuts.txt>                    exit 0 if there are too few cuts for the duration
#   python3 forma.py precisa-pausas <folder>                    exit 0 if silencedetect found no pause inside the speech
#   python3 forma.py beats <folder>                             writes beats.txt/beats.json (cuts, soft cuts, text changes)
#   python3 forma.py layout <width> <height>                    tile width, columns, rows
#   python3 forma.py metrics <folder>                           writes metrics.json and ocr.txt, prints a summary
#   python3 forma.py tempo <metrics.json> <fala.txt> [--srt out.srt]   does the new script fit?
#   python3 forma.py html <entrega.md> <fala.txt> <out.html>    phone page with a teleprompter
#   python3 forma.py ia <roteiro>                               lines that sound written by an AI (exit 1 if any)
#   python3 forma.py revisa <roteiro> [metrics.json]            beat-by-beat review of a script (exit 1 if issues)
#   python3 forma.py nome <folder> <text> [--data] [.ext ...]   safe, new file name (no overwrite)
#   python3 forma.py caminho <path as pasted>                   un-escape a dragged/pasted path
import datetime
import html as H
import json
import math
import os
import re
import statistics
import sys
import unicodedata
import urllib.parse

DEFAULT_WPS = 2.5  # typical speaking pace, used when the reference has no usable speech
MAX_FRAMES = 22
WORD = re.compile(r"[^\W_]+")
TAG = re.compile(r"\[[^\]]*\]|\([^)]*\)|[♪♫]")
# stock lines whisper invents on music or silence
HALLUCINATIONS = [
    "amara.org", "legendas pela comunidade", "legenda adriana zanotto", "obrigado por assistir",
    "obrigada por assistir", "inscreva-se no canal", "se inscreva no canal", "thanks for watching",
    "thank you for watching", "please subscribe", "subtitles by", "gracias por ver",
    "subtítulos realizados por", "sous-titres réalisés", "продолжение следует", "субтитры",
    "редактор субтитров", "untertitel im auftrag", "字幕",
]


def num(x, nd=1):
    return None if x is None else round(float(x), nd)


def words(text):
    return WORD.findall(TAG.sub(" ", text))


# ---------- plan: which frames to grab ----------
def read_cuts(path, dur):
    cuts = []
    try:
        for tok in open(path, encoding="utf-8").read().split():
            t = float(tok)
            if 0.2 < t < dur - 0.2 and (not cuts or t - cuts[-1] >= 0.3):
                cuts.append(t)
    except (OSError, ValueError):
        pass
    return cuts


def cmd_plan(dur, cuts_path, min_frames="10"):
    dur = float(dur)
    n_min = max(2, int(min_frames))
    cuts = read_cuts(cuts_path, dur)
    bounds = [0.0] + cuts + [dur]
    spacing = max(dur / n_min, 3.0)
    mids = []  # one frame per shot; long shots (talking head) get one every `spacing` seconds
    for a, b in zip(bounds, bounds[1:]):
        k = max(1, round((b - a) / spacing))
        mids += [a + (b - a) * (i + 0.5) / k for i in range(k)]
    room = MAX_FRAMES - 2
    if len(mids) > room:  # many shots: keep an even spread of them
        mids = [mids[round(i * (len(mids) - 1) / (room - 1))] for i in range(room)]
    times = [0.0] + mids + [max(dur - 0.1, 0.0)]
    out = []
    for t in sorted(times):
        if not out or t - out[-1] >= 0.4:
            out.append(t)
    if out[-1] < dur - 1.0:
        out.append(max(dur - 0.1, 0.0))
    for t in out[:MAX_FRAMES]:
        print(f"{t:.2f}")


def cmd_layout(w, h, rotation="0"):
    w, h = int(w), int(h)
    try:
        if round(abs(float(rotation))) % 180 == 90:  # display matrix turns it: swap
            w, h = h, w
    except ValueError:
        pass
    if w > h * 1.2:      # landscape
        print(640, 3, 4)
    elif h > w * 1.2:    # vertical (reels)
        print(360, 4, 3)
    else:                # square
        print(480, 4, 3)


# ---------- metrics ----------
def parse_srt(path):
    segs = []
    try:
        blocks = re.split(r"\n\s*\n", open(path, encoding="utf-8").read().strip())
    except OSError:
        return segs
    ts = re.compile(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)")
    for b in blocks:
        m = ts.search(b)
        if not m:
            continue
        g = [int(x) for x in m.groups()]
        a = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000
        e = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000
        text = " ".join(b[m.end():].split())
        segs.append((a, e, text))
    return segs


def transcript_check(segs, dur, raw_text):
    reasons = []
    low = raw_text.lower()
    w = words(raw_text)
    hits = sorted({h for h in HALLUCINATIONS if h in low})
    # a real video can end with "obrigado por assistir": only flag the stock lines when they
    # are most of the text, or when there is almost no speech around them
    stock = sum(low.count(h) * max(len(words(h)), 1) for h in hits)
    if hits and (stock >= 0.5 * max(len(w), 1) or (dur >= 6 and len(w) / dur < 0.6)):
        reasons.append("frase típica de alucinação do whisper: " + ", ".join(hits))
    texts = [s[2].strip().lower() for s in segs if s[2].strip()]
    run = best = 1
    for a, b in zip(texts, texts[1:]):
        run = run + 1 if a == b else 1
        best = max(best, run)
    if best >= 3:
        reasons.append("a mesma frase se repete %d vezes seguidas" % best)
    tags = len(TAG.findall(raw_text))
    if dur >= 6 and len(w) / dur < 0.6:
        reasons.append("só %.2f palavras por segundo: provavelmente música ou quase sem fala" % (len(w) / dur))
    if tags and tags >= len(w) / 3:
        reasons.append("muitas marcas de música/ruído")
    return reasons


def parse_silences(path):
    out, start = [], None
    try:
        for line in open(path, encoding="utf-8", errors="replace"):
            m = re.search(r"silence_start:\s*(-?[\d.]+)", line)
            if m:
                start = max(float(m.group(1)), 0.0)
            m = re.search(r"silence_end:\s*([\d.]+)", line)
            if m and start is not None:
                out.append((start, float(m.group(1))))
                start = None
    except OSError:
        return []
    if start is not None:
        out.append((start, float("inf")))  # silence that runs to the end
    return out


def first_sentence_end(segs, silences):
    """Whisper segments are not sentences: find the first sentence mark, place it by word share
    inside its segment, then snap it to the nearest measured pause."""
    for a, b, t in segs:
        toks = t.split()
        n = len(words(t))
        if not n:
            continue
        k = 0
        for tok in toks:
            k += len(words(tok))
            if re.search(r"[.!?…。！？]$", tok):
                est = a + (b - a) * k / n
                # whisper often ends a segment after the pause: snap to a pause that contains the
                # estimate, ends just before it, or starts within 1 s of it
                near = [(s, e) for s, e in silences if s - 1.0 <= est <= min(e, s + 30) + 0.3]
                dist = lambda p: 0 if p[0] <= est <= p[1] else min(abs(est - p[0]), abs(est - p[1]))
                return min(near, key=dist)[0] if near else est
    first = next(((a, b) for a, b, t in segs if words(t)), None)
    return first[1] if first else None


def parse_loudness(path):
    per, integ = {}, None
    rx = re.compile(r"t:\s*([\d.]+)\s.*?M:\s*(-?[\d.]+|-inf|nan)", re.I)
    try:
        for line in open(path, encoding="utf-8", errors="replace"):
            m = rx.search(line)
            if m:
                t = float(m.group(1))
                try:
                    v = float(m.group(2))
                except ValueError:
                    v = -70.0
                v = max(v, -70.0) if v == v else -70.0
                per.setdefault(int(max(t - 0.05, 0)), []).append(v)
            m2 = re.search(r"^\s*I:\s*(-?[\d.]+)\s*LUFS", line)
            if m2:
                integ = float(m2.group(1))
    except OSError:
        return None
    if not per:
        return None
    curve = [round(sum(per[s]) / len(per[s])) for s in range(max(per) + 1) if s in per]
    loud = sorted(range(len(curve)), key=lambda s: -curve[s])[:3]
    quiet = sorted(range(len(curve)), key=lambda s: curve[s])[:3]
    return {"integrated_lufs": num(integ), "per_second_lufs": curve,
            "loudest_seconds": sorted(loud), "quietest_seconds": sorted(quiet)}


def read_kv(path):
    kv = {}
    try:
        for line in open(path, encoding="utf-8"):
            if "=" in line:
                k, v = line.rstrip("\n").split("=", 1)
                kv[k] = v
    except OSError:
        pass
    return kv


def format_ocr(raw_path, frames):
    """raw: '<frame path>\t<text>' lines -> '[a-b s] text' lines, merging repeats."""
    by_file = {}
    try:
        for line in open(raw_path, encoding="utf-8", errors="replace"):
            if "\t" in line:
                f, t = line.rstrip("\n").split("\t", 1)
                t = " ".join(t.split())
                if t:
                    by_file.setdefault(os.path.basename(f), []).append(t)
    except OSError:
        return None, 0
    seen = {}   # text -> [first, last]
    order = []
    for name, t in frames:
        for txt in by_file.get(name, []):
            key = txt.lower()
            if key in seen:
                seen[key][1] = t
            else:
                seen[key] = [t, t, txt]
                order.append(key)
    lines = []
    for k in order:
        a, b, txt = seen[k]
        span = f"{a:.1f}s" if abs(b - a) < 0.05 else f"{a:.1f}-{b:.1f}s"
        lines.append(f"[{span}] {txt}")
    return lines, len(by_file)


# ---------- beats: where the video changes, also when there is no hard cut ----------
STRENGTH = {"corte": 3, "corte suave": 2, "texto": 1}


def few_cuts(dur, n):
    return n < dur / 6.0          # on average, a shot longer than 6 s


def cmd_poucos(dur, cuts_path):
    dur = float(dur)
    return 0 if few_cuts(dur, len(read_cuts(cuts_path, dur))) else 1


def norm_words(text):
    t = unicodedata.normalize("NFKD", text.casefold())
    return [w for w in words("".join(c for c in t if not unicodedata.combining(c)))]


def jaccard(a, b):
    if not a and not b:
        return 1.0
    return len(a & b) / len(a | b)


def text_beats(raw_path, n_frames, step, dur):
    """Times where the text on screen changes to a new text that stays at least 1 s."""
    states = [frozenset() for _ in range(n_frames)]
    texts = ["" for _ in range(n_frames)]
    try:
        for line in open(raw_path, encoding="utf-8", errors="replace"):
            if "\t" not in line:
                continue
            f, t = line.rstrip("\n").split("\t", 1)
            m = re.match(r"(\d+)", os.path.basename(f))
            if m and 1 <= int(m.group(1)) <= n_frames:
                k = int(m.group(1)) - 1
                states[k] = states[k] | frozenset(norm_words(t))
                texts[k] = (texts[k] + " " + " ".join(t.split())).strip()
    except OSError:
        return []
    groups = []   # [start index, end index, state, text]
    for k, st in enumerate(states):
        if groups and jaccard(groups[-1][2], st) >= 0.5:
            groups[-1][1] = k
        else:
            groups.append([k, k, st, texts[k]])
    stable = [g for g in groups if g[1] - g[0] + 1 >= max(2, round(1.0 / step))]
    out, prev = [], None
    for g in stable:
        t = g[0] * step
        if g[2] and prev is not None and jaccard(prev, g[2]) < 0.5 and 0.5 < t < dur - 0.5:
            out.append((t, g[3], g[2]))
        if g[2]:
            prev = g[2]
        elif prev is None:
            prev = frozenset()
    return out


def cmd_beats(folder):
    j = lambda *p: os.path.join(folder, *p)
    info = read_kv(j("info.txt"))
    dur = float(info.get("duration", "0") or 0)
    cuts = read_cuts(j("cuts.txt"), dur)
    res = {"fallback": False, "method": "cortes (mudança de imagem)", "list": []}
    found = [(t, "corte", "") for t in cuts]
    if few_cuts(dur, len(cuts)):
        res["fallback"] = True
        res["reason"] = f"só {len(cuts)} corte(s) em {dur:.1f}s: procurei cortes suaves e mudanças do texto na tela"
        found += [(t, "corte suave", "") for t in read_cuts(j("soft.txt"), dur)]
        n = int(info.get("dense_frames", "0") or 0)
        step = float(info.get("dense_step", "0.5") or 0.5)
        tb = text_beats(j("dense.raw"), n, step, dur) if n else []
        if not n:
            res["note"] = "sem leitura densa do texto na tela (leitor de texto indisponível)"
        try:
            spoken = set(norm_words(open(j("transcript.txt"), encoding="utf-8").read()))
        except OSError:
            spoken = set()
        if len(tb) >= 4 and spoken:
            gaps = [b[0] - a[0] for a, b in zip(tb, tb[1:])]
            like = sum(1 for _, _, st in tb if st and len(st & spoken) / len(st) >= 0.6)
            if statistics.median(gaps) < 2.0 and like >= 0.7 * len(tb):
                res["note"] = "o texto na tela parece legenda da fala (muda a cada poucas palavras): não usei como batida"
                tb = []
        found += [(t, "texto", txt) for t, txt, _ in tb]   # txt: quick rough reading, see ocr.txt
        used = sorted({by for _, by, _ in found}, key=lambda b: -STRENGTH[b])
        names = {"corte": "cortes", "corte suave": "cortes suaves (mudança de imagem menor)",
                 "texto": f"mudança do texto na tela (lido a cada {step:g} s)"}
        res["method"] = " + ".join(names[b] for b in used) if used else "nenhuma mudança encontrada: um plano só"
    beats = []
    for t, by, txt in sorted(found):
        if beats and t - beats[-1]["t"] < 0.6:
            if STRENGTH[by] > STRENGTH[beats[-1]["by"]]:
                beats[-1] = {"t": t, "by": by, "text": txt}
            continue
        beats.append({"t": t, "by": by, "text": txt})
    res["list"] = [{"t": num(b["t"]), "by": b["by"], **({"text_rough": b["text"][:80]} if b["text"] else {})} for b in beats]
    with open(j("beats.txt"), "w", encoding="utf-8") as f:
        f.write("".join(f"{b['t']:.2f}\n" for b in beats))
    with open(j("beats.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False)


# ---------- pauses when music hides the silences ----------
def speech_span(segs):
    real = [s for s in segs if words(s[2])]
    return (real[0][0], real[-1][1]) if real else None


def cmd_precisa_pausas(folder):
    segs = parse_srt(os.path.join(folder, "transcript.srt"))
    span = speech_span(segs)
    if not span or sum(len(words(s[2])) for s in segs) < 8:
        return 1
    inside = [x for x in parse_silences(os.path.join(folder, "silence.log")) if span[0] + 0.2 < x[0] and x[1] < span[1] - 0.2]
    return 1 if inside else 0


def word_gap_pauses(path):
    """Pauses from whisper's word timing (DTW): a gap of 0.75 s or more between two words."""
    try:
        jd = json.load(open(path, encoding="utf-8"))
    except (OSError, ValueError):
        return None
    pts = []
    for seg in jd.get("transcription", []):
        for tk in seg.get("tokens", []):
            t = tk.get("t_dtw", -1)
            if t is None or t < 0 or tk.get("text", "").startswith("[_") or not words(tk.get("text", "")):
                continue
            pts.append(t / 100.0)
    if len(pts) < 4:
        return None
    out = []
    for a, b in zip(pts, pts[1:]):
        if b - a >= 0.75:
            s0, e0 = a + 0.25, b - 0.1
            if e0 - s0 >= 0.4:
                out.append((s0, e0))
    return out


def srt_gap_pauses(segs):
    real = [s for s in segs if words(s[2])]
    return [(a[1], b[0]) for a, b in zip(real, real[1:]) if b[0] - a[1] >= 0.4]


def cmd_metrics(folder):
    j = lambda *p: os.path.join(folder, *p)
    info = read_kv(j("info.txt"))
    dur = float(info.get("duration", "0") or 0)
    cuts = read_cuts(j("cuts.txt"), dur)
    bounds = [0.0] + cuts + [dur]
    shots = [b - a for a, b in zip(bounds, bounds[1:])]
    frames = []
    for line in open(j("frames", "index.txt"), encoding="utf-8"):
        name, t = line.split()
        frames.append((name, float(t)))

    m = {"duration_s": num(dur), "source": {k: info[k] for k in ("url", "likes", "views") if info.get(k)}}
    m["shots"] = {
        "count": len(shots), "cuts_s": [num(c) for c in cuts],
        "median_s": num(statistics.median(shots)), "average_s": num(sum(shots) / len(shots)),
        "shortest_s": num(min(shots)), "longest_s": num(max(shots)),
    }
    try:
        bj = json.load(open(j("beats.json"), encoding="utf-8"))
    except (OSError, ValueError):
        bj = {"fallback": False, "method": "cortes (mudança de imagem)", "list": [{"t": num(c), "by": "corte"} for c in cuts]}
    bt = [b["t"] for b in bj["list"]]
    parts = [b - a for a, b in zip([0.0] + bt, bt + [dur])]
    bj.update({"count": len(parts), "times_s": bt, "median_s": num(statistics.median(parts)),
               "average_s": num(sum(parts) / len(parts))})
    m["beats"] = bj

    # speech
    status = info.get("transcript", "missing")
    segs = parse_srt(j("transcript.srt")) if status == "ok" else []
    raw = ""
    if status == "ok":
        try:
            raw = open(j("transcript.txt"), encoding="utf-8").read()
        except OSError:
            status = "missing"
    lang = None
    try:
        mm = re.search(r"auto-detected language:\s*([a-z]{2,3})", open(j("whisper.log"), encoding="utf-8", errors="replace").read())
        lang = mm.group(1) if mm else None
    except OSError:
        pass
    silences = parse_silences(j("silence.log"))
    sp = {"status": status, "language": lang}
    if status == "ok":
        reasons = transcript_check(segs, dur, raw)
        real = [s for s in segs if words(s[2])]
        n = len(words(raw))
        sp.update({"reliable": not reasons, "unreliable_reasons": reasons, "words": n})
        if real:
            a, b = real[0][0], real[-1][1]
            for s0, e0 in silences:  # whisper rounds the edges: trust the measured silence
                if s0 <= 0.1 and a <= e0 < real[0][1]:
                    a = e0
                if e0 >= dur - 0.1 and a < s0 < b:
                    b = s0
            a, b = max(a, 0.0), min(b, dur) if dur else b
            sp.update({"starts_s": num(a), "ends_s": num(b),
                       "wps_talking": num(n / (b - a), 2) if b > a else None,
                       "wps_overall": num(n / dur, 2) if dur else None})
        else:
            tags = sorted({t.strip() for t in TAG.findall(raw) if t.strip()})
            sp["reliable"] = False
            sp["unreliable_reasons"] = ["o whisper rodou e não ouviu nenhuma palavra"
                                        + (" (só marcou: " + ", ".join(tags[:3]) + ")" if tags else "")]
    elif status == "no-audio":
        sp["note"] = "o vídeo não tem faixa de áudio"
    else:
        sp["note"] = info.get("transcript_note", "transcrição indisponível")
    m["speech"] = sp

    span = (sp["starts_s"], sp["ends_s"]) if sp.get("reliable") and sp.get("starts_s") is not None else None
    pauses = [(a, e) for a, e in silences if span and a > span[0] and e < span[1]]
    method = "silencedetect (silêncio no áudio)"
    if span and not pauses:
        wg = word_gap_pauses(j("words.json"))
        if wg:
            pauses = [(a, e) for a, e in wg if span[0] <= a and e <= span[1] + 0.3]
            method = ("tempo das palavras do whisper: o áudio não tem silêncio (provavelmente música sob a voz), "
                      "então medi os intervalos entre palavras")
        else:
            pauses = srt_gap_pauses(segs)
            method = ("intervalos entre as frases da transcrição (aproximado): o áudio não tem silêncio "
                      "(provavelmente música sob a voz)")
    m["pauses"] = {"min_len_s": 0.4, "method": method, "count": len(pauses),
                   "total_s": num(sum(e - s for s, e in pauses)),
                   "longest_s": num(max((e - s for s, e in pauses), default=0)),
                   "list": [[num(s), num(e)] for s, e in pauses][:30]}
    if span and not pauses and not method.startswith("silencedetect"):
        m["pauses"].update({"count": None, "note": "pausas não medidas: a música sob a voz esconde o silêncio e a "
                                                    "transcrição não tem intervalos entre as frases"})
    if not span:
        m["pauses"] = {"count": None, "note": "sem fala confiável: pausas não medidas"}

    # hook
    first_sentence = first_sentence_end(segs, silences + (pauses if span else []))
    m["hook"] = {"first_cut_s": num(cuts[0]) if cuts else None,
                 "first_beat_s": bt[0] if bt else None,
                 "first_sentence_ends_s": num(first_sentence) if sp.get("reliable") else None}
    m["loudness"] = parse_loudness(j("ebur.log"))
    # editing: do the cuts land in a pause of the voice (cutting on the breath)?
    if span and pauses and bt:
        inside = [t for t in bt if span[0] < t < span[1]]
        on = [t for t in inside if any(a - 0.25 <= t <= e + 0.25 for a, e in pauses)]
        if inside:
            m["beats"]["on_pauses"] = {"count": len(on), "of": len(inside)}

    ocr, with_text = format_ocr(j("ocr.raw"), frames)
    if ocr is None:
        m["onscreen_text"] = {"status": info.get("ocr", "indisponível")}
    else:
        with open(j("ocr.txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(ocr) + ("\n" if ocr else ""))
        m["onscreen_text"] = {"status": "ok", "lines": len(ocr), "frames_with_text": with_text}
        spoken = set(norm_words(raw)) if sp.get("reliable") else set()
        if ocr and spoken:
            # captions put most of the speech on screen; titles and highlights put a few key words
            shown = set(norm_words(" ".join(re.sub(r"^\[[^\]]*\]\s*", "", x) for x in ocr)))
            cov = len(shown & spoken) / len(spoken)
            m["onscreen_text"]["speech_on_screen"] = round(cov, 2)
            m["onscreen_text"]["kind"] = ("legenda da fala" if cov >= 0.6 else
                                          "títulos e destaques" if cov <= 0.35 else "misto: legenda e destaques")
    m["frames"] = {"count": len(frames), "times_s": [num(t) for _, t in frames]}

    with open(j("metrics.json"), "w", encoding="utf-8") as f:
        json.dump(m, f, ensure_ascii=False, indent=1)

    # summary for the reader
    s = m["shots"]
    print(f"--- duration: {m['duration_s']}s")
    print("--- forma em números")
    print(f"shots: {s['count']} | median {s['median_s']}s | average {s['average_s']}s | shortest {s['shortest_s']}s | longest {s['longest_s']}s")
    print("hard cuts at (s):", " ".join(f"{c}" for c in s["cuts_s"]) or "none")
    B = m["beats"]
    if B["fallback"]:
        print(f"beats (structure, use these): {B['count']} parts | median {B['median_s']}s | method: {B['method']}")
        print("  " + (B.get("reason") or "") + (" | " + B["note"] if B.get("note") else ""))
        if B["list"]:
            print("  at " + " ".join(f"{b['t']}({b['by']}{': ' + b['text_rough'][:30] if b.get('text_rough') else ''})" for b in B["list"][:20])
                  + ("  [rough quick reading; the exact text is in the on-screen text below]" if any(b.get("text_rough") for b in B["list"]) else ""))
    hk = m["hook"]
    print(f"hook: first cut at {str(hk['first_cut_s']) + 's' if hk['first_cut_s'] is not None else 'none'}"
          + (f" | first beat at {hk['first_beat_s']}s" if B["fallback"] and hk["first_beat_s"] is not None else "")
          + f" | first sentence ends at {hk['first_sentence_ends_s'] if hk['first_sentence_ends_s'] is not None else '?'}s")
    if sp.get("status") == "ok" and not sp.get("reliable"):
        print("speech: NOT RELIABLE: " + "; ".join(sp["unreliable_reasons"]))
    elif sp.get("status") == "ok" and sp.get("starts_s") is not None:
        print(f"speech: starts at {sp['starts_s']}s, ends at {sp['ends_s']}s | {sp['words']} words | "
              f"{sp['wps_talking']} words/s while talking | {sp['wps_overall']} words/s overall | language: {sp['language'] or '?'}")
    else:
        print("speech:", sp.get("note") or "; ".join(sp.get("unreliable_reasons", [])) or "none")
    p = m["pauses"]
    if span and p.get("note"):
        print("pauses: " + p["note"])
    elif span:
        print(f"pauses (>= 0.4s, inside the speech): {p['count']} | total {p['total_s']}s | longest {p['longest_s']}s"
              + (" | at " + " ".join(f"{a}-{b}" for a, b in p["list"][:8]) if p["list"] else ""))
        if not p["method"].startswith("silencedetect"):
            print("  measured by: " + p["method"])
    L = m["loudness"]
    if L:
        print(f"loudness (LUFS, momentary, per second): {' '.join(str(v) for v in L['per_second_lufs'])}")
        print(f"  integrated {L['integrated_lufs']} LUFS | loudest seconds {L['loudest_seconds']} | quietest {L['quietest_seconds']}")
    op = m["beats"].get("on_pauses")
    if op:
        print(f"editing: {op['count']} of {op['of']} cuts/beats inside the speech land in a pause (cut on the breath)")
    ot = m.get("onscreen_text", {})
    if ot.get("kind"):
        print(f"on-screen text: {ot['lines']} lines, kind: {ot['kind']}")
    print(f"frames: {len(frames)} from 0.0s to {frames[-1][1]:.1f}s (video ends at {dur:.1f}s)")


# ---------- delivery: timing check and .srt ----------
def srt_time(t):
    ms = int(round(t * 1000))
    return "%02d:%02d:%02d,%03d" % (ms // 3600000, ms // 60000 % 60, ms // 1000 % 60, ms % 1000)


def cmd_tempo(metrics_path, fala_path, *rest):
    m = json.load(open(metrics_path, encoding="utf-8"))
    sp = m.get("speech", {})
    dur = float(m.get("duration_s") or 0)
    wps, lead, tail, note = sp.get("wps_talking"), sp.get("starts_s"), None, ""
    if sp.get("reliable") and wps and lead is not None:
        tail = max(dur - float(sp.get("ends_s") or dur), 0.0)
    else:
        wps, lead, tail = DEFAULT_WPS, 0.5, 1.0
        note = f" (a referência não tem fala confiável: usei {DEFAULT_WPS} palavras/s)"
    lines = [ln.strip() for ln in open(fala_path, encoding="utf-8") if words(ln)]
    n = sum(len(words(ln)) for ln in lines)
    est = lead + n / wps + tail
    print(f"roteiro: {n} palavras | ritmo da referência: {wps} palavras/s{note}")
    print(f"tempo estimado: {est:.1f}s | referência: {dur:.1f}s")
    if est > dur * 1.10:
        cut = math.ceil((est - dur) * wps)
        print(f"NÃO CABE: passa {est - dur:.1f}s. Corte ~{cut} palavras (fica com ~{max(n - cut, 0)}).")
        status = 2
    elif dur and est < dur * 0.75:
        print(f"cabe, mas sobra {dur - est:.1f}s: pode acrescentar ~{int((dur - est) * wps)} palavras ou segurar mais a imagem.")
        status = 0
    else:
        print("cabe: mesmo tempo da referência (margem de 10%).")
        status = 0
    if len(rest) == 2 and rest[0] == "--srt":
        out, t, i = [], lead, 1
        for ln in lines:
            w = ln.split()
            size = math.ceil(len(w) / math.ceil(len(w) / 7)) if w else 1   # even chunks of up to 7 words
            for k in range(0, len(w), size):
                chunk = " ".join(w[k:k + size])
                d = max(len(words(chunk)) / wps, 0.7)
                out.append(f"{i}\n{srt_time(t)} --> {srt_time(t + d)}\n{chunk}\n")
                t += d
                i += 1
        os.makedirs(os.path.dirname(os.path.abspath(rest[1])), exist_ok=True)
        with open(rest[1], "w", encoding="utf-8") as f:
            f.write("\n".join(out))
        print(f"legenda salva: {rest[1]}")
    return status


# ---------- delivery: phone page ----------
def inline(s):
    s = H.escape(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"`(.+?)`", r"<code>\1</code>", s)
    return s


def md_to_html(md):
    out, para, table, items = [], [], [], []

    def flush():
        if para:
            out.append("<p>" + inline(" ".join(para)) + "</p>")
            para.clear()
        if items:
            out.append("<ul>" + "".join(f"<li>{inline(i)}</li>" for i in items) + "</ul>")
            items.clear()
        if table:
            rows = [r for r in table if not re.fullmatch(r"[\s|:\-]+", r)]
            cells = [[c.strip() for c in r.strip().strip("|").split("|")] for r in rows]
            if cells:
                head = "".join(f"<th>{inline(c)}</th>" for c in cells[0])
                body = "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in cells[1:])
                out.append(f'<div class="tw"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>')
            table.clear()

    for line in md.splitlines():
        st = line.strip()
        if st.startswith("|"):
            if para or items:
                flush()
            table.append(st)
            continue
        if table:
            flush()
        if not st:
            flush()
        elif re.match(r"^#{1,3} ", st):  # "#hashtag" stays text
            flush()
            lvl = len(st) - len(st.lstrip("#"))
            out.append(f"<h{lvl}>{inline(st.lstrip('#').strip())}</h{lvl}>")
        elif re.match(r"^([-*]|\d+[.)])\s+", st):
            if para:
                flush()
            items.append(re.sub(r"^([-*]|\d+[.)])\s+", "", st))
        else:
            if items:
                flush()
            para.append(st)
    flush()
    return "\n".join(out)


PAGE = """<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title><style>
body{{font:20px/1.5 -apple-system,system-ui,sans-serif;margin:0;padding:16px 16px 96px;color:#111;background:#fff;max-width:760px;margin:auto}}
h1{{font-size:28px;line-height:1.2}}h2{{font-size:23px;margin-top:32px;border-top:1px solid #ddd;padding-top:16px}}
.tw{{overflow-x:auto}}table{{border-collapse:collapse;width:100%;font-size:18px}}
td,th{{border:1px solid #ccc;padding:8px;vertical-align:top;text-align:left}}th{{background:#f3f3f3}}
code{{background:#f3f3f3;padding:1px 4px;border-radius:4px}}
#go{{position:fixed;left:16px;right:16px;bottom:16px;font-size:22px;padding:16px;border:0;border-radius:14px;background:#111;color:#fff}}
#tp{{display:none;position:fixed;inset:0;background:#000;color:#fff;z-index:9;flex-direction:column}}
#tx{{flex:1;min-height:0;overflow-y:scroll;padding:0 6vw;font-size:var(--fs,clamp(28px,8vw,44px));line-height:1.35;font-weight:600}}
#tx p{{margin:0 0 .8em}}#tx:before{{content:'';display:block;height:35vh}}#tx:after{{content:'';display:block;height:60vh}}#bar{{display:flex;flex-wrap:wrap;gap:8px;padding:10px;background:#111}}
#bar button{{flex:1 1 26%;min-height:48px;font-size:18px;border:0;border-radius:10px;background:#333;color:#fff}}#sp{{color:#aaa;font-size:15px;align-self:center;min-width:44px;text-align:center}}
#line{{position:absolute;left:0;right:0;top:40vh;border-top:2px solid #f33;opacity:.5;pointer-events:none}}
</style></head><body>
{body}
<button id="go">Teleprompter</button>
<div id="tp"><div id="line"></div><div id="tx">{lines}</div><div id="bar">
<button id="pp">Play</button><button id="sl">Lento</button><span id="sp">1x</span><button id="fa">Rápido</button>
<button id="fm">A-</button><button id="fp">A+</button><button id="ex">Sair</button></div></div>
<script>
(function(){{var tp=document.getElementById('tp'),tx=document.getElementById('tx'),pp=document.getElementById('pp'),sp=document.getElementById('sp');
var on=false,v=1,last=0,pos=0,fs=0;
function step(t){{if(!on)return;if(last){{pos+= (t-last)/1000*40*v;tx.scrollTop=pos;if(tx.scrollTop+tx.clientHeight>=tx.scrollHeight-1){{play(false)}}}}last=t;requestAnimationFrame(step)}}
function play(x){{on=x;last=0;pos=tx.scrollTop;pp.textContent=on?'Pausa':'Play';if(on)requestAnimationFrame(step)}}
function speed(d){{v=Math.max(.25,Math.min(4,Math.round((v+d)*4)/4));sp.textContent=v+'x'}}
function font(d){{fs=fs||parseFloat(getComputedStyle(tx).fontSize);fs=Math.max(24,Math.min(96,fs+d));tx.style.setProperty('--fs',fs+'px')}}
document.getElementById('go').onclick=function(){{tp.style.display='flex';tx.scrollTop=0;pos=0}};
document.getElementById('ex').onclick=function(){{play(false);tp.style.display='none'}};
pp.onclick=function(){{play(!on)}};tx.onclick=function(){{play(!on)}};
document.getElementById('sl').onclick=function(){{speed(-.25)}};document.getElementById('fa').onclick=function(){{speed(.25)}};
document.getElementById('fm').onclick=function(){{font(-6)}};document.getElementById('fp').onclick=function(){{font(6)}};
}})();
</script></body></html>
"""


def cmd_html(md_path, fala_path, out_path):
    md = open(md_path, encoding="utf-8").read()
    title = next((ln.lstrip("#").strip() for ln in md.splitlines() if ln.startswith("# ")), "Roteiro")
    lines = "".join(f"<p>{H.escape(ln.strip())}</p>" for ln in open(fala_path, encoding="utf-8") if ln.strip())
    page = PAGE.format(title=H.escape(title), body=md_to_html(md), lines=lines)
    if re.search(r"""(src|href)\s*=\s*["']?(https?:)?//""", page, re.I):
        sys.exit("ERRO: a página não pode carregar nada de fora")
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(page)
    print(f"pagina salva: {out_path}")



# ---------- script tables (shared by "ia" and "revisa") ----------
COL_FALA = {"fala", "falas", "locucao", "narracao", "audio", "voz"}
COL_TELA = {"na tela", "texto na tela", "tela", "texto", "legenda na tela"}
COL_TEMPO = {"tempo", "tempos", "seg", "segundos", "time"}
COL_CTA_VERBS = re.compile(r"\b(coment\w*|salv\w*|segue|siga|seguir|manda|mande|envi\w*|clica|clique|link|compartilh\w*|respond\w*|marca|marque|baix\w*|inscrev\w*|chama|chame|escrev\w*|digit\w*)\b")
TABLE_SEP = re.compile(r"\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?")


def plain(text):
    t = unicodedata.normalize("NFKD", text.casefold())
    return "".join(c for c in t if not unicodedata.combining(c))


def parse_script(text):
    """-> (header, rows). header: list of normalized column names or None.
    rows: [(line number, [cells])]; text outside tables comes as one-cell rows."""
    lines = text.splitlines()
    header, rows = None, []
    for k, line in enumerate(lines):
        st = line.strip()
        if not st:
            continue
        if st.startswith("|"):
            if TABLE_SEP.fullmatch(st):
                continue
            cells = [c.strip() for c in st.strip("|").split("|")]
            nxt = lines[k + 1].strip() if k + 1 < len(lines) else ""
            if TABLE_SEP.fullmatch(nxt):
                header = [plain(re.sub(r"[*_`]", "", c)).strip() for c in cells]
                continue
            rows.append((k + 1, cells))
        else:
            if re.match(r"^#{1,6}\s", st):
                continue
            rows.append((k + 1, [re.sub(r"^([-*]|\d+[.)])\s+", "", st)]))
    return header, rows


def col_index(header, names):
    if not header:
        return None
    for i, h in enumerate(header):
        if h in names:
            return i
    return None


# ---------- "cara de IA": lines that sound machine-written (PT-BR) ----------
ADJ = set("""simples rapido rapida rapidos rapidas facil faceis pratico pratica praticos eficiente eficientes eficaz
poderoso poderosa poderosos incrivel incriveis inovador inovadora completo completa intuitivo intuitiva unico unica
moderno moderna robusto robusta seguro segura barato barata bonito bonita leve forte fortes inteligente inteligentes
criativo criativa autentico autentica transformador transformadora profundo profunda claro clara objetivo objetiva
direto direta acessivel acessiveis sustentavel escalavel personalizado personalizada automatico automatica gratuito
gratuita elegante versatil flexivel confiavel produtivo produtiva estrategico estrategica impactante relevante
envolvente consistente organizado organizada leve agil eficazes""".split())
ADJ_END = ("oso", "osa", "ivo", "iva", "vel", "veis", "ante", "ente", "ico", "ica")
NUMBERY = re.compile(r"\d|\b(dois|duas|tres|quatro|cinco|seis|sete|oito|nove|dez|onze|doze|quinze|vinte|trinta|quarenta|"
                     r"cinquenta|cem|cento|duzent\w+|trezent\w+|mil|milhao|milhoes|bilhao|metade|dobro|triplo|"
                     r"segunda|terca|quarta|quinta|sexta|sabado|domingo|janeiro|fevereiro|marco|abril|maio|junho|"
                     r"julho|agosto|setembro|outubro|novembro|dezembro|ontem|anteontem)\b|%|r\$|\[")
S = r"(?:^|(?<=[.!?:;]\s)|(?<=[.!?:;]))\W*"   # start of a sentence
IA_RULES = [
    ("abertura genérica",
     S + r"(voce ja se perguntou|ja parou (pra|para) pensar|hoje (eu )?(vou|vamos|quero) (te |lhe )?(mostrar|falar|ensinar|explicar|contar)"
         r"|neste video|nesse video|no video de hoje|(ola|oi|e ai|fala),? (pessoal|galera|gente|turma)|vamos falar (sobre|de)"
         r"|voce sabia que|nos dias (de hoje|atuais)|hoje em dia|no mundo (de hoje|atual|digital|moderno)|em um mundo (onde|em que)"
         r"|imagine (so )?(um mundo|se)|seja bem.?vind\w*|se voce (e|eh) (como eu|daqueles))\b",
     "começa como todo mundo: abra no fato, no número ou na cena"),
    ("não é só X, é Y",
     r"\bnao (e|eh|era|foi|sao|se trata|tem a ver)( so| apenas| somente| sobre| de| com)?\b[^.!?\n]{1,60}?[,;.:—–-]\s*(e|eh|era|foi|sao|se trata|tem a ver|mas sim)\b"
     r"|\bmais do que [^.!?\n]{1,40}[,;:—–-]\s*(e|eh|sao)\b",
     "contraste de manual: diga só o que é, com um exemplo"),
    ("final motivacional",
     r"\b(acredite em (voce|si)|nunca desista|nao desista|voce (e|eh) capaz|voce consegue|o ceu (e|eh) o limite"
     r"|o futuro (e|eh) (agora|seu|hoje)|transform\w+ (a )?sua vida|mud\w+ (a )?sua vida|sua jornada|nessa jornada|faca acontecer"
     r"|proximo nivel|seu sucesso|o sucesso (e|eh|esta|vem)|e lembre-?se|lembre-?se( sempre)?:|chegou a hora de|comece (hoje|agora)( mesmo)?"
     r"|o segredo (e|eh)|tudo comeca (com|quando)|so depende de voce|bora pra cima|o importante (e|eh) comecar)\b",
     "frase de efeito motivacional: termine com a ação concreta (o que comentar, salvar ou testar)"),
    ("frase equilibrada demais",
     r"\bmenos \w+,? mais \w+|\bquanto mais [^.!?\n]{1,50}?,? (mais|menos)\b|\bnao [^.!?\n]{1,50},? mas sim\b"
     r"|\bpor um lado\b[^.!?\n]{0,80}\bpor outro\b|\bnao \w+[^.!?\n]{0,25}\.\s*nao \w+[^.!?\n]{0,25}\.\s*(so|apenas)\b"
     r"|\b(e|eh) bom\b[.,;]?\s+[^.!?\n]{0,40}\b(e|eh) (melhor|otimo|ainda melhor)\b",
     "simetria de redação: fale como fala, com uma ideia por frase"),
    ("clichê de IA",
     r"\b(mergulh\w+ (fundo|de cabeca|nesse|neste)|vamos mergulhar|desvend\w+|no cenario (atual|digital)|divisor de aguas"
     r"|fica (comigo )?ate o final|e sabe o (que|melhor)|o melhor de tudo\??|spoiler:|a verdade (e|eh) que|sem mais delongas|em resumo"
     r"|em suma|(e|eh) importante (lembrar|ressaltar|destacar|notar)|vale (ressaltar|lembrar|destacar)|dito isso|alem disso"
     r"|ninguem (te )?conta|o que ninguem (te )?(fala|diz)|isso muda tudo|game.?changer|a chave (e|eh|para)|eleva\w* (o|a|seu|sua)"
     r"|potencializ\w+|alavanc\w+|revolucion\w+|de forma (simples|rapida|eficiente|pratica|eficaz))\b",
     "palavra de texto gerado: troque pelo jeito que você falaria"),
]
VAGUE = re.compile(
    r"\b(muito mais|muitas pessoas|muita gente|a maioria (das pessoas|de voces)?|varios|varias|diversos|diversas|inumer\w+"
    r"|resultados (incriveis|absurdos|surreais|reais)|muito tempo|muito dinheiro|economiz\w+ (tempo|dinheiro|horas)"
    r"|aument\w+ (suas|as|seu|o|sua|a|minhas|meus|meu|minha|nossas|nossos|nosso|nossa|tuas|teus) (vendas|resultados|engajamento|alcance|produtividade|faturamento|seguidores)"
    r"|mud\w+ o jogo|transform\w+|otimiz\w+|turbin\w+|incrive(l|is)|absurd\w+|surreal|poderos\w+|extraordinari\w+"
    r"|em pouco tempo|rapidinho|sem esforco|qualquer pessoa|todo mundo|mais rapido|muito melhor|mais facil)\b")


def three_adjectives(t):
    pats = [r"\b(?:mais )?([a-z]+),\s+(?:mais )?([a-z]+),?\s+e\s+(?:mais )?([a-z]+)\b",
            r"\b([a-z]+)\.\s+([a-z]+)\.\s+(?:e\s+)?([a-z]+)\b"]
    for p in pats:
        for m in re.finditer(p, t):
            ws = m.groups()
            adj = sum(1 for w in ws if w in ADJ or (len(w) > 4 and w.endswith(ADJ_END)))
            if adj >= 2 and all(len(w) > 2 for w in ws):
                return m.group(0)
    return None


def ia_flags(text):
    """[(rule, excerpt, tip)] for one line or cell of spoken or on-screen text."""
    if not text.strip():
        return []
    t = plain(text)
    out = []
    for name, rx, tip in IA_RULES:
        m = re.search(rx, t)
        if m:
            out.append((name, m.group(0).strip(" ,.;:"), tip))
    tri = three_adjectives(t)
    if tri:
        out.append(("lista de três adjetivos", tri, "três adjetivos soam como folheto: fique com um e mostre a prova"))
    v = VAGUE.search(t)
    if v and not NUMBERY.search(t):
        out.append(("afirmação vaga", v.group(0), "sem número, nome ou prova: diga quanto, quem ou quando (ou deixe [teu número aqui])"))
    if "—" in text:
        out.append(("travessão", "—", "travessão longo é marca de texto escrito: na fala, use ponto ou vírgula"))
    return out


def ia_units(text):
    """(line, column label, text) to check: in a script table only the speech and on-screen columns."""
    header, rows = parse_script(text)
    ifala, itela = col_index(header, COL_FALA), col_index(header, COL_TELA)
    for n, cells in rows:
        if len(cells) == 1:
            yield n, "", cells[0]
            continue
        if ifala is not None or itela is not None:
            for i, lab in ((ifala, "fala"), (itela, "na tela")):
                if i is not None and i < len(cells):
                    yield n, lab, cells[i]
        else:
            for c in cells:
                if not TIME_RANGE.match(c.strip()):
                    yield n, "", c


TIME_RANGE = re.compile(r"^\s*(\d+(?:[.,]\d+)?)\s*s?\s*(?:-|–|—|a|ate)\s*(\d+(?:[.,]\d+)?)\s*s?\s*$", re.I)


def cmd_ia(path):
    found = 0
    for n, lab, txt in ia_units(open(path, encoding="utf-8").read()):
        for name, exc, tip in ia_flags(txt):
            found += 1
            print(f"linha {n}{' (' + lab + ')' if lab else ''} [{name}]: \"{exc}\" -> {tip}")
    if found:
        print(f"{found} marca(s) de texto de IA para reescrever")
        return 1
    print("ok: nenhuma marca de texto de IA")
    return 0


# ---------- review mode: score a script beat by beat ----------
def ref_numbers(metrics_path):
    if not metrics_path:
        return {}
    m = json.load(open(metrics_path, encoding="utf-8"))
    sp = m.get("speech", {})
    r = {"duration": m.get("duration_s"), "beats": (m.get("beats") or {}).get("count") or (m.get("shots") or {}).get("count"),
         "onscreen": ((m.get("onscreen_text") or {}).get("lines") or 0) > 0}
    if sp.get("reliable") and sp.get("wps_talking"):
        r.update({"wps": sp["wps_talking"], "first_sentence": (m.get("hook") or {}).get("first_sentence_ends_s"),
                  "lead": sp.get("starts_s") or 0.0})
    return r


def cmd_revisa(path, metrics_path=None):
    ref = ref_numbers(metrics_path)
    wps = ref.get("wps") or DEFAULT_WPS
    header, rows = parse_script(open(path, encoding="utf-8").read())
    ifala, itela, itempo = col_index(header, COL_FALA), col_index(header, COL_TELA), col_index(header, COL_TEMPO)
    beats = []
    for n, cells in rows:
        if header and len(cells) > 1:
            get = lambda i: cells[i] if i is not None and i < len(cells) else ""
            fala = get(ifala) if ifala is not None else " ".join(c for c in cells if not TIME_RANGE.match(c))
            beats.append({"line": n, "time": get(itempo), "fala": fala, "tela": get(itela), "has_tela": itela is not None})
        elif not header:
            beats.append({"line": n, "time": "", "fala": cells[0], "tela": "", "has_tela": False})
    beats = [b for b in beats if words(b["fala"]) or words(b["tela"])]
    if not beats:
        print("ERRO: não achei falas no roteiro (use a tabela Tempo | Fala | Na tela | Corte, ou uma fala por linha)")
        return 2
    total_words = sum(len(words(b["fala"])) for b in beats)
    all_text = " ".join(b["fala"] + " " + b["tela"] for b in beats)
    print(f"revisão: {len(beats)} batida(s), {total_words} palavras faladas"
          + (f" | referência: {ref['duration']}s, {ref.get('beats')} batidas, {wps} palavras/s" if ref else " | sem referência: ritmo padrão de 2.5 palavras/s"))
    clock, scores, n_issues = ref.get("lead", 0.0), [], 0
    for k, b in enumerate(beats):
        issues = []
        nw = len(words(b["fala"]))
        m = TIME_RANGE.match(b["time"] or "")
        a, e = (float(m.group(1).replace(",", ".")), float(m.group(2).replace(",", "."))) if m else (clock, clock + nw / wps)
        need = nw / wps
        if m and e > a and nw and need > (e - a) * 1.25 + 0.3:
            issues.append(f"fala longa pro tempo ({nw} palavras em {e - a:g}s; no ritmo da referência precisa de {need:.1f}s)")
        if m and e - a >= 4 and nw < (e - a) * wps * 0.35 and not words(b["tela"]):
            issues.append("tempo quase sem fala e sem texto na tela: corte ou mostre algo")
        for name, exc, tip in ia_flags(b["fala"]) + ia_flags(b["tela"]):
            issues.append(f"cara de IA [{name}] \"{exc}\": {tip}")
        for sent in re.split(r"(?<=[.!?])\s+", b["fala"]):
            if len(words(sent)) > 16:
                issues.append(f"frase longa ({len(words(sent))} palavras): quebre em duas")
                break
        if b["has_tela"] and ref.get("onscreen") and not words(b["tela"]):
            issues.append("sem texto na tela (a referência usa texto em toda batida importante)")
        if k == 0:
            hook_txt = b["fala"] + " " + b["tela"]
            if not (NUMBERY.search(plain(hook_txt)) or re.search(r"(?<=\w )[A-ZÁÉÍÓÚÂÊÔÃÕÇ][a-záéíóúâêôãõç]+", hook_txt)):
                issues.append("gancho sem nada específico (número, nome, data ou objeto que dê pra ver)")
            first = re.split(r"(?<=[.!?])\s+", b["fala"].strip())[0] if b["fala"].strip() else ""
            t_first = ref.get("lead", 0.0) + len(words(first)) / wps
            if ref.get("first_sentence") and t_first > ref["first_sentence"] + 1.0:
                issues.append(f"gancho demora: a 1ª frase termina em ~{t_first:.1f}s; na referência, em {ref['first_sentence']}s")
        if k == len(beats) - 1 and not COL_CTA_VERBS.search(plain(b["fala"] + " " + b["tela"])):
            issues.append("última batida sem chamada clara (comenta, salva, manda, segue...)")
        score = max(0, 3 - len(issues))
        scores.append(score)
        n_issues += len(issues)
        label = b["time"] or f"~{a:.0f}-{e:.0f}s"
        print(f"\nbatida {k + 1} ({label}, linha {b['line']}) nota {score}/3 {'OK' if not issues else 'REVER'}")
        print(f"  fala: {b['fala'][:110]}" + (f"\n  na tela: {b['tela'][:80]}" if b['tela'] else ""))
        for i in issues:
            print("  - " + i)
        clock = e
    glob = []
    if not NUMBERY.search(plain(all_text)):
        glob.append("nenhuma prova concreta no roteiro todo (número, data, nome, print)")
    slots = re.findall(r"\[[^\]]+\]", all_text)
    if slots:
        glob.append("falta preencher: " + ", ".join(sorted(set(slots))[:5]))
    if ref.get("beats") and not (0.6 * ref["beats"] <= len(beats) <= 1.6 * ref["beats"]):
        glob.append(f"{len(beats)} batidas contra {ref['beats']} da referência: o ritmo vai mudar")
    est = ref.get("lead", 0.5) + total_words / wps + (1.0 if not ref else 0.5)
    if ref.get("duration") and est > float(ref["duration"]) * 1.10:
        glob.append(f"não cabe: ~{est:.0f}s contra {ref['duration']}s da referência; corte ~{math.ceil((est - float(ref['duration'])) * wps)} palavras")
    nota = round(10 * sum(scores) / (3 * len(scores)), 1)
    print(f"\nnota geral: {nota}/10 | {n_issues} ponto(s) por batida | {len(glob)} ponto(s) gerais")
    for g in glob:
        print("- " + g)
    return 1 if (n_issues or glob) else 0


# ---------- safe names and pasted paths ----------
def slugify(text):
    t = unicodedata.normalize("NFKD", text.casefold())
    t = "".join(c for c in t if not unicodedata.combining(c))
    t = re.sub(r"[^a-z0-9]+", "-", t).strip("-")
    return t[:50].strip("-") or "roteiro"


def cmd_nome(folder, text, *rest):
    """Prints <folder>/<slug> (no extension) such that no <slug><ext> exists yet: -2, -3..."""
    exts = [e if e.startswith(".") else "." + e for e in rest if e != "--data"]
    exts = [e for e in exts if re.fullmatch(r"\.[a-z0-9]{1,5}", e)] or [""]
    slug = slugify(text)
    if "--data" in rest:
        slug = datetime.date.today().isoformat() + "-" + slug
    folder = os.path.abspath(os.path.expanduser(folder))
    os.makedirs(folder, exist_ok=True)
    base, n = slug, 1
    while any(os.path.exists(os.path.join(folder, base + e)) for e in exts):
        n += 1
        base = f"{slug}-{n}"
    print(os.path.join(folder, base))


def cmd_caminho(arg):
    s = arg.strip()
    if len(s) > 1 and s[0] == s[-1] and s[0] in "'\"":
        s = s[1:-1]
    if s.startswith("file://"):
        s = urllib.parse.unquote(s[7:])
    s = re.sub(r"\\(.)", r"\1", s)  # shell escapes from Finder: "Meu\ Reel.mp4"
    print(os.path.expanduser(s))


if __name__ == "__main__":
    cmds = {"plan": cmd_plan, "layout": cmd_layout, "metrics": cmd_metrics, "tempo": cmd_tempo, "html": cmd_html,
            "nome": cmd_nome, "caminho": cmd_caminho, "poucos": cmd_poucos, "beats": cmd_beats,
            "precisa-pausas": cmd_precisa_pausas, "ia": cmd_ia, "revisa": cmd_revisa}
    if len(sys.argv) < 2 or sys.argv[1] not in cmds:
        sys.exit("uso: python3 forma.py ia|revisa|tempo|html|nome|plan|layout|metrics ... (veja o topo do arquivo)")
    try:
        sys.exit(cmds[sys.argv[1]](*sys.argv[2:]) or 0)
    except TypeError as e:
        if "argument" not in str(e):
            raise
        sys.exit("uso errado de forma.py " + sys.argv[1] + " (veja o topo do arquivo)")
