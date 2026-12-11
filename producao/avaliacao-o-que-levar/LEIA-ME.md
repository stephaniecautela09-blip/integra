# Íntegra · Reels "O que levar para a avaliação" (dezembro 2026)

Produção do Reels no formato rosto + voz + animação, a partir do vídeo que o Dr. Gustavo gravou.

## Como está montado

- **Começo (0 a 4,27 s):** é o vídeo gravado, já editado, exatamente como veio (quadros em `rosto/`). Vai até o pico do clarão da transição.
- **Depois do clarão:** a luz continua e some, mostrando as fotos do assunto, uma por trecho da fala.
- **Voz:** a do próprio Dr. Gustavo, tirada do vídeo (`audio/fala-original.m4a`, sem recompressão).
- **Legenda:** queimada, palavra por palavra, no tempo da fala (`audio/palavras-transcricao.json`).
- **Efeitos:** ElevenLabs, um fluxo por efeito (arquivos na pasta de entrega).
- **Trilha:** piano feito aqui, sem direitos, só depois do começo original.

## Fotos (pasta `img/fotos/`)

| Arquivo | Trecho da fala | O que mostrar |
|---|---|---|
| cena-1.jpg | "Anote quando os sintomas começaram" | mãos anotando num caderno, mesa de madeira |
| cena-2.jpg | "e o que mudou na sua rotina" | pés subindo uma escada (sem rosto) |
| cena-3.jpg | "Leve informações relevantes do seu histórico" | mãos guardando papéis numa pasta, nada legível |
| cena-4.jpg | "e uma lista de medicamentos, se for o caso" | caixinhas sem marca e uma lista à mão ao lado |
| cena-5.jpg | "Não é necessário chegar com qualquer conclusão" | consultório calmo e vazio (o cartão com a lista vai por cima) |
| cena-6.jpg | "Entre em contato com a Íntegra Centro-Oeste" | mão segurando o celular, sem texto legível e sem logo de aplicativo |

As fotos escolhidas (Wikimedia Commons, CC0) e o recorte de cada uma estão em `fotos.json`; `python3 preparar_fotos.py` baixa, corta e dá o tom.

Regras: sem rosto de paciente, sem cirurgia, ferida, sangue ou exame legível, sem marca de remédio. Foto vertical (9:16) de preferência; se não for, ela é cortada no centro.
Se faltar uma foto, a cena mostra um fundo areia no lugar.

## Passo a passo

```bash
python3 preparar_fotos.py       # fotos (img/fotos/)
python3 gerar_audio.py          # linha do tempo e mixagem
node renderizar.js quadros 4.3 6.2 10.9 15.6   # conferir alguns quadros (pasta conferencia/)
node renderizar.js              # vídeo e capa na pasta de entrega
```

Se precisar refazer os quadros do começo a partir do vídeo gravado:

```bash
ffmpeg -i VIDEO.mov -t 4.27 -vf "fps=30,scale=1080:1920" -q:v 2 rosto/q%03d.jpg
```
