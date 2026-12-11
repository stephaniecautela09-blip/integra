#!/usr/bin/env bash
# Prepara o material a partir do vídeo editado pela Iasmin.
# Vídeo: Drive "Integra/Editados Dezembro", copy_BD832DD5-377A-4F40-AB62-C62BC59FF326.mov
# (id 13V-cRf9dUxW7d62dCmmMx_scndffg6xl).
# Uso: bash preparar.sh /caminho/video_da_iasmin.mov [/caminho/video_de_banco.mp4 [segundo_de_inicio]]
#  - sempre: tira o quadro da capa sugerida
#  - com vídeo de banco: corta 3,4 s dele em quadros verticais 1080 x 1920 (pasta clipe/)
set -e
V="$1"; CLIPE="$2"; INI="${3:-0}"; AQUI="$(cd "$(dirname "$0")" && pwd)"; cd "$AQUI"
mkdir -p img
# quadro da capa (1,6 s, recorte mais aberto)
ffmpeg -v error -y -ss 1.60 -i "$V" -frames:v 1 -vf "crop=1620:2880:520:330,scale=1080:1920:flags=lanczos" -q:v 2 img/capa-quadro.jpg
if [ -n "$CLIPE" ]; then
  rm -rf clipe && mkdir -p clipe
  ffmpeg -v error -y -ss "$INI" -t 3.4 -i "$CLIPE" -an \
    -vf "fps=30,scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920" -q:v 2 clipe/q_%03d.jpg
  echo "clipe: $(ls clipe | wc -l) quadros"
fi
echo "pronto: agora rode  node renderizar.js \"$V\""
