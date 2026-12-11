#!/usr/bin/env bash
# Tira do vídeo editado pela Iasmin o quadro usado na capa sugerida.
# Vídeo: Drive "Integra/Editados Dezembro", copy_BD832DD5-377A-4F40-AB62-C62BC59FF326.mov
# (id 13V-cRf9dUxW7d62dCmmMx_scndffg6xl).
# Uso: bash preparar.sh /caminho/copy_BD832DD5-377A-4F40-AB62-C62BC59FF326.mov
set -e
V="$1"; AQUI="$(cd "$(dirname "$0")" && pwd)"; cd "$AQUI"
mkdir -p img
# quadro da capa (1,6 s, recorte mais aberto)
ffmpeg -v error -y -ss 1.60 -i "$V" -frames:v 1 -vf "crop=1620:2880:520:330,scale=1080:1920:flags=lanczos" -q:v 2 img/capa-quadro.jpg
echo "pronto: agora rode  node renderizar.js \"$V\""
