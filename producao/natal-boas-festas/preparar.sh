#!/usr/bin/env bash
# Prepara o material a partir do vídeo editado pela Iasmin.
# Vídeo: Drive "Integra/Editados Dezembro", copy_BD832DD5-377A-4F40-AB62-C62BC59FF326.mov
# (id 13V-cRf9dUxW7d62dCmmMx_scndffg6xl).
# Uso: bash preparar.sh /caminho/video_da_iasmin.mov
#  - tira o quadro da capa sugerida
#  - baixa os dois vídeos de família do Coverr (gratuitos, uso comercial liberado, sem crédito obrigatório)
#    e corta o trecho usado em quadros verticais 1080 x 1920 (pastas clipe-abraco/ e clipe-familia/)
set -e
V="$1"; AQUI="$(cd "$(dirname "$0")" && pwd)"; cd "$AQUI"
mkdir -p img banco
# quadro da capa (1,6 s, recorte mais aberto)
ffmpeg -v error -y -ss 1.60 -i "$V" -frames:v 1 -vf "crop=1620:2880:520:330,scale=1080:1920:flags=lanczos" -q:v 2 img/capa-quadro.jpg

# pasta  arquivo do Coverr  segundo de início  duração  centro do recorte (x em 1920)
clipe() {
  local pasta="$1" nome="$2" ini="$3" dur="$4" cx="$5"
  [ -f "banco/$nome.mp4" ] || curl -sS -o "banco/$nome.mp4" "https://cdn.coverr.co/videos/$nome/1080p.mp4"
  rm -rf "$pasta" && mkdir -p "$pasta"
  ffmpeg -v error -y -ss "$ini" -t "$dur" -i "banco/$nome.mp4" -an \
    -vf "fps=30,crop=608:1080:$((cx-304)):0,scale=1080:1920:flags=lanczos,unsharp=5:5:0.5" -q:v 2 "$pasta/q_%03d.jpg"
  echo "$pasta: $(ls "$pasta" | wc -l) quadros"
}
clipe clipe-abraco  coverr-mom-hugs-her-son-near-the-christmas-tree-1050   2.30 1.30  680
clipe clipe-familia coverr-family-takes-a-selfie-near-christmas-tree-5544 6.80 2.30 1270
echo "pronto: agora rode  node renderizar.js \"$V\""
