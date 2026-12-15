# Reels Íntegra · Osso da criança (26/12)

## De onde veio cada parte

Tudo foi gerado no ElevenLabs, em fluxos separados.

| Parte | Fluxo no ElevenLabs |
|---|---|
| Locução: voz "Davi Andrei", modelo multilíngue v2 | "Íntegra · Osso da criança (Reels 26-12) · Locução" |
| 9 fotos realistas | "Íntegra · Osso da criança (Reels 26-12) · Imagens" |
| Efeito do pula-pula | "sfx-pula-pula · Íntegra Reels 26-12" |
| Efeito do galho verde | "sfx-galho-verde · Íntegra Reels 26-12" |

- O tempo de cada palavra, usado na legenda, veio junto com a locução: `audio/palavras-elevenlabs.json`.
- O efeito de transição (`audio/sfx-transicao-suave.mp3`) foi reaproveitado do Reels de 26/11.

## Como refazer o vídeo

1. `python3 gerar_audio.py`: abre os respiros na fala, mixa os efeitos e a trilha, e grava `timeline.json`.
2. `node renderizar.js`: gera o MP4 e a capa na pasta `integra-osso-da-crianca-26-12`.

Para conferir quadros soltos, use `node renderizar.js quadros 1.5 10 20`. As imagens saem na pasta `conferencia/`.

## Onde mexer

- **Respiros da fala:** tabela `RESPIRO` em `gerar_audio.py`.
- **Cenas e textos na tela:** `cena.html`.
- **Capa:** `capa.html`.
- **Trilha:** piano criado aqui mesmo, sem direitos autorais.
