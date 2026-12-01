"""Mixagem do Reels Íntegra 01/12 (enxerto ósseo).
Usa a locução e os efeitos gerados no ElevenLabs (fluxos "Integra · 01-12 · ...") e o tempo de cada palavra
da transcrição do próprio ElevenLabs (audio/palavras-elevenlabs.json). Abre pausas naturais, gera a trilha
(piano composto aqui, sem direitos de terceiros), mixa e escreve timeline.json e a legenda .srt.
Uso: python3 gerar_audio.py"""
import json, os, re, subprocess, unicodedata
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

AQUI = os.path.dirname(os.path.abspath(__file__))
AUDIO = os.path.join(AQUI, "audio")
ENTREGA = os.path.abspath(os.path.join(AQUI, "..", "..", "integra-reels-01-12-enxerto"))
SR = 44100
INICIO_VOZ = 0.0
CAUDA = 3.6

TEXTO = open(os.path.join(AUDIO, "texto.txt"), encoding="utf-8").read()
LEGENDAS = [
    "Faltou um *pedaço* do osso.",
    "Depois de um *acidente grave*", "ou de uma *infecção*,", "o osso pode *perder um pedaço*.", "E fica um *vão*.",
    "E nem sempre o osso consegue", "atravessar esse vão *sozinho*.",
    "É aí que pode entrar o *enxerto ósseo*:", "osso colocado no vão para servir de *ponte*.",
    "Esse osso pode vir do *próprio paciente*,", "de um *banco de ossos*", "ou de um *material que imita o osso*.",
    "Com o tempo, o corpo usa", "essa ponte como *guia*", "e troca por *osso novo*,", "do *próprio corpo*.",
    "O enxerto não é a *única técnica*.", "Qual serve para cada caso,", "só a *avaliação* diz.",
    "Antes de desistir, avalie *reconstruir*.",
]
def norm(p):
    p = unicodedata.normalize("NFD", p.lower()); p = "".join(c for c in p if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]", "", p)
PALAVRAS = TEXTO.split()
assert [norm(w) for w in " ".join(LEGENDAS).replace("*", "").split()] == [norm(w) for w in PALAVRAS]

def ff(*a): subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *a], check=True)
def ler(c):
    t = c + ".tmp.wav"; ff("-i", c, "-ac", "1", "-ar", str(SR), t); sr, d = wavfile.read(t); os.remove(t)
    return d.astype(np.float32) / 32768.0
def gravar_mp3(s, c):
    t = c + ".tmp.wav"; wavfile.write(t, SR, (np.clip(s, -1, 1) * 32767).astype(np.int16))
    ff("-i", t, "-codec:a", "libmp3lame", "-b:a", "192k", c); os.remove(t)

# A tomada nova (eleven_v4) já vem com respiro natural: nenhuma pausa é colada na edição.
PAUSA = {}
PAUSA_FIM_DE_LINHA = 0.0
PAUSA_GANCHO = 0.0

def espacar(voz, palavras):
    fins, k = set(), -1
    for linha in TEXTO.split("\n"): k += len(linha.split()); fins.add(k)
    pedacos, novas, ini, desl, fade = [], [], 0, 0.0, int(0.008 * SR)
    for i, (w, s, e) in enumerate(palavras):
        novas.append((w, s + desl, e + desl))
        if i == len(palavras) - 1: break
        alvo = PAUSA_GANCHO if i == 4 else (PAUSA_FIM_DE_LINHA if i in fins else PAUSA.get(w[-1], 0))
        gap = palavras[i + 1][1] - e; extra = alvo - gap
        if extra <= 0.02: continue
        corte = int((e + min(gap / 2, 0.06)) * SR)
        tr = voz[ini:corte].copy(); tr[-fade:] *= np.linspace(1, 0, fade)
        pedacos += [tr, np.zeros(int(extra * SR), np.float32)]; ini = corte; desl += extra
        voz[corte:corte + fade] *= np.linspace(0, 1, fade)
    pedacos.append(voz[ini:])
    return np.concatenate(pedacos), novas

def trilha(dur):
    """Piano calmo composto aqui (Lá menor – Fá – Dó – Sol), sintetizado: sem direitos de terceiros."""
    n = int(dur * SR); out = np.zeros(n, np.float32); x = np.arange(int(4.5 * SR)) / SR
    def nota(f, a):
        s = sum(np.sin(2 * np.pi * f * h * x) * (0.6 ** (h - 1)) / h for h in range(1, 5))
        return (s * np.exp(-x * 1.1) * (1 - np.exp(-x * 300)) * a).astype(np.float32)
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)
    ac = [[57, 64, 69, 72], [53, 60, 65, 69], [48, 55, 64, 67], [55, 62, 67, 71]]
    bat, t, i = 60 / 66, 0.0, 0
    while t < dur:
        a = ac[(i // 4) % 4]
        for j, m in enumerate([a[0] - 12] + a[1:] if i % 4 == 0 else [a[i % 4]]):
            k = int((t + j * 0.02) * SR); s = nota(hz(m), 0.5 if j == 0 else 0.3)
            out[k:k + len(s)] += s[:max(0, min(len(s), n - k))]
        t += bat * 2; i += 1
    out = sosfilt(butter(2, 2500, "lowpass", fs=SR, output="sos"), out)
    f = np.ones(n); f[:SR] = np.linspace(0, 1, SR); f[-int(2.5 * SR):] = np.linspace(1, 0, int(2.5 * SR))
    return (out * f).astype(np.float32)

def rms(s):
    s = s[np.abs(s) > 0.02]; return float(np.sqrt(np.mean(s ** 2))) if len(s) else 1e-6
def srt_t(t):
    ms = int(round(t * 1000)); return f"{ms//3600000:02d}:{ms//60000%60:02d}:{ms//1000%60:02d},{ms%1000:03d}"

def main():
    ws = [w for w in json.load(open(os.path.join(AUDIO, "palavras-final.json")))["words"] if w.get("type", "word") == "word" and not w["text"].startswith("[") and not w["text"].endswith("]")]
    pal = [(w["text"], w["start"], w["end"]) for w in ws]
    assert [norm(p[0]) for p in pal] == [norm(w) for w in PALAVRAS], "transcrição não bate com o texto"
    voz, pal = espacar(ler(os.path.join(AUDIO, "locucao-final.wav")), pal)
    gravar_mp3(voz, os.path.join(ENTREGA, "integra-reels-01-12-locucao.mp3"))
    pal = [(w, s + INICIO_VOZ, e + INICIO_VOZ) for w, s, e in pal]
    blocos, i = [], 0
    for leg in LEGENDAS:
        n = len(leg.split()); w = pal[i:i + n]
        blocos.append({"texto": leg, "ini": w[0][1], "fim": w[-1][2], "i0": i, "n": n}); i += n
    dur = pal[-1][2] + CAUDA
    B = lambda k: blocos[k]["ini"]
    def tp(alvo, depois=0):
        for k, (w, s, e) in enumerate(pal):
            if k >= depois and norm(w) == alvo: return s
        raise KeyError(alvo)
    i8 = blocos[8]["i0"]
    cenas = [0.0, B(1) - 0.1, B(3) - 0.1, B(5) - 0.12, B(7) - 0.12, tp("para", i8) - 0.08, B(9) - 0.12,
             B(12) - 0.12, B(13) - 0.08, B(14) - 0.08, B(16) - 0.12, B(19) - 0.12]
    ev = {"colocado": tp("colocado"), "ponte": tp("ponte", i8), "vao": tp("vao", blocos[4]["i0"]),
          "enxerto": tp("enxerto"), "proprio": tp("proprio", blocos[9]["i0"]), "banco": B(10), "material": B(11),
          "novo": tp("novo"), "avaliacao": tp("avaliacao"), "sozinho": tp("sozinho"), "fim_fala": pal[-1][2],
          "pedaco1": tp("pedaco"), "pedaco2": tp("pedaco", blocos[3]["i0"]), "avalie": tp("avalie")}
    tl = {"duracao": round(dur, 3), "blocos": blocos, "cenas": [round(c, 3) for c in cenas], "eventos": ev,
          "palavras": [{"p": w, "i": round(s, 3), "f": round(e, 3)} for w, s, e in pal]}
    json.dump(tl, open(os.path.join(AQUI, "timeline.json"), "w"), ensure_ascii=False, indent=1)
    # legenda .srt (mesmos blocos da legenda queimada)
    with open(os.path.join(ENTREGA, "integra-reels-01-12-legenda.srt"), "w", encoding="utf-8") as f:
        for k, b in enumerate(blocos):
            fim = min(blocos[k + 1]["ini"] - 0.10, b["fim"] + 0.6) if k + 1 < len(blocos) else b["fim"] + 1.2
            f.write(f"{k+1}\n{srt_t(0 if k == 0 else max(0, b['ini'] - 0.08))} --> {srt_t(fim)}\n{b['texto'].replace('*', '')}\n\n")
    # mixagem
    n = int(dur * SR) + SR; mix = np.zeros(n, np.float32)
    v = voz / max(1e-6, rms(voz)) * 0.12
    def por(s, t, g):
        k = int(max(0, t) * SR); m = min(len(s), n - k); mix[k:k + m] += s[:m] * g
    por(v, INICIO_VOZ, 1.0)
    db = lambda x: 10 ** (x / 20)
    def pk(s):
        s = s / max(1e-6, np.max(np.abs(s))); k = int(np.argmax(np.abs(s) > 0.06)); return s[max(0, k - int(0.004 * SR)):]
    ab, enc, wh = pk(ler(os.path.join(AUDIO, "sfx-abertura.mp3"))), pk(ler(os.path.join(AUDIO, "sfx-encaixe.mp3"))), pk(ler(os.path.join(AUDIO, "sfx-transicao.mp3")))
    por(ab[:int(2.2 * SR)] * np.linspace(1, 0, min(len(ab), int(2.2 * SR))) ** 0.5, 0.0, 0.30)
    por(enc, ev["colocado"] - 0.02, 0.26)
    por(enc, ev["ponte"] + 0.05, 0.26 * db(-5))
    por(wh, cenas[1] - 0.2, 0.22 * db(-6))
    for t0 in (ev["proprio"] - 0.06, ev["banco"] - 0.06, ev["material"] - 0.06): por(wh, t0 - 0.12, 0.22 * db(-15))
    por(wh, cenas[-1] - 0.22, 0.22 * db(-6))
    # trilha: ElevenLabs Music (fluxo "Integra · 01-12 · Trilha"), instrumental
    m = ler(os.path.join(AUDIO, "trilha.mp3"))[:n]; m = np.pad(m, (0, n - len(m)))
    fi, fo = int(0.4 * SR), int(2.8 * SR); fim = int(dur * SR)
    env = np.ones(n, np.float32); env[:fi] = np.linspace(0, 1, fi); env[fim - fo:fim] = np.linspace(1, 0, fo); env[fim:] = 0
    mix += m / rms(m) * 0.12 * db(-19) * env
    mix = mix / max(1.0, np.max(np.abs(mix)) / 0.95)
    wavfile.write(os.path.join(AUDIO, "mix.wav"), SR, (mix * 32767).astype(np.int16))
    print(f"ok · duração {dur:.2f}s · voz {len(voz)/SR:.2f}s")

if __name__ == "__main__":
    main()
