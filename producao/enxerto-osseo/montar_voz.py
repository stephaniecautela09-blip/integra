"""Monta a locução final: a abertura "Faltou um pedaço do osso." vem de uma tomada curta sem marcação de tom
(a marcação "suave" deixava o começo sussurrado), escolhida entre 3 pela medição de voz cheia igual à do meio do
vídeo (medir_voz.py); o resto vem da tomada principal (eleven_v4).
O tempo de cada palavra vem da transcrição real do áudio (ElevenLabs Scribe), não do alinhamento do texto.
Saída: audio/locucao-final.wav e audio/palavras-final.json"""
import json, os, re, subprocess, unicodedata
import numpy as np
from scipy.io import wavfile
AQUI = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(AQUI, "audio"); SR = 44100
def ler(c):
    d = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", c, "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"], capture_output=True).stdout
    return np.frombuffer(d, np.int16).astype(np.float32) / 32768
def norm(p):
    p = unicodedata.normalize("NFD", p.lower()); p = "".join(c for c in p if unicodedata.category(c) != "Mn"); return re.sub(r"[^a-z0-9]", "", p)
def rms(s):
    s = s[np.abs(s) > 0.02]; return float(np.sqrt(np.mean(s ** 2)))
TEXTO = open(os.path.join(A, "texto.txt"), encoding="utf-8").read().split()
orig, clip = ler(os.path.join(A, "locucao-v4-original.mp3")), ler(os.path.join(A, "abertura-sem-tom-a.mp3"))
so = [w for w in json.load(open(os.path.join(A, "stt-locucao-v4.json")))["words"] if w.get("type") == "word"]
sc = [w for w in json.load(open(os.path.join(A, "stt-abertura-sem-tom-a.json")))["words"] if w.get("type") == "word"]
assert [norm(w["text"]) for w in so] == [norm(w) for w in TEXTO], "transcrição da tomada principal não bate"
gancho = [w for w in sc if 3.3 < w["start"] < 5.1]; assert [norm(w["text"]) for w in gancho] == ["faltou", "um", "pedaco", "do", "osso"]
H0, H1, CORTE, INI = 3.44, 5.04, 2.30, 0.12
h = clip[int(H0 * SR):int(H1 * SR)].copy(); f = int(0.008 * SR); h[:f] *= np.linspace(0, 1, f); h[-2 * f:] *= np.linspace(1, 0, 2 * f)
h *= rms(orig) / rms(h)
fala_fim = INI + (gancho[-1]["end"] + 0.06 - H0)
ini_resto = fala_fim + 0.42 - (so[5]["start"] - CORTE)          # "Depois" 0,42 s depois do fim do gancho
r = orig[int(CORTE * SR):].copy(); r[:f] *= np.linspace(0, 1, f)
voz = np.zeros(int((ini_resto + len(r) / SR) * SR) + 10, np.float32)
k = int(INI * SR); voz[k:k + len(h)] += h
k = int(ini_resto * SR); voz[k:k + len(r)] += r
pal = [(TEXTO[i], w["start"] - H0 + INI, w["end"] - H0 + INI) for i, w in enumerate(gancho)]
pal += [(TEXTO[i], so[i]["start"] - CORTE + ini_resto, so[i]["end"] - CORTE + ini_resto) for i in range(5, len(so))]
wavfile.write(os.path.join(A, "locucao-final.wav"), SR, (np.clip(voz, -1, 1) * 32767).astype(np.int16))
json.dump({"words": [{"text": w, "type": "word", "start": round(s, 3), "end": round(e, 3)} for w, s, e in pal]},
          open(os.path.join(A, "palavras-final.json"), "w"), ensure_ascii=False, indent=0)
print(f"voz final {len(voz)/SR:.2f}s · gancho até {fala_fim:.2f}s · 'Depois' em {pal[5][1]:.2f}s")
