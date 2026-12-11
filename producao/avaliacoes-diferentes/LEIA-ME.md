# Produção · Íntegra · Reels "Avaliações diferentes"

Arquivos de trabalho do Reels. O que vai para o cliente fica em `../../integra-avaliacoes-diferentes-11-12/`.

## O que entra

- **Começo (0 a 5,23 s):** o vídeo editado pela Iasmin (Drive "Integra/Editados Dezembro", `copy_86C378A2-….mov`), sem mudança na imagem nem no som. Os quadros saem em `rosto/`.
- **Voz:** a do Dr. Gustavo, tirada do mesmo arquivo. O trecho depois do começo fica no mesmo volume dele.
- **Imagens reais:** vídeos gratuitos do Coverr (licença com uso comercial liberado, sem crédito obrigatório e nenhum feito por IA). A lista com os links está em `coverr/fontes.json`. A cena "Converse com o médico" usa um quadro da gravação do Dr. Gustavo.
- **Efeito:** `efeito-02-tom-suave-final.mp3` (ElevenLabs, no seu próprio fluxo).
- **Trilha:** piano calmo feito aqui mesmo (sem direitos autorais).

## Como refazer

```bash
ffmpeg -i ORIGINAL.mov -vn -c:a copy audio/fala-original.m4a
```

```bash
ffmpeg -i ORIGINAL.mov -t 5.22 -vf "scale=1080:1920:flags=lanczos,fps=30" -q:v 2 rosto/r%04d.jpg
```

```bash
python3 gerar_audio.py
```

```bash
python3 preparar_imagens.py
```

```bash
node renderizar.js quadros 6 12 20 26
```

```bash
node renderizar.js
```

- `gerar_audio.py` monta o áudio (`audio/mix.wav`) e escreve `timeline.json` com o tempo de cada palavra e os blocos da legenda.
- `preparar_imagens.py` baixa os vídeos do Coverr e corta cada trecho (`clipes/` e `cortes.json`).
- `renderizar.js quadros …` gera imagens de conferência em `conferencia/`.
- `renderizar.js` sozinho gera a capa e o vídeo final na pasta de entrega.

O áudio original, os quadros do rosto, os vídeos baixados e os cortes não vão para o repositório (veja `.gitignore`).
