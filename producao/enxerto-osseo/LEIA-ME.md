# Reels Íntegra · Enxerto ósseo (01/12/2026)

Locução: ElevenLabs, voz "Davi Andrei", modelo eleven_v4 (tom calmo e próximo), uma tomada só no fluxo "Integra · 01-12 · Locucao". A tomada anterior (multilíngue v2) ficou em audio/locucao-original.mp3.
Efeitos: ElevenLabs, um fluxo para cada um: "Integra · 01-12 · SFX · abertura", "... · SFX · encaixe" e "... · SFX · transicao". Das 4 variações de cada fluxo, usei a primeira.
Tempo de cada palavra: transcrição do ElevenLabs no mesmo fluxo da locução (`audio/palavras-elevenlabs.json`).
Renders R1 a R4: ElevenLabs (modelo gpt-image-2.5-sunburst), fluxo "Integra · 01-12 · Renders". As 16 opções estão em `renders/opcoes`; as escolhidas foram r1-b, r2-b, r3-c e r4-b. O `preparar_renders.py` acerta o fundo para o Petróleo e cria o "R3 osso inteiro".
Trilha: ElevenLabs Music (eleven_music_v2), fluxo "Integra · 01-12 · Trilha", instrumental (piano, violoncelo e cordas), opção 4 de 4 (audio/trilha.mp3). Licença: a do plano do ElevenLabs da conta.
Estrada à noite: foto gerada no ElevenLabs (renders/V1-estrada-noite.png), sem pessoas.
Edição: cortes secos, câmera na mão, grão de filme e legenda por frase (cena.html).

Abertura: "Faltou um pedaço do osso." vem de uma tomada curta da mesma voz, sem marcação de tom (audio/abertura-sem-tom-a.mp3, a 1ª de 3). A marcação "suave" deixava o começo sussurrado; a escolha foi pela medição de voz cheia (medir_voz.py), igual à do meio do vídeo. O `montar_voz.py` junta essa abertura com o resto da tomada principal e usa o tempo real de cada palavra (transcrição do áudio no ElevenLabs Scribe: audio/stt-*.json).

Como refazer:
1. `python3 preparar_renders.py`
2. `python3 montar_voz.py` e depois `python3 gerar_audio.py` (pausas, mixagem, linha do tempo e legenda .srt)
3. `node renderizar.js` (vídeo e capa na pasta `integra-reels-01-12-enxerto`)

Se o Dr. Gustavo mudar alguma frase: gerar a locução de novo no fluxo, transcrever, trocar `audio/texto.txt`, a lista LEGENDAS do `gerar_audio.py` e os textos da tela em `cena.html`.
