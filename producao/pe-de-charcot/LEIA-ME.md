# Reels Íntegra · Pé de Charcot (20/12)

Tudo gerado no ElevenLabs, no fluxo "Íntegra · Reels 20/12 · Pé de Charcot":
- Locução: voz "Davi Andrei", modelo multilíngue v2 (gravação 2 de 2). No texto da voz está "Charcô" só para a pronúncia sair certa; na tela e na legenda aparece "Charcot".
- Efeito novo: `sfx-impacto-grave` (versão 4 de 4). Os efeitos `sfx-trinca-osso` e `sfx-transicao-suave` vieram do Reels de 26/11.
- Imagens (gpt-image): sapatos (versão 1), sofá (versão 2) e corredor (versão 2). Vieram na horizontal e foram recortadas para a tela em pé. Sem rosto, sem ferida, sem exame.
- O tempo de cada palavra (para a legenda) veio do próprio ElevenLabs: `audio/palavras-elevenlabs.json`.

Como refazer o vídeo:
1. `python3 gerar_audio.py` (abre as pausas na fala, monta a linha do tempo e faz a mixagem com a trilha)
2. `node renderizar.js` (gera o MP4 e a capa na pasta `integra-pe-de-charcot-20-12`)
   `node renderizar.js quadros 1.2 5` gera só imagens de conferência nesses segundos.

Cenas e textos ficam em `cena.html`; a capa, em `capa.html`. A trilha é um piano criado aqui mesmo, sem direitos autorais.
