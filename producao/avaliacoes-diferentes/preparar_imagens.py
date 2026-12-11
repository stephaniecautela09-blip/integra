"""Prepara as imagens reais do Reels "avaliações diferentes" (quadro a quadro, para o renderizador).

Imagens: vídeos gratuitos do Coverr (licença Coverr: uso comercial liberado, sem crédito obrigatório).
A lista com o link de cada vídeo fica em coverr/fontes.json. Nenhum é gerado por IA (conferido no site).
A cena "Converse com o médico" usa o próprio Dr. Gustavo em movimento (câmera lenta), recortado da gravação
original em 4K de um jeito que não pega as legendas nem a marca que a Iasmin pôs no começo.

Uso: python3 preparar_imagens.py   (depois de gerar_audio.py, que cria timeline.json)
Saída: clipes/<trecho>/f0001.jpg ... e cortes.json (em que segundo entra cada imagem).
"""
import json, math, os, shutil, subprocess

AQUI = os.path.dirname(os.path.abspath(__file__))
TL = json.load(open(os.path.join(AQUI, "timeline.json"), encoding="utf-8"))
FONTES = json.load(open(os.path.join(AQUI, "coverr", "fontes.json"), encoding="utf-8"))
W = lambda k: TL["palavras"][k]["i"]          # início da palavra k (ver timeline.json)
CORTE = TL["corte_rosto"]                     # fim do começo editado pela Iasmin
FPS = 30

# trecho: (nome, vídeo, entra em (s), sai em (s), ponto de início no vídeo, foco horizontal 0-1, tipo)
TRECHOS = [
    ("p1",       "p1",       CORTE,        W(19) - 0.10, 1.0, None, "painel"),   # dor no joelho · pessoa 1
    ("p2",       "p2",       CORTE,        W(19) - 0.10, 0.0, None, "painel"),   # mão no joelho · pessoa 2 (mais lento: a câmera sobe para o rosto depois de 2,2 s)
    ("historia", "historia", W(19) - 0.10, W(24) - 0.12, 5.0, 0.42, "quadro"),   # "não conta toda a história"
    ("notas",    "notas",    W(24) - 0.12, W(25) - 0.12, 1.0, 0.62, "quadro"),   # Histórico
    ("relogio",  "relogio",  W(25) - 0.12, W(28) - 0.12, 3.5, 0.33, "quadro"),   # Tempo de evolução
    ("escada",   "escada",   W(28) - 0.12, W(29) - 0.12, 1.0, 0.50, "quadro"),   # Limitações
    ("bike",     "pernas",   W(29) - 0.12, W(31) - 0.12, 3.0, 0.50, "quadro"),   # Anatomia (pernas e joelhos)
    ("corrida",  "corrida",  W(31) - 0.12, W(32) - 0.12, 7.0, 0.50, "quadro"),   # Objetivos
    ("pressao",  "pressao",  W(32) - 0.12, W(36) - 0.12, 2.0, 0.45, "quadro"),   # "influenciam totalmente a avaliação"
    ("celular",  "celular",  W(36) - 0.12, W(39) - 0.10, 1.0, 0.47, "quadro"),   # "Copiar uma solução"
    ("laptop",   "laptop",   W(39) - 0.10, W(42) - 0.10, 2.0, 0.50, "quadro"),   # "ou comparar casos"
    ("duvida",   "duvida",   W(42) - 0.10, W(47) - 0.15, 1.0, 0.45, "quadro"),   # "conclusões inadequadas"
    ("gustavo1", "ORIGINAL", W(47) - 0.15, W(51) - 0.12, 0.05, None, "rosto"),  # "Converse com o médico." (plano médio)
    ("gustavo2", "ORIGINAL", W(51) - 0.12, TL["cenas"][6], 3.76, None, "rosto"), # "Entre em contato…" (mais perto)
]
QW, QH = 1037, 1080     # quadro 0,96:1 (aparece em 960 x 1000)
PW, PH = 948, 533       # painel 16:9 (aparece em 900 x 506)
COR = "eq=saturation=0.9:contrast=1.03"   # deixa as imagens com o mesmo tom
LENTO = {"p2": 1.5}                       # trechos em câmera lenta (fator)
# vídeo original da Iasmin em 4K (2160x3840); pode trocar o caminho pela variável ORIGINAL
ORIGINAL = os.environ.get("ORIGINAL", "/mnt/user-data/uploads/9351912d-2037-49b5-8b63-02ecd5f403ff/copy_86C378A2-78C1-438A-A577-D7B2B5359D90 (1).mov")
# recorte no 4K (x, y, largura, altura) e câmera lenta: trechos do começo sem troca de enquadramento
ROSTO = {"gustavo1": ((117, 520, 1766, 1840), 1 / 0.75),   # de 0,05 a ~1,25 s do original
         "gustavo2": ((206, 400, 1228, 1280), 1 / 0.55)}   # de 3,76 a ~5,0 s (acima da legenda "COMPLETAMENTE")

def baixar(nome):
    arq = os.path.join(AQUI, "coverr", nome + ".mp4")
    if not os.path.exists(arq):
        subprocess.run(["curl", "-s", "--max-time", "300", "-o", arq, FONTES[nome]["url_mp4"]], check=True)
    return arq

cortes = []
shutil.rmtree(os.path.join(AQUI, "clipes"), ignore_errors=True)
for nome, video, t0, t1, ini, foco, tipo in TRECHOS:
    pasta = os.path.join(AQUI, "clipes", nome); os.makedirs(pasta)
    n = math.ceil((t1 - t0 + 0.25) * FPS)
    if tipo == "rosto":
        (x, y, w, h), lento = ROSTO[nome]
        n = math.ceil((t1 - t0 + 0.05) * FPS)
        vf = (f"crop={w}:{h}:{x}:{y},scale={QW}:{QH}:flags=lanczos,setpts={lento:.4f}*PTS,"
              f"minterpolate=fps={FPS}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1,{COR}")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(ini), "-i", ORIGINAL, "-t", f"{n / FPS:.3f}",
                        "-vf", vf, "-q:v", "3", os.path.join(pasta, "f%04d.jpg")], check=True)
        n = len(os.listdir(pasta))
    else:
        lento = f"setpts={LENTO[nome]}*PTS," if nome in LENTO else ""
        if tipo == "painel": vf = f"{lento}fps={FPS},scale={PW}:{PH}:flags=lanczos,{COR}"
        else:
            x = int(min(max(foco * 1920 - QW / 2, 0), 1920 - QW))
            vf = f"fps={FPS},crop={QW}:{QH}:{x}:0,{COR}"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(ini), "-i", baixar(video), "-t", f"{n / FPS:.3f}",
                        "-vf", vf, "-q:v", "3", os.path.join(pasta, "f%04d.jpg")], check=True)
        n = len(os.listdir(pasta))
    cortes.append({"nome": nome, "t0": round(t0, 3), "t1": round(t1, 3), "tipo": tipo, "quadros": n,
                   "fonte": FONTES.get(video, {}).get("url_pagina", "gravação do Dr. Gustavo (vídeo da Iasmin)")})
    print(f"{nome:9} {t0:6.2f} → {t1:6.2f}  {n} quadros")
json.dump(cortes, open(os.path.join(AQUI, "cortes.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
