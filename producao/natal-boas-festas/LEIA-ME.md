# Reels Íntegra · Natal · vídeo da Iasmin com imagens de Natal · dezembro

Pedido (11/12): "pode colocar imagens reais do assunto" e "não é para alterar o começo do vídeo,
ele já está editado".

Base: o vídeo de Natal que a Iasmin editou em 10/12 (Drive: Integra/Editados Dezembro,
`copy_BD832DD5-377A-4F40-AB62-C62BC59FF326.mov`). Ele fica inteiro: imagem, legenda, logo,
transições e áudio dela (o áudio é copiado sem mexer).

O que muda: só entre 4,0 s e 8,63 s, onde o Dr. Gustavo fala "seja de pausa, momentos
tranquilos e presença ao lado de quem importa":

| tempo | fala | o que aparece |
|---|---|---|
| 4,0 a 5,3 s | seja de pausa, | caneca de chocolate quente de perto, com vapor (`img/natal-xicaras-presente.jpg`, foto gerada por IA no ElevenLabs) |
| 5,3 a 6,5 s | momentos tranquilos e | vídeo: mãe abraçando o filho perto da árvore (Coverr) |
| 6,5 a 8,6 s | presença ao lado de quem importa. | vídeo: a família toda junta perto da árvore (Coverr) |

Vídeos do Coverr (banco gratuito; licença em coverr.co/license, lida em 11/12/2026: uso comercial
liberado, pode editar e recortar, sem crédito obrigatório; o Coverr tem a autorização das pessoas
filmadas; não pode revender nem subir os arquivos brutos em outro lugar, por isso eles não ficam no
repositório, só o link em `preparar.sh`):
- coverr.co/videos/mom-hugs-her-son-near-the-christmas-tree-aau6cs4eaa (trecho 2,3 s a 3,6 s)
- coverr.co/videos/family-takes-a-selfie-near-christmas-tree-trqezma3de (trecho 6,8 s a 9,1 s)

Na saída do último trecho há um zoom com desfoque, para casar com a transição que a Iasmin
já usa na volta para o doutor.

Histórico (11/12): três fotos escuras por IA (recusadas: "muito feias"); depois uma foto clara
em três enquadramentos ("pausa" aprovada; nos outros dois trechos pediram vídeo de família).

Legenda nas imagens: cópia do estilo da Iasmin (Montserrat ExtraBold, caixa alta, branca,
palavra por palavra, mesmo lugar e mesmos tempos). Logo: o mesmo dela, no mesmo lugar
(arquivo oficial da pasta "Integra - Logos", `img/integra-nome-negativo-transparente.png`).

Como refazer:
1. `bash preparar.sh /caminho/do/video.mov` (quadro da capa e os dois trechos do Coverr em pé)
2. `node renderizar.js /caminho/do/video.mov` (gera o MP4 e a capa na pasta `integra-natal-boas-festas-dez`)

Tempos das imagens e das legendas: `timeline.json`. Cena: `cena.html`. Capa: `capa.html`.
