#!/bin/sh
# Watch a short video: download it (or take a local file), transcribe the speech locally,
# mark every hard cut and build one contact sheet of frames.
#   sh reel.sh <link or video file> [FRAMES]
set -e
[ -n "$1" ] || { echo "uso: sh reel.sh <link ou arquivo de video> [quadros]"; exit 1; }
N="${2:-10}"
MODEL="${ROTEIRO_MODEL:-$HOME/.cache/roteiro/ggml-small.bin}"

for t in ffmpeg ffprobe whisper-cli; do
  command -v "$t" >/dev/null || { echo "ERRO: falta $t. Rode: brew install ffmpeg whisper-cpp"; exit 3; }
done
if [ ! -f "$MODEL" ]; then
  mkdir -p "$(dirname "$MODEL")"
  echo "baixando o modelo de transcricao (so na primeira vez, ~480 MB)..." >&2
  curl -fL --progress-bar -o "$MODEL.part" https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-small.bin && mv "$MODEL.part" "$MODEL"
fi

D="$(mktemp -d "${TMPDIR:-/tmp}/roteiro.XXXXXX")"
if [ -f "$1" ]; then
  V="$1"
  echo "author: (arquivo local) | caption: (nenhuma)"
else
  command -v yt-dlp >/dev/null || { echo "ERRO: falta yt-dlp. Rode: brew install yt-dlp"; exit 3; }
  if ! yt-dlp -q --no-playlist --no-warnings -o "$D/video.%(ext)s" --write-info-json "$1" 2>"$D/err.txt"; then
    echo "ERRO: nao consegui baixar este video."
    if grep -qiE "login|cookies|private|rate" "$D/err.txt"; then
      echo "Motivo: o site pediu login (Reel privado, restrito ou muitas tentativas seguidas)."
    fi
    echo "Saida: baixe o video no celular ou no navegador e passe o arquivo no lugar do link."
    rm -rf "$D"; exit 2
  fi
  V="$(ls "$D"/video.* | grep -v info.json | head -1)"
  python3 -I - "$D/video.info.json" <<'PY'
import json,sys
j=json.load(open(sys.argv[1]))
print("author:", j.get("uploader") or j.get("channel"), "| likes:", j.get("like_count"), "| views:", j.get("view_count"))
print("caption:", (j.get("description") or "").strip())
PY
fi

DUR="$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$V" | cut -d. -f1)"
STEP=$(( DUR / N )); [ "$STEP" -ge 1 ] || STEP=1
mkdir -p "$D/frames"
ffmpeg -loglevel error -i "$V" -vf "fps=1/$STEP,scale=512:-2" -frames:v "$N" "$D/frames/%02d.jpg"
# one contact sheet is cheaper to look at than N single frames
ffmpeg -loglevel error -y -pattern_type glob -i "$D/frames/*.jpg" -vf "scale=270:-1,tile=5x$(( (N+4)/5 ))" -frames:v 1 "$D/sheet.jpg" || true
# hard cuts = where the picture changes a lot
CUTS="$(ffmpeg -i "$V" -vf "select='gt(scene,0.25)',showinfo" -an -f null - 2>&1 | grep -o 'pts_time:[0-9.]*' | cut -d: -f2 | xargs printf '%.1f ' 2>/dev/null || true)"
ffmpeg -loglevel error -y -i "$V" -ar 16000 -ac 1 "$D/a.wav" 2>/dev/null || true
if [ -f "$D/a.wav" ]; then
  whisper-cli -m "$MODEL" -l auto -np -otxt -osrt -of "$D/transcript" -f "$D/a.wav" >/dev/null 2>&1 || true
  rm -f "$D/a.wav"
fi
rm -f "$D"/video.* "$D/err.txt" 2>/dev/null || true

echo "--- duration: ${DUR}s"
echo "--- hard cuts at (s): ${CUTS:-none}"
echo "--- transcript"; cat "$D/transcript.txt" 2>/dev/null || echo "(none: no speech in the video)"
echo "--- timed transcript: $D/transcript.srt"
echo "--- contact sheet (look at this first): $D/sheet.jpg"
echo "--- single frames: $D/frames/"
echo "--- folder (delete when done): $D"
