# Reels Íntegra · Fogos no réveillon (29/12)

## De onde veio cada parte

Tudo foi gerado no ElevenLabs, em fluxos separados.

| Parte | Fluxo no ElevenLabs |
|---|---|
| Locução: voz "Davi Andrei", modelo multilíngue v2 | "Íntegra · Fogos no réveillon (Reels 29-12) · Locução" |
| Fotos realistas (8 cenas, 4 opções cada) | "Íntegra · Fogos no réveillon (Reels 29-12) · Imagens" |
| Efeito do estouro | "sfx-estouro-rojao · Íntegra Reels 29-12" |
| Efeito do pavio | "sfx-pavio-aceso · Íntegra Reels 29-12" |
| Efeito da festa | "sfx-festa-da-virada · Íntegra Reels 29-12" |

- O tempo de cada palavra, usado na legenda, veio junto com a locução: `audio/palavras-elevenlabs.json`.
- O efeito de transição (`audio/sfx-transicao-suave.mp3`) foi reaproveitado do Reels de 26/11.
- As fotos `03b` e `04b` são outras opções da mesma cena, usadas para trocar a imagem a cada 3 segundos.

## Como refazer o vídeo

1. `python3 gerar_audio.py`: abre os respiros na fala, mixa os efeitos e a trilha, e grava `timeline.json`.
2. `node renderizar.js`: gera o MP4 e a capa na pasta `integra-fogos-reveillon-29-12`.

Para conferir quadros soltos, use `node renderizar.js quadros 1.5 10 20`. As imagens saem na pasta `conferencia/`.

## Onde mexer

- **Respiros da fala:** tabela `RESPIRO` em `gerar_audio.py`.
- **Cenas, cartão do alerta e textos na tela:** `cena.html`.
- **Capa:** `capa.html`.
- **Trilha:** piano criado aqui mesmo, sem direitos autorais.
