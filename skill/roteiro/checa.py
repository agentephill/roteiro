#!/usr/bin/env python3
# Finds where a new script repeats 4+ words in a row from the reference: the speech,
# the text on screen (OCR) and the caption. It compares word streams, so a copy that
# crosses a line break (or a table cell) is still caught. Works in any script (Latin,
# Cyrillic, Greek, Arabic...); in Chinese, Japanese and Thai each character is a word
# and a copy needs 8 of them in a row.
#   python3 checa.py <roteiro> <reference file or folder> [more references...]
# A folder means: transcript.txt (or .srt), ocr.txt, caption.txt and any *_pt.txt in it.
# Exit code: 0 = ok, 1 = copies found, 2 = usage error.
import os
import re
import sys
import unicodedata

N = 4          # words in a row that count as a copy
N_CHARS = 8    # same, for scripts written without spaces
NOSPACE = re.compile(r"[฀-๿぀-ヿ㐀-䶿一-鿿豈-﫿]")
TOKEN = re.compile(r"[^\W_]+")
SRT_TIME = re.compile(r"^\s*\d+\s*$|\d+:\d+:\d+[,.]\d+\s*-->\s*\d+:\d+:\d+[,.]\d+", re.M)
OCR_TIME = re.compile(r"^\[[\d.\-s ]+\]", re.M)


def norm(word):
    w = unicodedata.normalize("NFKD", word.casefold())
    return "".join(c for c in w if not unicodedata.combining(c))


def tokens(text, first_line=1):
    """[(normalized word, original word, line number, is_char)] for the whole text."""
    out = []
    for n, line in enumerate(text.splitlines(), first_line):
        for m in TOKEN.finditer(line):
            w = m.group()
            if NOSPACE.search(w):  # split runs of CJK/Thai into single characters
                for part in re.findall(NOSPACE.pattern + "|" + NOSPACE.pattern.replace("[", "[^", 1) + "+", w):
                    out.append((norm(part), part, n, bool(NOSPACE.match(part))))
            else:
                out.append((norm(w), w, n, False))
    return out


TIME_CELL = re.compile(r"^[\d\s:.,sS\-–—a]*$")   # "0-3s", "0:00–0:03", "3 a 6s"


# column labels of the script table: never content, never compared
LABELS = {"tempo", "fala", "falas", "na tela", "texto na tela", "tela", "corte", "cortes", "cena", "plano",
          "audio", "som", "visual", "legenda", "acao", "duracao", "b roll", "broll", "o que mostrar"}
LABEL_PREFIX = re.compile(r"(?i)(?<![^\W_])(tempo|fala|na tela|texto na tela|corte|legenda)\s*:")
SEPARATOR = re.compile(r"\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?")


def is_label(cell):
    return " ".join(norm(w) for w in TOKEN.findall(cell)) in LABELS


def script_streams(text):
    """Word streams to compare: the running text outside tables (split at each table), and one
    stream per table column, so a copy that runs down the Fala column across rows is still caught.
    Table header rows, separator rows, label cells, time cells and "Fala:" style labels are dropped."""
    lines = text.splitlines()
    streams, run, cols = [], [], None

    def close_run():
        nonlocal run
        if run:
            streams.append(run)
        run = []

    for k, line in enumerate(lines):
        n = k + 1
        st = line.strip()
        if st.startswith("|"):
            close_run()
            if cols is None:
                cols = {}
            if SEPARATOR.fullmatch(st):
                continue
            cells = st.strip("|").split("|")
            nxt = lines[k + 1].strip() if k + 1 < len(lines) else ""
            filled = [c for c in cells if c.strip()]
            if SEPARATOR.fullmatch(nxt) or (filled and all(is_label(c) for c in filled)):
                continue   # header row
            for i, c in enumerate(cells):
                c = LABEL_PREFIX.sub(" ", c)
                if TIME_CELL.match(c.strip()) or is_label(c):
                    continue
                cols.setdefault(i, []).extend(tokens(c, n))
        else:
            if cols is not None:
                streams += [v for v in cols.values() if v]
                cols = None
            run += tokens(LABEL_PREFIX.sub(" ", line), n)
    close_run()
    if cols:
        streams += [v for v in cols.values() if v]
    return streams


def load_ref(path):
    text = open(path, encoding="utf-8", errors="replace").read()
    text = SRT_TIME.sub(" ", text)
    text = OCR_TIME.sub(" ", text)
    return text


def expand(args):
    refs = []
    for a in args:
        if os.path.isdir(a):
            names = sorted(os.listdir(a))
            tr = "transcript.txt" if "transcript.txt" in names else ("transcript.srt" if "transcript.srt" in names else None)
            picked = [tr] if tr else []
            picked += [x for x in ("ocr.txt", "caption.txt") if x in names]
            picked += [x for x in names if x.endswith("_pt.txt")]
            if not picked:
                print(f"ERRO: a pasta {a} não tem transcript, ocr.txt nem caption.txt")
                sys.exit(2)
            refs += [os.path.join(a, x) for x in picked]
        elif os.path.isfile(a):
            refs.append(a)
        else:
            print(f"ERRO: não achei {a}")
            sys.exit(2)
    return refs


LABEL = {"transcript": "fala", "ocr": "texto na tela", "caption": "legenda"}


def label(path):
    base = os.path.basename(path)
    if base.endswith("_pt.txt"):
        return "tradução da referência"
    for k, v in LABEL.items():
        if base.startswith(k):
            return v
    return base


def find_copies(script, grams):
    sw = [t[0] for t in script]
    hit = [False] * len(sw)
    where = {}
    for i in range(len(sw) - N + 1):
        g = tuple(sw[i:i + N])
        if g in grams:
            for k in range(i, i + N):
                hit[k] = True
                where.setdefault(k, set()).update(grams[g])
    out, i = [], 0
    while i < len(sw):
        if not hit[i]:
            i += 1
            continue
        j = i
        while j < len(sw) and hit[j]:
            j += 1
        span = script[i:j]
        is_chars = all(t[3] for t in span)
        if not is_chars or len(span) >= N_CHARS:
            a, b = span[0][2], span[-1][2]
            lines = f"linha {a}" if a == b else f"linhas {a}-{b}"
            sep = "" if is_chars else " "
            srcs = sorted(set().union(*(where[k] for k in range(i, j))))
            out.append((lines, srcs, sep.join(t[1] for t in span)))
        i = j
    return out


def main(argv):
    if len(argv) < 3:
        print("uso: python3 checa.py <roteiro> <referência ou pasta> [mais referências...]")
        return 2
    if not os.path.isfile(argv[1]):
        print(f"ERRO: não achei o roteiro {argv[1]}")
        return 2
    streams = script_streams(open(argv[1], encoding="utf-8", errors="replace").read())
    refs = expand(argv[2:])
    grams = {}   # n-gram -> set of reference labels
    checked = []
    for r in refs:
        ws = [t[0] for t in tokens(load_ref(r))]
        checked.append(f"{label(r)} ({len(ws)} palavras)")
        for i in range(len(ws) - N + 1):
            grams.setdefault(tuple(ws[i:i + N]), set()).add(label(r))
    print("comparei com: " + ", ".join(checked))

    reports = []
    for script in streams:
        reports += find_copies(script, grams)
    kept = []
    for r in sorted(reports, key=lambda r: -len(r[2])):
        if not any(r[2].casefold() in k[2].casefold() for k in kept):  # same copy, longer span
            kept.append(r)
    found = len(kept)
    for lines, srcs, text in sorted(kept, key=lambda r: int(re.search(r"\d+", r[0]).group())):
        print(f'{lines}: repete {"/".join(srcs)} -> "{text}"')
    if found:
        print(f"{found} trecho(s) para reescrever")
        return 1
    print("ok: nenhuma sequência de 4+ palavras igual à referência")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
