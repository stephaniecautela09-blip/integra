"""Baixa as fotos de uso livre escolhidas (fotos.json), corta em 9:16 no ponto certo e dá o mesmo tom a todas.

Cada foto em fotos.json: cena, arquivo de origem (url), página da foto, licença, autor e o recorte:
  foco_x / foco_y = centro do recorte (0 a 1, na foto original); largura = largura do recorte (0 a 1 da largura original).
Saída: img/fotos/cena-N.jpg (1242 x 2208, um pouco maior que a tela, para o movimento leve não perder nitidez).

Uso: python3 preparar_fotos.py
"""
import json, os, time, urllib.error, urllib.request
import numpy as np
from PIL import Image, ImageOps

AQUI = os.path.dirname(os.path.abspath(__file__))
ORIG = os.path.join(AQUI, "img", "fotos-originais")
SAIDA = os.path.join(AQUI, "img", "fotos")
UA = {"User-Agent": "ReelsFotosLivres/1.0 (busca de fotos de uso livre)"}
LARG, ALT = 1242, 2208


def baixar(url, destino):
    if os.path.exists(destino) and os.path.getsize(destino) > 10000:
        return
    for t in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
                open(destino, "wb").write(r.read()); return
        except urllib.error.HTTPError as e:
            if e.code != 429: raise
            time.sleep(10 * (t + 1))
    raise SystemExit(f"não consegui baixar {url}")


def versao_grande(url, largura=3840):
    """O Commons não deixa baixar o original direto daqui; a versão de 3840 px de largura basta para o vídeo."""
    pref = "https://upload.wikimedia.org/wikipedia/commons/"
    if not url.startswith(pref): return url
    resto = url[len(pref):]; nome = resto.rsplit("/", 1)[1]
    return f"https://thumb.wikimedia.org/wikipedia/commons/thumb/{resto}/{largura}px-{nome}"


def tom(img, f):
    """Tom único e discreto: um pouco menos de cor, preto levemente lavado, puxado para o quente, grão sutil."""
    a = np.asarray(img).astype(np.float32) / 255
    cinza = a.mean(axis=2, keepdims=True)
    a = cinza + (a - cinza) * f.get("cor", 0.82)
    a = a * (1 + f.get("luz", 0.0))
    a = 0.035 + a * 0.95                                   # preto levemente lavado
    a *= np.array([1.025, 1.0, 0.955], np.float32)          # quente
    rng = np.random.default_rng(7)
    a += rng.normal(0, 0.012, a.shape[:2])[..., None]       # grão
    return Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))


def main():
    os.makedirs(ORIG, exist_ok=True); os.makedirs(SAIDA, exist_ok=True)
    fotos = json.load(open(os.path.join(AQUI, "fotos.json")))
    for f in fotos:
        ext = os.path.splitext(f["url"].split("?")[0])[1].lower() or ".jpg"
        orig = os.path.join(ORIG, f"cena-{f['cena']}{ext}")
        baixar(versao_grande(f["url"]), orig)
        im = ImageOps.exif_transpose(Image.open(orig)).convert("RGB")
        if f.get("espelhar"): im = ImageOps.mirror(im)
        W, H = im.size
        cw = f["largura"] * W; ch = cw * 16 / 9
        if ch > H: ch = H; cw = ch * 9 / 16
        cx = min(max(f["foco_x"] * W, cw / 2), W - cw / 2); cy = min(max(f["foco_y"] * H, ch / 2), H - ch / 2)
        im = im.crop((round(cx - cw / 2), round(cy - ch / 2), round(cx + cw / 2), round(cy + ch / 2)))
        im = im.resize((LARG, ALT), Image.LANCZOS)
        tom(im, f).save(os.path.join(SAIDA, f"cena-{f['cena']}.jpg"), quality=90)
        print(f"cena {f['cena']}: {f['titulo']} ({f['licenca']}) recorte {round(cw)}x{round(ch)} de {W}x{H}")


if __name__ == "__main__":
    main()
