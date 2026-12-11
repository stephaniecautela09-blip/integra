# Reels Íntegra · Natal · vídeo da Iasmin com imagens de Natal · dezembro

Pedido (11/12): "pode colocar imagens reais do assunto" e "não é para alterar o começo do vídeo,
ele já está editado".

Base: o vídeo de Natal que a Iasmin editou em 10/12 (Drive: Integra/Editados Dezembro,
`copy_BD832DD5-377A-4F40-AB62-C62BC59FF326.mov`). Ele fica inteiro: imagem, legenda, logo,
transições e áudio dela (o áudio é copiado sem mexer).

O que muda: só entre 4,0 s e 8,63 s, onde o Dr. Gustavo fala "seja de pausa, momentos
tranquilos e presença ao lado de quem importa", entram três imagens de Natal:

| tempo | fala | imagem |
|---|---|---|
| 4,0 a 5,3 s | seja de pausa, | `img/natal-1-xicara.jpg` (mãos com xícara quente, luzinhas) |
| 5,3 a 6,5 s | momentos tranquilos e | `img/natal-2-sala.jpg` (poltrona, livro, árvore) |
| 6,5 a 8,6 s | presença ao lado de quem importa. | `img/natal-3-ceia.jpg` (mãos de várias idades na ceia) |

Na saída da terceira imagem há um zoom com desfoque, para casar com a transição que a Iasmin
já usa na volta para o doutor.

As imagens são fotos realistas geradas por IA no ElevenLabs (fluxo "Íntegra · Natal · imagens do
Reels (dez 2026)"), sem rosto, nas cores da marca (arquivo 02). O médico nunca é gerado por IA.

Legenda nas imagens: cópia do estilo da Iasmin (Montserrat ExtraBold, caixa alta, branca,
palavra por palavra, mesmo lugar e mesmos tempos). Logo: o mesmo dela, no mesmo lugar
(arquivo oficial da pasta "Integra - Logos", `img/integra-nome-negativo-transparente.png`).

Como refazer:
1. `bash preparar.sh /caminho/do/video.mov` (só o quadro da capa)
2. `node renderizar.js /caminho/do/video.mov` (gera o MP4 e a capa na pasta `integra-natal-boas-festas-dez`)

Tempos das imagens e das legendas: `timeline.json`. Cena: `cena.html`. Capa: `capa.html`.
