#!/bin/sh
# Instala a skill "roteiro" no Claude Code (Mac).
#   curl -fsSL https://raw.githubusercontent.com/agentephill/roteiro/main/instalar.sh | sh
set -e
REPO="${ROTEIRO_REPO:-agentephill/roteiro}"
DEST="$HOME/.claude/skills/roteiro"

echo "Instalando a skill roteiro..."
[ "$(uname)" = Darwin ] || { echo "Por enquanto, so no Mac."; exit 1; }
command -v brew >/dev/null || { echo "Falta o Homebrew. Instale em https://brew.sh e rode este comando de novo."; exit 1; }

for p in yt-dlp ffmpeg whisper-cpp; do
  brew list "$p" >/dev/null 2>&1 || { echo "Instalando $p..."; brew install "$p"; }
done

mkdir -p "$DEST"
if [ -n "$ROTEIRO_LOCAL" ]; then
  cp "$ROTEIRO_LOCAL/skill/roteiro/SKILL.md" "$ROTEIRO_LOCAL/skill/roteiro/reel.sh" "$ROTEIRO_LOCAL/skill/roteiro/checa.py" "$DEST/"
else
  for f in SKILL.md reel.sh checa.py; do
    curl -fsSL "https://raw.githubusercontent.com/$REPO/main/skill/roteiro/$f" -o "$DEST/$f"
  done
fi
chmod +x "$DEST/reel.sh"

M="$HOME/.cache/roteiro/ggml-small.bin"
if [ ! -f "$M" ]; then
  mkdir -p "$(dirname "$M")"
  echo "Baixando o modelo de transcricao (so uma vez, ~480 MB)..."
  curl -fL --progress-bar -o "$M.part" https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-small.bin && mv "$M.part" "$M"
fi

echo ""
echo "Pronto. Abra o Claude Code, cole o link de um Reel e escreva: escreve o meu na mesma forma."
