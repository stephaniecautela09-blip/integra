# Reels Íntegra · Enxerto ósseo (01/12/2026)

Locução: ElevenLabs, voz "Davi Andrei", modelo multilíngue v2, uma tomada só (fluxo "Integra · 01-12 · Locucao").
Efeitos: ElevenLabs, um fluxo para cada um: "Integra · 01-12 · SFX · abertura", "... · SFX · encaixe" e "... · SFX · transicao". Das 4 variações de cada fluxo, usei a primeira.
Tempo de cada palavra: transcrição do ElevenLabs no mesmo fluxo da locução (`audio/palavras-elevenlabs.json`).
Renders R1 a R4: ElevenLabs (modelo gpt-image-2.5-sunburst), fluxo "Integra · 01-12 · Renders". As 16 opções estão em `renders/opcoes`; as escolhidas foram r1-b, r2-b, r3-c e r4-b. O `preparar_renders.py` acerta o fundo para o Petróleo e cria o "R3 osso inteiro".
Trilha: piano calmo composto e sintetizado no próprio `gerar_audio.py`. Não tem direitos de terceiros e não precisa de licença.

Como refazer:
1. `python3 preparar_renders.py`
2. `python3 gerar_audio.py` (pausas, mixagem, linha do tempo e legenda .srt)
3. `node renderizar.js` (vídeo e capa na pasta `integra-reels-01-12-enxerto`)

Se o Dr. Gustavo mudar alguma frase: gerar a locução de novo no fluxo, transcrever, trocar `audio/texto.txt`, a lista LEGENDAS do `gerar_audio.py` e os textos da tela em `cena.html`.
