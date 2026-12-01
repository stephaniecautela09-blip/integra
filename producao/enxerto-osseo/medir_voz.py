"""Mede volume, sopro (quanto da fala é sussurro) e altura da voz em trechos de um áudio."""
import subprocess, sys, json, numpy as np
SR = 16000
def ler(c):
    d = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", c, "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"], capture_output=True).stdout
    return np.frombuffer(d, np.int16).astype(np.float32) / 32768
def medir(v, a, b):
    s = v[int(a * SR):int(b * SR)]; n = 640; per, f0s, en = [], [], []
    for i in range(0, len(s) - n, 160):
        x = s[i:i + n]; e = np.sqrt((x ** 2).mean())
        if e < 0.01: continue
        x = x - x.mean(); ac = np.correlate(x, x, "full")[n - 1:]; ac /= ac[0] + 1e-9
        lo, hi = SR // 300, SR // 70; k = lo + int(np.argmax(ac[lo:hi]))
        per.append(ac[k]); en.append(e); f0s.append(SR / k if ac[k] > 0.5 else np.nan)
    per = np.array(per); f0 = np.array(f0s)
    return {"volume_db": round(20 * np.log10(np.sqrt(np.mean(np.array(en) ** 2))), 1),
            "voz_cheia_%": round(100 * (per > 0.5).mean()), "periodicidade": round(float(np.median(per)), 2),
            "altura_hz": round(float(np.nanmedian(f0)), 0)}
if __name__ == "__main__":
    v = ler(sys.argv[1])
    for par in sys.argv[2:]:
        a, b = map(float, par.split(":")); print(par, medir(v, a, b))
