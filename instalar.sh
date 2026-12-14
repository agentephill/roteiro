#!/bin/sh
# Instala a skill "roteiro" no Claude Code (Mac).
#   curl -fsSL https://raw.githubusercontent.com/agentephill/roteiro/main/instalar.sh | sh
# Para se qualquer passo obrigatorio falhar. So escreve "Pronto" quando tudo estiver no lugar.
# O leitor de texto da tela (OCR) e opcional: se nao compilar, avisa e segue.
set -eu
REPO="${ROTEIRO_REPO:-agentephill/roteiro}"
DEST="$HOME/.claude/skills/roteiro"
MODEL="$HOME/.cache/roteiro/ggml-small.bin"
MODEL_URL="${ROTEIRO_MODEL_URL:-https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-small.bin}"
MODEL_SHA1="55356645c2b361a969dfd0ef2c5a50d530afd8d5"
MODEL_SIZE=487601967
FILES="SKILL.md reel.sh checa.py forma.py ocr.swift"
STAGE=""

PASSO="comecando"
fim() {
  s=$?
  [ -z "$STAGE" ] || rm -rf "$STAGE"
  if [ "$s" -ne 0 ]; then
    echo ""
    echo "ERRO: a instalacao parou em: $PASSO."
    echo "Nada foi dado como pronto. Confira a internet e o espaco no disco e rode o mesmo comando de novo"
    echo "(o download do modelo continua de onde parou)."
  fi
}
trap fim EXIT
trap 'exit 130' INT TERM

echo "Instalando a skill roteiro..."
PASSO="conferir o Mac"
[ "$(uname)" = Darwin ] || { echo "ERRO: por enquanto, so funciona no Mac."; exit 1; }
xcode-select -p >/dev/null 2>&1 || { echo "ERRO: faltam as ferramentas de linha de comando da Apple. Rode: xcode-select --install"; exit 1; }
command -v brew >/dev/null 2>&1 || { echo "ERRO: falta o Homebrew. Instale em https://brew.sh e rode este comando de novo."; exit 1; }
python3 -c 'import json' >/dev/null 2>&1 || { echo "ERRO: o python3 nao abre. Rode: xcode-select --install"; exit 1; }

PASSO="conferir o espaco no disco"
mkdir -p "$HOME/.cache/roteiro"
FREE="$(df -Pk "$HOME/.cache/roteiro" | awk 'NR==2 {print int($4/1024)}')"
[ "$FREE" -ge 1000 ] || { echo "ERRO: pouco espaco livre (${FREE} MB). Precisa de uns 1 GB (modelo ~490 MB + ferramentas)."; exit 1; }

for p in yt-dlp ffmpeg whisper-cpp; do
  PASSO="instalar $p pelo Homebrew"
  if ! brew list "$p" >/dev/null 2>&1; then
    echo "Instalando $p (pode levar alguns minutos)..."
    brew install "$p"
  fi
done
for t in yt-dlp ffmpeg ffprobe whisper-cli; do
  PASSO="conferir $t"
  command -v "$t" >/dev/null 2>&1 || { echo "ERRO: $t nao ficou disponivel depois do brew install."; exit 1; }
done

PASSO="baixar os arquivos da skill"
STAGE="$(mktemp -d "${TMPDIR:-/tmp}/roteiro-instalar.XXXXXX")"
for f in $FILES; do
  if [ -n "${ROTEIRO_LOCAL:-}" ]; then
    cp "$ROTEIRO_LOCAL/skill/roteiro/$f" "$STAGE/$f"
  else
    curl -fsSL --retry 3 "https://raw.githubusercontent.com/$REPO/main/skill/roteiro/$f" -o "$STAGE/$f"
  fi
  [ -s "$STAGE/$f" ] || { echo "ERRO: $f veio vazio."; exit 1; }
done

PASSO="compilar o leitor de texto da tela (Vision, roda so no Mac)"
echo "Compilando o leitor de texto da tela..."
OCR_OK=1
if ! command -v swiftc >/dev/null 2>&1; then
  OCR_OK=0; echo "AVISO: falta o swiftc; a skill funciona, mas sem ler o texto da tela."
elif ! swiftc -O "$STAGE/ocr.swift" -o "$STAGE/ocr"; then
  OCR_OK=0; echo "AVISO: o leitor de texto da tela nao compilou; a skill funciona, mas sem ler o texto da tela."
fi

PASSO="copiar a skill para $DEST"
mkdir -p "$DEST"
for f in $FILES; do cp "$STAGE/$f" "$DEST/$f"; done
chmod +x "$DEST/reel.sh"
if [ "$OCR_OK" = 1 ]; then
  cp "$STAGE/ocr" "$DEST/ocr"; chmod +x "$DEST/ocr"
else
  rm -f "$DEST/ocr"   # no stale reader from an older install
fi

PASSO="baixar o modelo de transcricao"
sha() { shasum -a 1 "$1" | cut -d' ' -f1; }
if [ -f "$MODEL" ] && [ "$(sha "$MODEL")" != "$MODEL_SHA1" ]; then
  echo "O modelo que estava aqui veio incompleto. Baixando de novo..."
  mv "$MODEL" "$MODEL.part"
fi
if [ ! -f "$MODEL" ]; then
  if [ -f "$MODEL.part" ] && [ "$(stat -f %z "$MODEL.part")" -ge "$MODEL_SIZE" ] && [ "$(sha "$MODEL.part")" != "$MODEL_SHA1" ]; then
    rm -f "$MODEL.part"   # full size but wrong: start over instead of resuming
  fi
  if [ ! -f "$MODEL.part" ] || [ "$(sha "$MODEL.part")" != "$MODEL_SHA1" ]; then
    echo "Baixando o modelo de transcricao (so uma vez, ~490 MB)..."
    curl -fL -C - --retry 3 --progress-bar -o "$MODEL.part" "$MODEL_URL"
  fi
  PASSO="conferir o modelo baixado"
  [ "$(sha "$MODEL.part")" = "$MODEL_SHA1" ] || { rm -f "$MODEL.part"; echo "ERRO: o modelo baixado nao confere (arquivo corrompido). Apaguei; rode de novo."; exit 1; }
  mv "$MODEL.part" "$MODEL"
fi

PASSO="conferir a instalacao"
for f in $FILES; do [ -s "$DEST/$f" ] || { echo "ERRO: falta $DEST/$f"; exit 1; }; done
[ -s "$MODEL" ] || { echo "ERRO: falta o modelo $MODEL"; exit 1; }
mkdir -p "$HOME/.claude/roteiro/formas"

echo ""
[ "$OCR_OK" = 1 ] || echo "(Sem o leitor de texto da tela. Para ter, rode: xcode-select --install, e depois este instalador de novo.)"
echo "Pronto. Abra o Claude Code, cole o link de um Reel e escreva: escreve o meu na mesma forma."
