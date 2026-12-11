"""Prepara o áudio e a linha do tempo (timeline.json) do Reels de osteointegração.

Voz: a do próprio Dr. Gustavo, tirada do vídeo que ele gravou (nada de voz artificial).
Tempo de cada palavra: transcrição feita aqui (faster-whisper), em audio/transcricao-whisper.json.
Efeito de transição: o mesmo do ElevenLabs usado no Reels de fratura por estresse.
Trilha: piano calmo criado aqui mesmo, sem direitos autorais.

Uso: python3 preparar.py  (depois: node renderizar.js)
"""
import json, os, re, subprocess, sys, unicodedata
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

AQUI = os.path.dirname(os.path.abspath(__file__))
AUDIO = os.path.join(AQUI, "audio")
VIDEO = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("VIDEO_ORIGINAL", "")
SFX_WHOOSH = os.path.join(AQUI, "..", "..", "integra-fratura-por-estresse-26-11", "sfx-transicao-suave.mp3")
SR = 44100
FIM_ROSTO = 6.28      # fim da chamada com o rosto
TELA_FINAL = 59.20    # começo da tela final
DURACAO = 62.6

# Legenda: um bloco por linha; *palavra* fica em argila. Tem de bater, palavra por palavra, com a fala.
LEGENDAS = [
    "Você sabia que depois da *amputação*",
    "é possível ainda se fazer uma *cirurgia*",
    "para poder *conectar*",
    "a prótese *diretamente no osso*",
    "sem a necessidade daquele *encaixe tradicional?*",
    "Essa técnica é chamada de *osteointegração.*",
    "Por meio de um *implante metálico*",
    "que é *integrado* diretamente ao osso,",
    "nós conseguimos conectar a prótese",
    "ao *esqueleto* do paciente.",
    "Em alguns *casos selecionados*",
    "em que o paciente enfrenta *dificuldades*",
    "com a prótese de *encaixe tradicional,*",
    "essa tecnologia pode proporcionar",
    "um maior conforto, mais estabilidade,",
    "mobilidade e principalmente *autonomia*",
    "para o paciente.",
    "Mas atenção, essa técnica",
    "*não é indicada* para todos.",
    "Existem alguns *riscos,* como infecção,",
    "e a recuperação exige um *acompanhamento*",
    "de perto por um especialista.",
    "Lembrem-se que a amputação *não encerra*",
    "as possibilidades de *reconstrução*",
    "e *reabilitação* funcional.",
    "Conhece alguém que enfrenta",
    "dificuldades com o uso de *prótese?*",
    "*Compartilha* esse vídeo com essa pessoa.",
]

def norm(p):
    p = unicodedata.normalize("NFD", p.lower())
    p = "".join(c for c in p if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]", "", p)

def palavras_da_fala():
    segs = json.load(open(os.path.join(AUDIO, "transcricao-whisper.json")))
    ws = [(w["p"].strip(), w["i"], w["f"]) for s in segs for w in s["palavras"]]
    out = []
    for w, i, f in ws:
        if w == "-se" and out:                       # "Lembrem" + "-se"
            p, i0, _ = out.pop(); out.append((p + "-se", i0, f)); continue
        if norm(w) == "osso" and i > 55:             # "com o uso de prótese" (a transcrição ouviu "osso")
            m = i + (f - i) * 0.35; out += [("o", i, m), ("uso", m, f)]; continue
        if norm(w) == "exigem": w = "exige"
        out.append((w, i, f))
    return out

def ff(*args):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args], check=True)

def ler(caminho):
    tmp = os.path.join(AUDIO, "_tmp.wav")
    ff("-i", caminho, "-vn", "-ac", "1", "-ar", str(SR), tmp)
    _, d = wavfile.read(tmp); os.remove(tmp)
    return d.astype(np.float32) / 32768.0

def rms(s):
    s = s[np.abs(s) > 0.02]; return float(np.sqrt(np.mean(s ** 2))) if len(s) else 1e-6

def trilha(dur):
    n = int(dur * SR); out = np.zeros(n, np.float32); x = np.arange(int(4.5 * SR)) / SR
    def nota(f, amp):
        s = sum(np.sin(2 * np.pi * f * h * x) * (0.6 ** (h - 1)) / h for h in range(1, 5))
        return (s * np.exp(-x * 1.1) * (1 - np.exp(-x * 300)) * amp).astype(np.float32)
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)
    acordes = [[57, 64, 69, 72], [53, 60, 65, 69], [48, 55, 64, 67], [55, 62, 67, 71]]  # Lá m, Fá, Dó, Sol
    batida, t, i = 60 / 64, 0.0, 0
    while t < dur:
        ac = acordes[(i // 4) % 4]
        for j, m in enumerate([ac[0] - 12] + ac[1:] if i % 4 == 0 else [ac[(i % 4)]]):
            k = int((t + j * 0.02) * SR); s = nota(hz(m), 0.5 if j == 0 else 0.3)
            out[k:k + len(s)] += s[: max(0, min(len(s), n - k))]
        t += batida * 2; i += 1
    out = sosfilt(butter(2, 2500, "lowpass", fs=SR, output="sos"), out)
    fade = np.ones(n); f = int(2.8 * SR); fade[:int(1.0 * SR)] = np.linspace(0, 1, int(1.0 * SR)); fade[-f:] = np.linspace(1, 0, f)
    return (out * fade).astype(np.float32)

def main():
    palavras = palavras_da_fala()
    leg_pal = " ".join(LEGENDAS).replace("*", "").split()
    assert len(leg_pal) == len(palavras), (len(leg_pal), len(palavras))
    difere = [(a, b[0]) for a, b in zip(leg_pal, palavras) if norm(a) != norm(b[0])]
    assert not difere, difere
    blocos, i = [], 0
    for leg in LEGENDAS:
        n = len(leg.split()); ws = palavras[i:i + n]
        blocos.append({"texto": leg, "ini": ws[0][1], "fim": ws[-1][2], "i0": i, "n": n}); i += n
    B = lambda k: blocos[k]["ini"]
    cenas = [0.0, FIM_ROSTO, B(5) - 0.16, B(6) - 0.12, B(8) - 0.10, B(10) - 0.14, B(13) - 0.30,
             B(17) - 0.14, B(19) - 0.12, B(22) - 0.12, B(25) - 0.12, TELA_FINAL]
    tl = {"duracao": DURACAO, "fimRosto": FIM_ROSTO, "blocos": blocos, "cenas": [round(c, 3) for c in cenas],
          "palavras": [{"p": w, "i": round(s, 3), "f": round(e, 3)} for w, s, e in palavras]}
    json.dump(tl, open(os.path.join(AQUI, "timeline.json"), "w"), ensure_ascii=False, indent=1)

    if not VIDEO:
        print("timeline.json pronto (para a mixagem, passe o vídeo original: python3 preparar.py VIDEO.mov)"); return
    n = int(DURACAO * SR); mix = np.zeros(n, np.float32)
    voz = ler(VIDEO); voz = voz / rms(voz) * 0.12
    corte = int(TELA_FINAL * SR); voz = voz[:corte]
    voz[-int(0.05 * SR):] *= np.linspace(1, 0, int(0.05 * SR))
    mix[:len(voz)] += voz
    db = lambda x: 10 ** (x / 20)
    who = ler(SFX_WHOOSH); who = who / np.max(np.abs(who)); who = who[max(0, int(np.argmax(np.abs(who) > 0.08)) - 220):]
    def por(sinal, t, ganho):
        k = int(t * SR); m = min(len(sinal), n - k); mix[k:k + m] += sinal[:m] * ganho
    por(who, FIM_ROSTO - 0.2, 0.30 * db(-6))          # saída do rosto
    for tc in cenas[2:-1]: por(who, tc - 0.18, 0.30 * db(-14))
    por(who, TELA_FINAL - 0.25, 0.30 * db(-8))
    m = trilha(DURACAO); m = m / rms(m) * 0.12 * db(-23); mix += m
    mix = mix / max(1.0, np.max(np.abs(mix)) / 0.95)
    wavfile.write(os.path.join(AUDIO, "mix.wav"), SR, (mix * 32767).astype(np.int16))
    print(f"ok · {len(palavras)} palavras · {len(blocos)} blocos · duração {DURACAO}s")

if __name__ == "__main__":
    main()
