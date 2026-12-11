"""Linha do tempo (timeline.json) e mixagem (audio/mix.wav) do Reels "O que levar para a avaliação".

A voz é a do próprio Dr. Gustavo, tirada do vídeo que ele gravou (audio/fala-original.m4a).
O tempo de cada palavra veio da transcrição da fala (audio/palavras-transcricao.json).
Efeitos: ElevenLabs, um fluxo por efeito (pasta de entrega). Trilha: piano feito aqui, sem direitos.

Uso: python3 gerar_audio.py
"""
import json, os, re, subprocess, unicodedata
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

AQUI = os.path.dirname(os.path.abspath(__file__))
AUDIO = os.path.join(AQUI, "audio")
ENTREGA = os.path.abspath(os.path.join(AQUI, "..", "..", "integra-o-que-levar-avaliacao-reels"))
SR = 48000
CAUDA = 2.6  # tela final depois da última palavra

# Texto certo (com pontuação) da fala, na ordem. A transcrição dá o tempo; este texto dá a grafia.
TEXTO = ("Uma consulta mais organizada começa antes de entrar no consultório. "
         "Anote quando os sintomas começaram e o que mudou na sua rotina. "
         "Leve informações relevantes do seu histórico e uma lista de medicamentos, se for o caso. "
         "Não é necessário chegar com qualquer conclusão. "
         "Entre em contato com a Íntegra Centro-Oeste. "
         "Antes de desistir, avalie reconstruir.")

# Legenda do trecho animado (o trecho com o rosto já veio com legenda no vídeo gravado).
# Cada bloco = quantas palavras do TEXTO, a partir da palavra 10 ("Anote").
BLOCOS = [2, 3, 4, 3, 2, 4, 3, 2, 4, 3, 2, 2, 3, 4]
INICIO_LEGENDA = 10
INICIO_SLOGAN = 51  # "Antes de desistir, avalie reconstruir." aparece na tela final, palavra por palavra
# O começo do vídeo gravado já veio editado e fica como está: vai até o pico do clarão (quadro 128 a 30 fps).
QUADRO_FINAL_ORIGINAL = round(128 / 30, 4)


def norm(p):
    p = unicodedata.normalize("NFD", p.lower())
    p = "".join(c for c in p if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]", "", p)


def palavras_alinhadas():
    trans = json.load(open(os.path.join(AUDIO, "palavras-transcricao.json")))
    # junta pedaços que a transcrição separou ("Centro" + "-Oeste.", "avali" + "e")
    ws = []
    for w in trans:
        if ws and (w["p"].startswith("-") or (norm(ws[-1]["p"]) + norm(w["p"])) in ("centrooeste",)):
            ws[-1] = {"p": ws[-1]["p"] + w["p"], "i": ws[-1]["i"], "f": w["f"]}
        else:
            ws.append(dict(w))
    certos = TEXTO.split()
    saida, k = [], 0
    for c in certos:
        alvo = norm(c)
        # pula palavra que a transcrição ouviu a mais (ex.: o "e" em "avalie e reconstruir")
        while k < len(ws) and norm(ws[k]["p"]) != alvo:
            if saida and norm(ws[k]["p"]) == "e" and k + 1 < len(ws) and norm(ws[k + 1]["p"]) == alvo:
                saida[-1]["f"] = ws[k]["f"]; k += 1; continue
            raise SystemExit(f"transcrição não bate com o texto em '{c}' (veio '{ws[k]['p']}')")
        saida.append({"p": c, "i": round(ws[k]["i"], 3), "f": round(ws[k]["f"], 3)}); k += 1
    return saida


def ff(*args):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args], check=True)


def ler(caminho, canais=1):
    tmp = os.path.join(AUDIO, "_tmp.wav")
    ff("-i", caminho, "-ac", str(canais), "-ar", str(SR), tmp)
    _, d = wavfile.read(tmp); os.remove(tmp)
    return d.astype(np.float32) / 32768.0


def trilha(dur):
    """Piano calmo (Lá m, Fá, Dó, Sol), sintetizado aqui. Sem direitos autorais."""
    n = int(dur * SR); out = np.zeros(n, np.float32); x = np.arange(int(4.5 * SR)) / SR
    def nota(f, amp):
        s = sum(np.sin(2 * np.pi * f * h * x) * (0.6 ** (h - 1)) / h for h in range(1, 5))
        return (s * np.exp(-x * 1.1) * (1 - np.exp(-x * 300)) * amp).astype(np.float32)
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)
    acordes = [[57, 64, 69, 72], [53, 60, 65, 69], [48, 55, 64, 67], [55, 62, 67, 71]]
    batida, t, i = 60 / 72, 0.0, 0
    while t < dur:
        ac = acordes[(i // 4) % 4]
        for j, m in enumerate([ac[0] - 12] + ac[1:] if i % 4 == 0 else [ac[i % 4]]):
            k = int((t + j * 0.02) * SR); s = nota(hz(m), 0.5 if j == 0 else 0.3)
            out[k:k + len(s)] += s[: max(0, min(len(s), n - k))]
        t += batida * 2; i += 1
    out = sosfilt(butter(2, 2500, "lowpass", fs=SR, output="sos"), out)
    fade = np.ones(n); f = int(2.2 * SR); fade[:int(0.8 * SR)] = np.linspace(0, 1, int(0.8 * SR)); fade[-f:] = np.linspace(1, 0, f)
    return (out * fade).astype(np.float32)


def rms(s):
    s = s[np.abs(s) > 0.02]; return float(np.sqrt(np.mean(s ** 2))) if len(s) else 1e-6


def main():
    P = palavras_alinhadas()
    blocos, i = [], INICIO_LEGENDA
    for n in BLOCOS:
        ws = P[i:i + n]
        texto = " ".join(w["p"] for w in ws).upper()
        texto = re.sub(r"[.,:]", "", texto)
        blocos.append({"texto": texto, "ini": ws[0]["i"], "fim": ws[-1]["f"], "i0": i, "n": n}); i += n
    assert i == INICIO_SLOGAN, i
    W = lambda k: P[k]
    cenas = [0.0, QUADRO_FINAL_ORIGINAL, W(15)["i"] - 0.15, W(22)["i"] - 0.2, W(28)["i"] - 0.1, W(37)["i"] - 0.2, W(44)["i"] - 0.15, W(51)["i"] - 0.2]
    dur = round(W(55)["f"] + CAUDA, 2)
    tl = {"duracao": dur, "cenas": [round(c, 3) for c in cenas], "blocos": blocos, "palavras": P}
    json.dump(tl, open(os.path.join(AQUI, "timeline.json"), "w"), ensure_ascii=False, indent=1)

    # ---- mixagem
    n = int(dur * SR) + SR; mix = np.zeros((n, 2), np.float32)
    voz = ler(os.path.join(AUDIO, "fala-original.m4a"), 2)  # áudio do vídeo gravado, sem recompressão
    voz = voz / max(1e-6, rms(voz.mean(axis=1))) * 0.12  # só o volume muda: o som do começo fica igual
    mix[:len(voz)] += voz[:n]
    db = lambda x: 10 ** (x / 20)
    def efeito(nome):
        s = ler(os.path.join(ENTREGA, nome + ".mp3"))
        s = s / max(1e-6, np.max(np.abs(s)))
        k = int(np.argmax(np.abs(s) > 0.08)); return s[max(0, k - int(0.005 * SR)):]
    def por(sinal, t, ganho):
        k = int(t * SR); m = min(len(sinal), n - k)
        if m > 0: mix[k:k + m] += (sinal[:m] * ganho)[:, None]
    papel, caneta, check, risco = (efeito(x) for x in ("efeito-01-transicao-papel", "efeito-02-caneta-escrevendo", "efeito-03-check-suave", "efeito-04-risco-caneta"))
    por(papel, cenas[3] + 0.05, 0.22)                       # papéis entrando na pasta (histórico)
    por(caneta, W(10)["i"] + 0.05, 0.22)                    # "Anote"
    por(caneta, W(28)["i"] + 0.35, 0.16)                    # lista sendo escrita
    for j in range(4): por(check, W(37)["i"] + 0.08 + j * 0.25, 0.20 * db(-3))  # checklist
    por(risco, W(43)["i"] - 0.02, 0.26)                     # "conclusão" riscada
    # trilha só depois do começo original (que já veio editado), entrando devagar
    k0 = int(cenas[1] * SR); m = trilha(n / SR - cenas[1]); m = m / rms(m) * 0.12 * db(-24)
    mix[k0:k0 + len(m)] += m[: n - k0, None]
    mix = mix / max(1.0, np.max(np.abs(mix)) / 0.95)
    wavfile.write(os.path.join(AUDIO, "mix.wav"), SR, (mix * 32767).astype(np.int16))
    print(f"ok · duração {dur}s · cenas {tl['cenas']}")
    for b in blocos: print(f"  {b['ini']:6.2f}-{b['fim']:6.2f}  {b['texto']}")


if __name__ == "__main__":
    main()
