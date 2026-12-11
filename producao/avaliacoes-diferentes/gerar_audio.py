"""Monta o áudio final e a linha do tempo (timeline.json) do Reels "avaliações diferentes".

Voz: a do próprio Dr. Gustavo, tirada do vídeo editado pela Iasmin (audio/fala-original.m4a).
 - 0 a 5,233 s: o começo editado pela Iasmin (rosto + trilha + transição). Fica INTACTO: sem mudar
   volume, sem filtro, sem efeito por cima.
 - 5,22 s em diante: só a voz, no mesmo volume do começo.
Efeito (ElevenLabs, no seu próprio fluxo): efeito-02-tom-suave-final.
Trilha: piano calmo sintetizado aqui (sem direitos autorais), entra só depois do começo.

Uso: python3 gerar_audio.py
"""
import json, os, subprocess
import numpy as np
import pyloudnorm as pyln
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

AQUI = os.path.dirname(os.path.abspath(__file__))
AUDIO = os.path.join(AQUI, "audio")
ENTREGA = os.path.abspath(os.path.join(AQUI, "..", "..", "integra-avaliacoes-diferentes-11-12"))
SR = 48000
DURACAO = 31.8          # vídeo inteiro (tela final fica ~1,6 s depois da última palavra)
CORTE_ROSTO = 5.2333    # fim do começo da Iasmin: pico do clarão laranja (quadro 158)
INICIO_VOZ = 5.22       # onde começa a parte só de voz (antes disso é a transição do CapCut)

def ler(caminho, canais=1):
    tmp = os.path.join(AUDIO, "_tmp.wav")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", caminho, "-ac", str(canais), "-ar", str(SR), tmp], check=True)
    sr, d = wavfile.read(tmp); os.remove(tmp)
    return d.astype(np.float32) / 32768.0

def rampa(n, sobe=True):
    r = np.linspace(0, 1, n, dtype=np.float32)
    return r if sobe else r[::-1]

# ---------------------------------------------------------------- palavras e blocos de legenda
bruto = json.load(open(os.path.join(AUDIO, "palavras-elevenlabs.json"), encoding="utf-8"))["words"]
palavras = []
for w in bruto:
    t = w["text"]
    if t == "Integra": t = "Íntegra"                       # nome com acento
    palavras.append({"t": t, "i": w["start"], "f": w["end"]})
# "avalie e reconstruir": o "e" (0,02 s) é ruído da transcrição; o slogan fica certo na tela
k = next(j for j, w in enumerate(palavras) if w["t"] == "avalie")
if palavras[k + 1]["t"] == "e":
    palavras[k]["f"] = palavras[k + 1]["f"]; del palavras[k + 1]

LEGENDAS = [  # palavra-chave entre *asteriscos* fica em argila
    "A *aparência* do problema", "ou a descrição da *dor*", "não conta toda a *história*.",
    "*Histórico*, tempo de evolução,", "limitações, anatomia e *objetivos*",
    "influenciam *totalmente* a avaliação.", "*Copiar* uma solução", "ou *comparar* casos",
    "pode levar a conclusões *inadequadas*.", "Converse com o *médico*.",
    "Entre em contato com a *Íntegra Centro-Oeste*.",
]
i0 = next(j for j, w in enumerate(palavras) if w["t"] == "A")   # primeira palavra depois do rosto
blocos, j = [], i0
for leg in LEGENDAS:
    n = len(leg.split())
    limpo = [x.replace("*", "") for x in leg.split()]
    assert [w["t"] for w in palavras[j:j + n]] == limpo, (limpo, [w["t"] for w in palavras[j:j + n]])
    blocos.append({"texto": leg, "ini": palavras[j]["i"], "fim": palavras[j + n - 1]["f"], "i0": j, "n": n})
    j += n
slogan = {"i0": j, "n": len(palavras) - j}
assert " ".join(w["t"] for w in palavras[j:]) == "Antes de desistir, avalie reconstruir."

cenas = [0.0, CORTE_ROSTO, 10.35, 15.70, 18.60, 24.35, 28.00]
json.dump({"duracao": DURACAO, "corte_rosto": CORTE_ROSTO, "quadros_rosto": 157,
           "palavras": palavras, "blocos": blocos, "slogan": slogan, "cenas": cenas},
          open(os.path.join(AQUI, "timeline.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# ---------------------------------------------------------------- voz
x2 = ler(os.path.join(AUDIO, "fala-original.m4a"), 2)        # estéreo, como a Iasmin entregou
med = pyln.Meter(SR)
c = int(CORTE_ROSTO * SR)
p1 = x2[:c].copy()                                             # começo intacto (ganho 1,0)
p2 = x2[int(INICIO_VOZ * SR):].mean(axis=1)
p2 = sosfilt(butter(2, 70, "highpass", fs=SR, output="sos"), p2).astype(np.float32)
alvo = med.integrated_loudness(p1)                             # a voz segue no volume do começo
p2 *= 10 ** ((alvo - med.integrated_loudness(np.stack([p2, p2], 1))) / 20)
f = int(0.03 * SR); p2[:f] *= rampa(f)

n = int(DURACAO * SR)
voz = np.zeros(n, np.float32)
a = int(INICIO_VOZ * SR); voz[a: a + len(p2)] += p2[: n - a]
voz[:c] *= 0                                                   # antes do corte só vale o original

# ---------------------------------------------------------------- trilha própria (piano calmo)
def trilha(dur):
    m = int(dur * SR); out = np.zeros(m, np.float32); t = np.arange(int(4.5 * SR)) / SR
    def nota(fr, amp):
        s = sum(np.sin(2 * np.pi * fr * h * t) * (0.6 ** (h - 1)) / h for h in range(1, 5))
        return (s * np.exp(-t * 1.1) * (1 - np.exp(-t * 300)) * amp).astype(np.float32)
    hz = lambda mi: 440 * 2 ** ((mi - 69) / 12)
    acordes = [[53, 60, 65, 69], [48, 55, 64, 67], [57, 64, 69, 72], [55, 62, 67, 71]]  # Fá, Dó, Lá m, Sol
    batida, tt, i = 60 / 66, 0.0, 0
    while tt < dur:
        ac = acordes[(i // 4) % 4]
        for jj, mi in enumerate([ac[0] - 12] + ac[1:] if i % 4 == 0 else [ac[i % 4]]):
            kk = int((tt + jj * 0.02) * SR); s = nota(hz(mi), 0.5 if jj == 0 else 0.3)
            out[kk: kk + len(s)] += s[: max(0, min(len(s), m - kk))]
        tt += batida * 2; i += 1
    out = sosfilt(butter(2, 2400, "lowpass", fs=SR, output="sos"), out)
    fade = np.ones(m, np.float32); fi, fo = int(0.8 * SR), int(2.4 * SR)
    fi = int(0.5 * SR); fade[:fi] = rampa(fi); fade[-fo:] = rampa(fo, False)
    return (out * fade).astype(np.float32)

def rms(s):
    s = s[np.abs(s) > 0.02]; return float(np.sqrt(np.mean(s ** 2))) if len(s) else 1e-6

INICIO_TRILHA = CORTE_ROSTO
mus = trilha(DURACAO - INICIO_TRILHA)
mus *= 0.11 * rms(p2) / rms(mus)
mix = voz.copy(); a = int(INICIO_TRILHA * SR); mix[a: a + len(mus)] += mus[: n - a]

# ---------------------------------------------------------------- efeito
def por(nome, t0, pico_rel):
    s = ler(os.path.join(ENTREGA, nome)); s *= pico_rel * np.abs(p2).max() / (np.abs(s).max() + 1e-9)
    a = int(t0 * SR); mix[a: a + len(s)] += s[: max(0, n - a)]
por("efeito-02-tom-suave-final.mp3", 28.00, 0.30)               # entra com a tela final

# junta: começo original (estéreo, intacto) + resto (mono nos dois canais)
est = np.stack([mix, mix], 1)
est[:c] = p1
pico = np.abs(est[c:]).max()
if pico > 0.89: est[c:] *= 0.89 / pico                         # só o trecho novo é ajustado, se precisar
print("volume do começo:", round(alvo, 1), "LUFS · pico do trecho novo:", round(20 * np.log10(np.abs(est[c:]).max()), 1), "dB")
wavfile.write(os.path.join(AUDIO, "mix.wav"), SR, (est * 32767).astype(np.int16))
print("ok: audio/mix.wav e timeline.json ·", len(palavras), "palavras ·", len(blocos), "blocos de legenda")
