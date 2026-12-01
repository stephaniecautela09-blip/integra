"""Ajusta o fundo dos renders escolhidos para o Petróleo exato (#12403C) e cria o R3 'inteiro' (enxerto já cor de osso)."""
import numpy as np
from PIL import Image
PET = np.array([18, 64, 60], np.float32)
def fundo_petroleo(src, dst):
    a = np.asarray(Image.open(src).convert("RGB")).astype(np.float32)
    bg = np.median(np.concatenate([a[:40, :40].reshape(-1, 3), a[:40, -40:].reshape(-1, 3), a[-40:, :40].reshape(-1, 3), a[-40:, -40:].reshape(-1, 3)]), 0)
    d = np.linalg.norm(a - bg, axis=2); m = np.clip(1 - d / 70, 0, 1)[..., None]
    out = np.clip(a + m * (PET - bg), 0, 255).astype(np.uint8)
    Image.fromarray(out).save(dst); return out
fundo_petroleo("renders/opcoes/r1-b.png", "renders/R1-osso-com-vao.png")
fundo_petroleo("renders/opcoes/r2-b.png", "renders/R2-enxerto-encaixando.png")
r3 = fundo_petroleo("renders/opcoes/r3-c.png", "renders/R3-enxerto-cor-areia.png").astype(np.float32)
Image.open("renders/opcoes/r4-b.png").convert("RGB").save("renders/R4-textura-porosa.png")
# R3 inteiro: troca o tom areia do meio pelo tom osso, mantendo a luz
mx, mn = r3.max(2), r3.min(2); sat = (mx - mn) / np.maximum(mx, 1); val = mx / 255
osso = (val > 0.55) & (sat < 0.12)
ref = np.median(r3[osso], 0); Lref = ref.mean()
L = r3.mean(2, keepdims=True)
alvo = ref * np.clip(L / Lref, 0.95, 1.05)
m = (np.clip((sat - 0.12) / 0.12, 0, 1) * (val > 0.45))[..., None]
out = np.clip(r3 * (1 - m) + alvo * m, 0, 255).astype(np.uint8)
Image.fromarray(out).save("renders/R3-osso-inteiro.png")
print("ok", ref)
