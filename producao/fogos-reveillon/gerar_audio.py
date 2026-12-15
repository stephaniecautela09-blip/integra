"""Monta o áudio do Reels "fogos no réveillon" e a linha do tempo (timeline.json).

Usa os arquivos já gerados no ElevenLabs (pasta audio/):
- locucao-davi-andrei-original.mp3 (voz "Davi Andrei", multilíngue v2)
- palavras-elevenlabs.json (tempo de cada palavra, veio junto com a locução)
- sfx-estouro-rojao.mp3, sfx-pavio-aceso.mp3, sfx-festa-da-virada.mp3
  (cada efeito no seu próprio fluxo)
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
ENTREGA = os.path.abspath(os.path.join(AQUI, "..", "..", "integra-fogos-reveillon-29-12"))
os.makedirs(ENTREGA, exist_ok=True)
SR = 44100
INICIO_VOZ = 0.30   # o estouro abre o vídeo; a voz entra logo depois
CAUDA = 1.70        # tela final depois da última palavra (total fica abaixo de 30 s)

TEXTO = """Compartilhe antes da virada.
Meia-noite. Copo numa mão, rojão na outra. E a frase de sempre: relaxa, todo ano eu solto.
A Sociedade Brasileira de Cirurgia da Mão alerta: fogos podem causar fraturas e até amputações.
A explosão e o calor atingem os dedos, a mão e o punho.
E o que não acendeu pode explodir depois. Não chegue perto.
Nunca segure na mão. Criança, sempre longe.
Comece o ano novo com as duas mãos. Compartilhe antes da virada."""

# Blocos da legenda (palavra-chave entre *asteriscos* fica em argila).
# O primeiro e o último não aparecem como legenda: a frase já está grande na tela.
LEGENDAS = [
    "Compartilhe antes da virada.",
    "*Meia-noite*.",
    "*Copo* numa mão,", "*rojão* na outra.",
    "E a frase de sempre:", "*relaxa*, todo ano eu solto.",
    "A Sociedade Brasileira", "de Cirurgia da Mão alerta:",
    "fogos podem causar", "*fraturas* e até *amputações*.",
    "A *explosão* e o *calor*", "atingem os *dedos*,", "a *mão* e o *punho*.",
    "E o que *não acendeu*", "pode *explodir depois*.", "*Não chegue perto*.",
    "*Nunca* segure na *mão*.", "*Criança*, sempre *longe*.",
    "Comece o ano novo", "com as *duas mãos*.",
    "Compartilhe antes da virada.",
]

# Respiro extra (segundos) depois de cada palavra, além da pausa que a voz já fez.
# Índice da palavra no texto (0 = "Compartilhe"). Soma ~4,1 s para fechar abaixo de 30 s.
RESPIRO = {
    3: 0.60,   # "virada."      gancho: a frase assenta antes da cena
    4: 0.25,   # "Meia-noite."
    10: 0.25,  # "outra."
    15: 0.10,  # "sempre:"
    20: 0.45,  # "solto."       a frase fica no ar antes do alerta
    28: 0.15,  # "alerta:"
    35: 0.45,  # "amputações."
    48: 0.35,  # "punho."
    56: 0.30,  # "depois."      espaço para o estouro antes de "Não chegue perto"
    59: 0.35,  # "perto."
    63: 0.12,  # "mão."
    66: 0.35,  # "longe."
    74: 0.40,  # "mãos."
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
    """Piano leve e sóbrio (Lá menor, Fá, Dó, Sol), feito aqui, sem direitos."""
    n = int(dur * SR); out = np.zeros(n, np.float32); x = np.arange(int(3.5 * SR)) / SR
    def nota(f, amp):
        s = sum(np.sin(2 * np.pi * f * h * x) * (0.55 ** (h - 1)) / h for h in range(1, 5))
        return (s * np.exp(-x * 1.5) * (1 - np.exp(-x * 320)) * amp).astype(np.float32)
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)
    acordes = [[45, 57, 60, 64], [41, 57, 60, 65], [48, 55, 60, 64], [43, 55, 59, 62]]
    padrao = [1, 2, 3, 2]                      # arpejo simples, uma nota por tempo
    batida, t, i = 60 / 80, 0.0, 0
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

def rms_total(s):
    return float(np.sqrt(np.mean(s ** 2))) or 1e-6

def envelope(n, pontos):
    """Ganho ao longo do sinal: lista de (segundo, ganho), ligados em linha reta."""
    t = np.arange(n) / SR
    return np.interp(t, [p[0] for p in pontos], [p[1] for p in pontos]).astype(np.float32)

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
    F = lambda k: palavras[k][2]
    # troca de imagem: palavra que abre cada cena
    abre = [4, 5, 11, 21, 29, 36, 49, 60, 67, 75]
    cenas = [0.0] + [round(P(k) - 0.12, 3) for k in abre]
    estouro2 = F(56) + 0.03                     # estouro no respiro depois de "depois."
    tl = {"duracao": round(dur, 3), "blocos": blocos, "cenas": cenas, "estouro2": round(estouro2, 3),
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
    REF = 0.12                                  # nível (RMS) da voz

    voz = voz / max(1e-6, rms(voz)) * REF
    por(voz, INICIO_VOZ, 1.0)

    # gancho: estouro no primeiro quadro, que baixa quando a voz entra
    est = pico1(ler(os.path.join(AUDIO, "sfx-estouro-rojao.mp3")))
    por(est * envelope(len(est), [(0, 1), (0.28, 1), (0.6, db(-9)), (2.1, db(-9))]), 0.0, 0.62)
    # pavio chiando por baixo da primeira cena
    pav = ler(os.path.join(AUDIO, "sfx-pavio-aceso.mp3"))
    pav = pav / rms_total(pav) * REF * db(-17)
    por(pav * envelope(len(pav), [(0, 0), (0.15, 1), (1.9, 1), (2.5, 0)]), 0.05, 1.0)
    # festa da virada por baixo da cena 2 (sai antes do alerta)
    fes = ler(os.path.join(AUDIO, "sfx-festa-da-virada.mp3"))
    fes = fes / rms_total(fes) * REF * db(-17)
    t_fes = cenas[1] - 0.15; fim_fes = min(cenas[4] + 0.1 - t_fes, len(fes) / SR)
    por(fes * envelope(len(fes), [(0, 0), (0.35, 1), (fim_fes - 0.7, 1), (fim_fes, 0), (fim_fes + 1, 0)]), t_fes, 1.0)
    # segundo estouro: "o que não acendeu pode explodir depois"
    k_pico = int(np.argmax(np.abs(est)))
    por(est * envelope(len(est), [(0, 1), (0.25, 1), (0.55, db(-12)), (2.1, db(-14))]), estouro2 - k_pico / SR, 0.58)

    who = pico1(ler(os.path.join(AUDIO, "sfx-transicao-suave.mp3")))
    k = int(np.argmax(np.abs(who) > 0.08)); who = who[max(0, k - int(0.005 * SR)):]
    for j, tc in enumerate(cenas[1:]):
        final = j == len(cenas) - 2
        if j + 1 == 5: continue                  # 4 → 5 é o mesmo cartão do alerta: sem efeito
        por(who, tc - 0.18, 0.30 * db(-6 if final else -14))

    m = trilha(n / SR); m = m / rms(m) * REF * db(-22)
    m *= envelope(len(m), [(0, 0), (cenas[1] - 0.3, 0), (cenas[1] + 0.4, 1), (60, 1)])   # piano entra depois do gancho
    mix += m
    mix = mix / max(1.0, np.max(np.abs(mix)) / 0.95)
    wavfile.write(os.path.join(AUDIO, "mix.wav"), SR, (mix * 32767).astype(np.int16))
    for f in ["sfx-estouro-rojao.mp3", "sfx-pavio-aceso.mp3", "sfx-festa-da-virada.mp3"]:
        shutil.copy(os.path.join(AUDIO, f), os.path.join(ENTREGA, f))
    print(f"ok · voz {len(voz)/SR:.2f}s · vídeo {dur:.2f}s · cenas {cenas} · estouro2 {estouro2:.2f}")

if __name__ == "__main__":
    main()
