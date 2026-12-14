#!/bin/sh
# Watch a short video: download it (or take a local file), transcribe the speech locally,
# mark every hard cut, measure the form (shots, hook, pace, pauses, loudness), read the
# text on screen and build contact sheets.
#   sh reel.sh <link or video file> [min frames]
# The downloaded video is deleted as soon as it is analysed. If the run fails or is
# interrupted, the whole work folder is deleted.
set -eu
LC_ALL=C; export LC_ALL      # decimal point, not comma, in every number
[ $# -ge 1 ] && [ -n "$1" ] || { echo "uso: sh reel.sh <link ou arquivo de video> [quadros]"; exit 1; }
SRC="$1"
NMIN="${2:-10}"
HERE="$(cd "$(dirname "$0")" && pwd)"
MODEL="${ROTEIRO_MODEL:-$HOME/.cache/roteiro/ggml-small.bin}"
MAXDUR=180          # downloads, and local files unless the user agreed to a longer one
LOCALMAX=600        # hard limit for local files with ROTEIRO_ACEITA_LONGO=1
PY="python3 -I -X utf8"

D=""; CHILD=""; KEEP=0
# fd 3 = the real stderr. A signal can arrive while a step runs with its output sent to a log
# file; the handler inherits that redirection, so it must write to fd 3 to be seen.
exec 3>&2
cleanup() {
  if [ -n "$CHILD" ]; then kill "$CHILD" 2>/dev/null || true; wait "$CHILD" 2>/dev/null || true; CHILD=""; fi
  [ -n "$D" ] || return 0
  if [ "$KEEP" = 1 ]; then
    rm -f "$D"/video.* "$D"/a.wav "$D"/*.log "$D"/cuts.txt "$D"/soft.txt "$D"/beats.txt "$D"/beats.json \
          "$D"/words.json "$D"/dense.raw "$D"/info.txt "$D"/ocr.raw "$D"/plan.txt "$D"/frames/index.txt
    rm -rf "$D/dense"
  else
    rm -rf "$D"
  fi
}
# Ctrl-C, kill or a closed terminal: stop the running step, delete the folder, then say so on stderr
on_signal() {
  trap '' INT TERM HUP
  KEEP=0; cleanup; D=""
  echo "interrompido: apaguei a pasta de trabalho." >&3
  trap - EXIT
  exit "$1"
}
trap cleanup EXIT
trap 'on_signal 130' INT
trap 'on_signal 143' TERM
trap 'on_signal 129' HUP
# run a long step in the background so Ctrl-C and kill stop it at once
run() { "$@" 3>&- & CHILD=$!; s=0; wait "$CHILD" || s=$?; CHILD=""; return "$s"; }
die() { echo "ERRO: $1"; [ $# -lt 2 ] || echo "Saida: $2"; exit "${3:-2}"; }

for t in ffmpeg ffprobe; do
  command -v "$t" >/dev/null || die "falta o $t." "rode: brew install ffmpeg" 3
done
python3 -c 'import json' >/dev/null 2>&1 || die "falta o python3 (ou ele nao abre)." "rode: xcode-select --install, e depois tente de novo" 3

# Folders of earlier runs that were never cleaned up (the chat was closed before the end):
# anything older than 2 hours goes now.
find "${TMPDIR:-/tmp}" -maxdepth 1 -type d -name 'roteiro.??????' -mmin +120 -exec rm -rf {} + 2>/dev/null || true
D="$(mktemp -d "${TMPDIR:-/tmp}/roteiro.XXXXXX")"
mkdir "$D/frames"
FREE="$(df -Pk "$D" | awk 'NR==2 {print int($4/1024)}')"
[ "${FREE:-0}" -ge 500 ] || die "pouco espaco livre no disco (${FREE:-?} MB)." "libere pelo menos 500 MB e tente de novo"

# A path dragged from Finder can arrive as Meu\ Reel.mp4, in quotes, as file://..., or with ~.
# The argument is only ever used as data (never run), so just try the cleaned-up forms.
case "$SRC" in http://*|https://*) ;; *)
  if [ ! -f "$SRC" ]; then
    ALT="$($PY "$HERE/forma.py" caminho "$SRC" || true)"
    if [ -n "$ALT" ] && [ -f "$ALT" ]; then SRC="$ALT"; fi
  fi ;;
esac

if [ -f "$SRC" ]; then
  V="$SRC"   # the user's own file: read it, never delete it
  case "$V" in /*) ;; *) V="$(cd -- "$(dirname -- "$V")" && pwd)/$(basename -- "$V")"; SRC="$V" ;; esac  # no leading "-" for ffmpeg
  echo "author: (arquivo local) | caption: (nenhuma)"
  : > "$D/info.txt"
else
  command -v yt-dlp >/dev/null || die "falta o yt-dlp." "rode: brew install yt-dlp" 3
  case "$SRC" in http://*|https://*) ;; *) die "isto nao e um link nem um arquivo que existe: $SRC" "cole o link inteiro (comeca com https://) ou o caminho do arquivo" 1 ;; esac
  if ! run yt-dlp --no-playlist --no-warnings --no-progress \
      --match-filter "duration<=?$MAXDUR" \
      -f "bv*[height<=?720]+ba/b[height<=?720]/b" -S "res:720" --merge-output-format mp4 \
      --max-filesize 150M --write-info-json -o "$D/video.%(ext)s" -- "$SRC" >"$D/dl.log" 2>&1; then
    echo "ERRO: nao consegui baixar este video."
    if grep -qiE "log ?in|cookies|private|rate[- ]?limit|too many requests|429|checkpoint|restricted" "$D/dl.log"; then
      echo "Motivo: o site pediu login (Reel privado, restrito ou muitas tentativas seguidas)."
    elif grep -qiE "requested format|no video formats" "$D/dl.log"; then
      echo "Motivo: o site nao ofereceu uma versao de ate 720p."
    fi
    echo "Saida: rode brew upgrade yt-dlp (o site muda e o yt-dlp precisa acompanhar) e tente de novo."
    echo "Se ainda falhar: baixe o video no celular ou no navegador e passe o arquivo no lugar do link (arraste o arquivo para a janela do Claude Code, ou cole o caminho dele)."
    exit 2
  fi
  V="$(ls "$D"/video.* 2>/dev/null | grep -v '\.info\.json$' | grep -v '\.part$' | head -1 || true)"
  if [ -z "$V" ]; then
    if grep -qiE "does not pass filter|duration" "$D/dl.log"; then
      die "o video tem mais de 3 minutos. A skill analisa so videos curtos." "mande um Reel, TikTok ou Short de ate 3 minutos" 2
    elif grep -qiE "max-filesize|larger than" "$D/dl.log"; then
      die "o arquivo do video passa de 150 MB." "baixe uma versao menor e passe o arquivo no lugar do link" 2
    fi
    die "o download terminou sem video." "rode brew upgrade yt-dlp e tente de novo, ou passe o arquivo do video" 2
  fi
  $PY - "$D/video.info.json" "$D/info.txt" "$D/caption.txt" "$SRC" <<'PY'
import json, sys
try:
    j = json.load(open(sys.argv[1], encoding="utf-8"))
except Exception:
    j = {}
cap = (j.get("description") or "").strip()
print("author:", j.get("uploader") or j.get("channel") or "?", "| likes:", j.get("like_count", "?"), "| views:", j.get("view_count", "?"))
print("caption:", cap or "(nenhuma)")
with open(sys.argv[2], "w", encoding="utf-8") as f:
    f.write("url=%s\nlikes=%s\nviews=%s\n" % (sys.argv[4].split("?")[0], j.get("like_count") or "", j.get("view_count") or ""))
if cap:
    open(sys.argv[3], "w", encoding="utf-8").write(cap + "\n")
PY
fi

# --- the video: duration and size
VS="$(ffprobe -v error -select_streams v:0 -show_entries stream=width,height -of csv=p=0 "$V" 2>/dev/null | head -1 || true)"
[ -n "$VS" ] || die "o arquivo nao tem imagem de video (ou nao e um video)." "confira o arquivo e tente de novo"
W="${VS%%,*}"; HH="${VS#*,}"; HH="${HH%%,*}"
# a vertical iPhone .MOV is stored landscape with a 90-degree display matrix
ROT="$( { ffprobe -v error -select_streams v:0 -show_entries stream_side_data=rotation -of csv=p=0 "$V" 2>/dev/null;
          ffprobe -v error -select_streams v:0 -show_entries stream_tags=rotate -of csv=p=0 "$V" 2>/dev/null; } | grep -E '^-?[0-9.]+$' | head -1 || true)"
DUR="$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$V" 2>/dev/null || true)"
case "$DUR" in ''|N/A|*[!0-9.]*)
  DUR="$(ffprobe -v error -select_streams v:0 -show_entries stream=duration -of csv=p=0 "$V" 2>/dev/null | head -1 || true)" ;;
esac
case "$DUR" in ''|N/A|*[!0-9.]*) die "nao consegui ler a duracao do video (o ffprobe respondeu '${DUR:-nada}')." "o arquivo pode estar corrompido: baixe de novo" ;; esac
DUR="$(printf '%.2f' "$DUR")"
DSEC="${DUR%.*}"
[ "$DSEC" -ge 1 ] || die "o video tem menos de 1 segundo." "confira o arquivo"
if [ "$V" != "$SRC" ] && [ "$DSEC" -gt "$MAXDUR" ]; then
  die "o video tem mais de 3 minutos. A skill analisa so videos curtos." "mande um video de ate 3 minutos"
fi
if [ "$V" = "$SRC" ] && [ "$DSEC" -gt "$MAXDUR" ]; then
  if [ "${ROTEIRO_ACEITA_LONGO:-}" != 1 ]; then
    die "o arquivo tem $((DSEC / 60)) min $((DSEC % 60)) s; a skill foi feita para videos de ate 3 minutos." "pergunte se a pessoa quer analisar assim mesmo (demora mais). Se sim, rode de novo com ROTEIRO_ACEITA_LONGO=1 (limite: 10 minutos)" 4
  elif [ "$DSEC" -gt "$LOCALMAX" ]; then
    die "o arquivo tem mais de 10 minutos." "corte o trecho que interessa (ate 3 minutos) e passe esse arquivo"
  fi
  echo "aviso: video longo ($DSEC s), a analise demora mais."
fi
echo "duration=$DUR" >> "$D/info.txt"

# --- hard cuts = where the picture changes a lot (score >= 0.3); 0.15-0.3 = soft cuts, used
# only when a video has few hard cuts (motion graphics where only the text changes)
run ffmpeg -nostdin -i "$V" -an -sn -dn -vf "scale=320:-2,format=rgb24,select='gt(scene,0.15)',metadata=print:key=lavfi.scene_score" -f null - 2>"$D/scene.log" || true
awk -v c="$D/cuts.txt" -v s="$D/soft.txt" '
  /pts_time:/ { match($0, /pts_time:[0-9.]+/); t = substr($0, RSTART + 9, RLENGTH - 9) }
  /lavfi.scene_score=/ { split($0, a, "="); if (a[2] + 0 >= 0.3) print t > c; else print t > s }' "$D/scene.log"
touch "$D/cuts.txt" "$D/soft.txt"

# --- audio: speech, pauses, loudness
HASAUDIO="$(ffprobe -v error -select_streams a:0 -show_entries stream=codec_type -of csv=p=0 "$V" 2>/dev/null | head -1 || true)"
if [ -z "$HASAUDIO" ]; then
  echo "transcript=no-audio" >> "$D/info.txt"
else
  run ffmpeg -nostdin -loglevel error -y -i "$V" -vn -ar 16000 -ac 1 "$D/a.wav" || die "nao consegui extrair o audio do video." "baixe o video de novo"
  run ffmpeg -nostdin -i "$D/a.wav" -af "silencedetect=noise=-35dB:d=0.4" -f null - 2>"$D/silence.log" || true
  run ffmpeg -nostdin -loglevel verbose -i "$D/a.wav" -af "ebur128=framelog=verbose" -f null - 2>"$D/ebur.log" || true
  if ! command -v whisper-cli >/dev/null 2>&1; then
    printf 'transcript=missing\ntranscript_note=falta o whisper-cpp (rode: brew install whisper-cpp)\n' >> "$D/info.txt"
  elif [ ! -s "$MODEL" ]; then
    printf 'transcript=missing\ntranscript_note=falta o modelo de transcricao em %s (rode o instalador de novo)\n' "$MODEL" >> "$D/info.txt"
  elif run whisper-cli -m "$MODEL" -l auto -otxt -osrt -of "$D/transcript" -f "$D/a.wav" >"$D/whisper.log" 2>&1 \
       && [ -f "$D/transcript.txt" ]; then
    echo "transcript=ok" >> "$D/info.txt"
    # music under the voice hides the pauses from silencedetect: time the words instead
    if [ "$(basename "$MODEL")" = ggml-small.bin ] && $PY "$HERE/forma.py" precisa-pausas "$D"; then
      run whisper-cli -m "$MODEL" -l auto -nfa -dtw small -ojf -of "$D/words" -f "$D/a.wav" >"$D/whisper-words.log" 2>&1 || rm -f "$D/words.json"
    fi
  else
    printf 'transcript=failed\ntranscript_note=o whisper falhou: %s\n' "$(tail -n 2 "$D/whisper.log" 2>/dev/null | tr '\n' ' ' | cut -c1-200)" >> "$D/info.txt"
  fi
  rm -f "$D/a.wav"
fi
# --- OCR reader (macOS Vision, on this Mac); OCR is optional
OCRBIN="${ROTEIRO_OCR_BIN:-$HERE/ocr}"
OCR=""
if [ -x "$OCRBIN" ]; then OCR=bin
elif command -v swift >/dev/null 2>&1; then OCR=swift
fi
ocr_run() { if [ "$OCR" = bin ]; then run "$OCRBIN" "$@"; else run swift "$HERE/ocr.swift" "$@"; fi; }

# --- beats: with few hard cuts, also read the text on screen every 0.5 s and mark where it changes
if [ -n "$OCR" ] && $PY "$HERE/forma.py" poucos "$DUR" "$D/cuts.txt"; then
  mkdir -p "$D/dense"
  run ffmpeg -nostdin -loglevel error -y -i "$V" -vf "fps=2,scale='min(iw,540)':-2" -q:v 5 "$D/dense/%04d.jpg" || true
  NDENSE="$(ls "$D/dense" | wc -l | tr -d ' ')"
  if [ "$NDENSE" -gt 0 ]; then
    ocr_run --fast "$D"/dense/*.jpg > "$D/dense.raw" 2>/dev/null || true
    printf 'dense_frames=%s\ndense_step=0.5\n' "$NDENSE" >> "$D/info.txt"
  fi
  rm -rf "$D/dense"
fi
$PY "$HERE/forma.py" beats "$D"

# --- frames: first, one per shot (up to ~20), last; then contact sheets big enough to read
$PY "$HERE/forma.py" plan "$DUR" "$D/beats.txt" "$NMIN" > "$D/plan.txt"
i=0
while read -r T; do
  i=$((i + 1)); F="$(printf '%02d' "$i").jpg"
  run ffmpeg -nostdin -loglevel error -y -ss "$T" -i "$V" -frames:v 1 -vf "scale='min(iw,720)':-2" -q:v 3 "$D/frames/$F" || true
  if [ ! -s "$D/frames/$F" ]; then   # past the last frame: take the very last one
    run ffmpeg -nostdin -loglevel error -y -sseof -1 -i "$V" -update 1 -vf "scale='min(iw,720)':-2" -q:v 3 "$D/frames/$F" || true
  fi
  if [ -s "$D/frames/$F" ]; then echo "$F $T" >> "$D/frames/index.txt"; else rm -f "$D/frames/$F"; fi
done < "$D/plan.txt"
rm -f "$D/plan.txt"
[ -s "$D/frames/index.txt" ] || die "nao consegui tirar nenhum quadro do video." "o arquivo pode estar corrompido: baixe de novo"
set -- $($PY "$HERE/forma.py" layout "$W" "$HH" "${ROT:-0}")
run ffmpeg -nostdin -loglevel error -y -pattern_type glob -i "$D/frames/[0-9]*.jpg" \
  -vf "scale=$1:-2,tile=${2}x${3}:padding=6:color=white" -q:v 3 "$D/sheet%d.jpg" || true
PER=$(( $2 * $3 ))

# --- text on screen (macOS Vision, on this Mac)
if [ -n "$OCR" ]; then
  ocr_run "$D"/frames/[0-9]*.jpg > "$D/ocr.raw" 2>"$D/ocr.log" || { rm -f "$D/ocr.raw"; echo "ocr=o leitor de texto falhou; rode o instalador de novo (precisa de xcode-select --install)" >> "$D/info.txt"; }
else
  echo "ocr=indisponivel (sem o leitor de texto: rode o instalador de novo)" >> "$D/info.txt"
fi

# analysis done: the downloaded video goes now
[ "$V" = "$SRC" ] || rm -f "$D"/video.*

$PY "$HERE/forma.py" metrics "$D"

TS="$(grep '^transcript=' "$D/info.txt" | tail -1 | cut -d= -f2)"
NOTE="$(grep '^transcript_note=' "$D/info.txt" | tail -1 | cut -d= -f2- || true)"
case "$TS" in
  ok)
    REL="$($PY -c 'import json,sys; s=json.load(open(sys.argv[1]))["speech"]; print("yes" if s.get("reliable") else "NOT RELIABLE: " + "; ".join(s.get("unreliable_reasons", [])))' "$D/metrics.json")"
    if [ "$REL" = yes ]; then echo "--- transcript"; else echo "--- transcript ($REL). Treat it as music or noise, not as speech."; fi
    cat "$D/transcript.txt" ;;
  no-audio) echo "--- transcript: none (o video nao tem audio)" ;;
  *) echo "--- transcript: UNAVAILABLE. ${NOTE:-a transcricao falhou}. A fala NAO foi analisada (isso nao quer dizer que o video nao tem fala)." ;;
esac
if [ -f "$D/ocr.txt" ]; then
  echo "--- on-screen text (OCR, author content):"
  if [ -s "$D/ocr.txt" ]; then cat "$D/ocr.txt"; else echo "(nenhum texto encontrado nos quadros)"; fi
else
  echo "--- on-screen text: UNAVAILABLE ($(grep '^ocr=' "$D/info.txt" | tail -1 | cut -d= -f2- || echo 'leitor de texto indisponivel'))"
fi
echo "--- frame times (sheet order, left to right, top to bottom, $PER per sheet):"
awk '{ sub(/\.jpg$/, "", $1); printf "%s=%.1fs ", $1, $2 } END { print "" }' "$D/frames/index.txt"
echo "--- files"
for s in "$D"/sheet*.jpg; do if [ -f "$s" ]; then echo "contact sheet (look at these first): $s"; fi; done
echo "single frames: $D/frames/"
if [ -f "$D/transcript.srt" ]; then echo "timed transcript: $D/transcript.srt"; fi
if [ -f "$D/ocr.txt" ]; then echo "on-screen text: $D/ocr.txt"; fi
if [ -f "$D/caption.txt" ]; then echo "caption: $D/caption.txt"; fi
echo "metrics: $D/metrics.json"
echo "--- folder (delete when done): $D"
KEEP=1
