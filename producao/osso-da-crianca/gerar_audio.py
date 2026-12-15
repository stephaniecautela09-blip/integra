"""Monta o áudio do Reels "osso da criança" e a linha do tempo (timeline.json).

Usa os arquivos já gerados no ElevenLabs (pasta audio/):
- locucao-davi-andrei-original.mp3 (voz "Davi Andrei", multilíngue v2)
- palavras-elevenlabs.json (tempo de cada palavra, veio junto com a locução)
- sfx-pula-pula.mp3, sfx-galho-verde.mp3 (cada efeito no seu próprio fluxo)
- sfx-transicao-suave.mp3 (reaproveitado do Reels de 26/11)

Abre respiros na locução, mixa com os efeitos e uma trilha de piano feita aqui
(sem direitos autorais) e grava audio/mix.wav e timeline.json.

Uso: python3 gerar_audio.py
"""
import json, os, re, shutil, subprocess, unicodedata
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

AQUI = os.path.dirname(os.path.abspath(__file__))
AUDIO = os.path.join(AQUI, "audio")
ENTREGA = os.path.abspath(os.path.join(AQUI, "..", "..", "integra-osso-da-crianca-26-12"))
os.makedirs(ENTREGA, exist_ok=True)
SR = 44100
INICIO_VOZ = 0.25   # respiro antes da primeira palavra
CAUDA = 1.8         # tela final depois da última palavra (total fica abaixo de 30 s)

TEXTO = """Marque um pai ou uma mãe.
Caiu do pula-pula, chorou e voltou a brincar. Então não quebrou, né?
O osso da criança é mais flexível: ele dobra e trinca de um lado só, igual galho verde.
E tem a placa de crescimento, de onde o osso cresce. É a parte mais frágil.
Fratura ali, sem o cuidado certo, pode fazer o osso crescer torto ou mais curto.
Inchou, dói ao apertar ou a criança evita usar? Leve para avaliar.
Marque um pai ou uma mãe."""

# Blocos da legenda (palavra-chave entre *asteriscos* fica em argila).
# O primeiro e o último não aparecem como legenda: a frase já está grande na tela.
LEGENDAS = [
    "Marque um pai ou uma mãe.",
    "Caiu do *pula-pula*,", "*chorou* e voltou a *brincar*.", "Então *não quebrou*, né?",
    "O osso da criança é *mais flexível*:", "ele *dobra* e *trinca* de um lado só,", "igual *galho verde*.",
    "E tem a *placa de crescimento*,", "de onde o osso *cresce*.", "É a parte *mais frágil*.",
    "*Fratura* ali, sem o cuidado certo,", "pode fazer o osso crescer *torto*", "ou *mais curto*.",
    "*Inchou*, *dói ao apertar*", "ou a criança *evita usar*?", "*Leve para avaliar*.",
    "Marque um pai ou uma mãe.",
]

# Respiro extra (segundos) depois de cada palavra, além da pausa que a voz já fez.
# Índice da palavra no texto (0 = "Marque"). Soma ~4,4 s para fechar abaixo de 30 s.
RESPIRO = {
    5: 1.00,   # "mãe."      gancho: deixa a frase assentar antes da história
    8: 0.15,   # "pula-pula,"
    13: 0.30,  # "brincar."
    16: 0.08,  # "quebrou,"
    17: 0.55,  # "né?"       a dúvida fica no ar antes da explicação
    24: 0.22,  # "flexível:"
    32: 0.08,  # "só,"
    35: 0.35,  # "verde."
    41: 0.10,  # "crescimento,"
    46: 0.25,  # "cresce."
    51: 0.20,  # "frágil."
    53: 0.05,  # "ali,"
    57: 0.05,  # "certo,"
    66: 0.40,  # "curto."
    67: 0.08,  # "Inchou,"
    75: 0.18,  # "usar?"
    78: 0.40,  # "avaliar."
}

def norm(p):
    p = unicodedata.normalize("NFD", p.lower())
    p = "".join(c for c in p if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]", "", p)

PALAVRAS = TEXTO.split()
assert [norm(w) for w in " ".join(LEGENDAS).replace("*", "").split()] == [norm(w) for w in PALAVRAS]

def ff(*args):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args], check=True)

def ler(caminho):
    tmp = os.path.join(AUDIO, "_tmp.wav")
    ff("-i", caminho, "-ac", "1", "-ar", str(SR), tmp)
    sr, d = wavfile.read(tmp); os.remove(tmp)
    return d.astype(np.float32) / 32768.0

def gravar_mp3(sinal, caminho):
    tmp = os.path.join(AUDIO, "_tmp.wav")
    wavfile.write(tmp, SR, (np.clip(sinal, -1, 1) * 32767).astype(np.int16))
    ff("-i", tmp, "-codec:a", "libmp3lame", "-b:a", "192k", caminho); os.remove(tmp)

def espacar(voz, palavras):
    """Abre os respiros da tabela RESPIRO na gravação e corrige o tempo das palavras."""
    pedacos, novas, inicio, desloc = [], [], 0, 0.0
    fade = int(0.008 * SR)
    voz = voz.copy()
    for i, (w, s, e) in enumerate(palavras):
        novas.append((w, s + desloc, e + desloc))
        extra = RESPIRO.get(i, 0)
        if i == len(palavras) - 1 or extra <= 0:
            continue
        gap = palavras[i + 1][1] - e
        corte = int((e + min(gap / 2, 0.06)) * SR)
        trecho = voz[inicio:corte].copy(); trecho[-fade:] *= np.linspace(1, 0, fade)
        pedacos += [trecho, np.zeros(int(extra * SR), np.float32)]
        inicio = corte; desloc += extra
        voz[corte:corte + fade] *= np.linspace(0, 1, fade)
    pedacos.append(voz[inicio:])
    return np.concatenate(pedacos), novas

def trilha(dur):
    """Piano leve em tom maior (Dó, Sol, Lá menor, Fá), feito aqui, sem direitos."""
    n = int(dur * SR); out = np.zeros(n, np.float32); x = np.arange(int(3.5 * SR)) / SR
    def nota(f, amp):
        s = sum(np.sin(2 * np.pi * f * h * x) * (0.55 ** (h - 1)) / h for h in range(1, 5))
        return (s * np.exp(-x * 1.5) * (1 - np.exp(-x * 320)) * amp).astype(np.float32)
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)
    acordes = [[48, 60, 64, 67], [43, 59, 62, 67], [45, 57, 64, 69], [41, 57, 60, 65]]
    padrao = [1, 2, 3, 2]                      # arpejo simples, uma nota por tempo
    batida, t, i = 60 / 76, 0.0, 0
    while t < dur:
        ac = acordes[(i // 4) % 4]
        notas = [(ac[0], 0.5), (ac[1], 0.26)] if i % 4 == 0 else [(ac[padrao[i % 4]] + (12 if i % 8 == 6 else 0), 0.24)]
        for j, (m, a) in enumerate(notas):
            k = int((t + j * 0.015) * SR); s = nota(hz(m), a)
            out[k:k + len(s)] += s[: max(0, min(len(s), n - k))]
        t += batida; i += 1
    out = sosfilt(butter(2, 3000, "lowpass", fs=SR, output="sos"), out)
    fade = np.ones(n); f = int(1.6 * SR)
    fade[:int(0.6 * SR)] = np.linspace(0, 1, int(0.6 * SR)); fade[-f:] = np.linspace(1, 0, f)
    return (out * fade).astype(np.float32)

def rms(s):
    s = s[np.abs(s) > 0.02]; return float(np.sqrt(np.mean(s ** 2))) if len(s) else 1e-6

def main():
    ws = [w for w in json.load(open(os.path.join(AUDIO, "palavras-elevenlabs.json")))["words"] if w.get("type", "word") == "word"]
    palavras = [(w["text"], w["start"], w["end"]) for w in ws]
    assert [norm(p[0]) for p in palavras] == [norm(w) for w in PALAVRAS], "tempo das palavras não bate com o texto"

    voz, palavras = espacar(ler(os.path.join(AUDIO, "locucao-davi-andrei-original.mp3")), palavras)
    gravar_mp3(voz, os.path.join(ENTREGA, "locucao-davi-andrei.mp3"))
    palavras = [(w, s + INICIO_VOZ, e + INICIO_VOZ) for w, s, e in palavras]

    blocos, i = [], 0
    for leg in LEGENDAS:
        n = len(leg.split()); seg = palavras[i:i + n]
        blocos.append({"texto": leg, "ini": round(seg[0][1], 3), "fim": round(seg[-1][2], 3), "i0": i, "n": n}); i += n
    dur = palavras[-1][2] + CAUDA
    P = lambda k: palavras[k][1]
    # troca de imagem: palavra que abre cada cena
    abre = [6, 10, 14, 18, 36, 52, 67, 76, 79]
    cenas = [0.0] + [round(P(k) - 0.12, 3) for k in abre]
    tl = {"duracao": round(dur, 3), "blocos": blocos, "cenas": cenas,
          "palavras": [{"p": w, "i": round(s, 3), "f": round(e, 3)} for w, s, e in palavras]}
    json.dump(tl, open(os.path.join(AQUI, "timeline.json"), "w"), ensure_ascii=False, indent=1)

    # ---------------------------------------------------------------- mixagem
    n = int(dur * SR) + SR // 2; mix = np.zeros(n, np.float32)
    db = lambda x: 10 ** (x / 20)
    def por(sinal, t, ganho):
        k = max(0, int(t * SR)); m = min(len(sinal), n - k)
        if m > 0: mix[k:k + m] += sinal[:m] * ganho
    def pico1(s):
        return s / max(1e-6, np.max(np.abs(s)))

    voz = voz / max(1e-6, rms(voz)) * 0.12
    por(voz, INICIO_VOZ, 1.0)

    pula = pico1(ler(os.path.join(AUDIO, "sfx-pula-pula.mp3")))
    por(pula, 0.0, 0.34 * db(-3))                       # pulo logo no primeiro quadro
    seg = pula[: int(1.0 * SR)].copy(); seg[-int(0.25 * SR):] *= np.linspace(1, 0, int(0.25 * SR))
    por(seg, P(5) + 0.3, 0.34 * db(-1))                  # outro pulo no respiro do gancho

    galho = pico1(ler(os.path.join(AUDIO, "sfx-galho-verde.mp3")))
    k_pico = int(np.argmax(np.abs(galho)))               # o estalo cai junto com "trinca"
    por(galho, P(28) + 0.06 - k_pico / SR, 0.42)

    who = pico1(ler(os.path.join(AUDIO, "sfx-transicao-suave.mp3")))
    k = int(np.argmax(np.abs(who) > 0.08)); who = who[max(0, k - int(0.005 * SR)):]
    for j, tc in enumerate(cenas[1:]):
        final = j == len(cenas) - 2
        por(who, tc - 0.18, 0.30 * db(-6 if final else -14))

    m = trilha(n / SR); m = m / rms(m) * 0.12 * db(-21)
    mix += m
    mix = mix / max(1.0, np.max(np.abs(mix)) / 0.95)
    wavfile.write(os.path.join(AUDIO, "mix.wav"), SR, (mix * 32767).astype(np.int16))
    shutil.copy(os.path.join(AUDIO, "sfx-pula-pula.mp3"), os.path.join(ENTREGA, "sfx-pula-pula.mp3"))
    shutil.copy(os.path.join(AUDIO, "sfx-galho-verde.mp3"), os.path.join(ENTREGA, "sfx-galho-verde.mp3"))
    print(f"ok · voz {len(voz)/SR:.2f}s · vídeo {dur:.2f}s · cenas {cenas}")

if __name__ == "__main__":
    main()
