"""Mixagem e linha do tempo (timeline.json) do Reels "Pé de Charcot" (Íntegra · 20/12).

Usa os arquivos gerados no ElevenLabs (fluxo "Íntegra · Reels 20/12 · Pé de Charcot"):
- locução: voz "Davi Andrei", modelo multilíngue v2, gravação 2
- tempo de cada palavra: audio/palavras-elevenlabs.json
- efeitos: sfx-impacto-grave (novo), sfx-trinca-osso e sfx-transicao-suave (do Reels de 26/11)

Uso: python3 gerar_audio.py
"""
import json, os, re, shutil, subprocess, unicodedata
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

AQUI = os.path.dirname(os.path.abspath(__file__))
AUDIO = os.path.join(AQUI, "audio")
ENTREGA = os.path.abspath(os.path.join(AQUI, "..", "..", "integra-pe-de-charcot-20-12"))
os.makedirs(AUDIO, exist_ok=True)
SR = 44100
INICIO_VOZ = 0.30   # respiro antes da primeira palavra (o impacto entra antes)
CAUDA = 2.6         # tela final depois da última palavra

# Texto falado (uma linha por cena). "Charcô" é só a grafia para a voz pronunciar certo.
TEXTO = """Marque alguém que cuida de um diabético.
O pé inchou, ficou quente e vermelho. Mas não dói.
Aí a família pensa: deve ser só uma torção. É o pé de Charcô.
A diabetes pode desligar o alarme da dor. Os ossos do pé trincam e saem do lugar.
Como quase não dói, a pessoa continua pisando.
Até o pé perder a forma.
Pé quente e inchado, sem machucado, merece avaliação logo.
Marque alguém que cuida de um diabético."""

# Blocos de legenda (palavra-chave entre *asteriscos* fica em argila). Na legenda vai "Charcot".
LEGENDAS = [
    "Marque alguém que cuida de um *diabético*.",                       # 0  cena 0 (texto grande)
    "O pé *inchou*,", "ficou *quente* e *vermelho*.", "Mas *não dói*.",  # 1-3 cena 1
    "Aí a família pensa:", "deve ser só uma *torção*.", "É o *pé de Charcot*.",  # 4-6 cena 2
    "A diabetes pode desligar", "o *alarme da dor*.",                   # 7-8 cena 3
    "Os ossos do pé *trincam*", "e *saem do lugar*.",                   # 9-10
    "Como quase *não dói*,", "a pessoa *continua pisando*.",            # 11-12 cena 4
    "Até o pé *perder a forma*.",                                       # 13 cena 5
    "Pé *quente* e *inchado*,", "*sem machucado*,", "merece *avaliação logo*.",  # 14-16 cena 6
    "Marque alguém que cuida de um *diabético*.",                       # 17 cena 7 (texto grande)
]
CENAS = [0, 1, 4, 7, 11, 13, 14, 17]  # bloco que abre cada cena

def norm(p):
    p = unicodedata.normalize("NFD", p.lower())
    p = "".join(c for c in p if unicodedata.category(c) != "Mn")
    p = re.sub(r"[^a-z0-9]", "", p)
    return "charcot" if p == "charco" else p

PALAVRAS = TEXTO.split()
assert [norm(w) for w in " ".join(LEGENDAS).replace("*", "").split()] == [norm(w) for w in PALAVRAS]

def ff(*args):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args], check=True)

def ler(caminho):
    tmp = caminho + ".tmp.wav"
    ff("-i", caminho, "-ac", "1", "-ar", str(SR), tmp)
    sr, d = wavfile.read(tmp); os.remove(tmp)
    return d.astype(np.float32) / 32768.0

def gravar_mp3(sinal, caminho):
    tmp = caminho + ".tmp.wav"
    wavfile.write(tmp, SR, (np.clip(sinal, -1, 1) * 32767).astype(np.int16))
    ff("-i", tmp, "-codec:a", "libmp3lame", "-b:a", "192k", caminho); os.remove(tmp)

# ---------------------------------------------------------------- Trilha própria (piano calmo, sintetizada aqui, sem direitos)
def trilha(dur):
    n = int(dur * SR); out = np.zeros(n, np.float32); x = np.arange(int(4.5 * SR)) / SR
    def nota(f, amp):
        s = sum(np.sin(2 * np.pi * f * h * x) * (0.6 ** (h - 1)) / h for h in range(1, 5))
        return (s * np.exp(-x * 1.1) * (1 - np.exp(-x * 300)) * amp).astype(np.float32)
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)
    acordes = [[50, 57, 62, 65], [46, 53, 58, 62], [48, 55, 60, 64], [45, 52, 57, 61]]  # Ré m, Si♭, Dó, Lá
    batida, t, i = 60 / 66, 0.0, 0
    while t < dur:
        ac = acordes[(i // 4) % 4]
        for j, m in enumerate([ac[0] - 12] + ac[1:] if i % 4 == 0 else [ac[(i % 4)]]):
            k = int((t + j * 0.02) * SR); s = nota(hz(m), 0.5 if j == 0 else 0.3)
            out[k:k + len(s)] += s[: max(0, min(len(s), n - k))]
        t += batida * 2; i += 1
    out = sosfilt(butter(2, 2500, "lowpass", fs=SR, output="sos"), out)
    fade = np.ones(n); f = int(2.2 * SR); fade[:int(0.8 * SR)] = np.linspace(0, 1, int(0.8 * SR)); fade[-f:] = np.linspace(1, 0, f)
    return (out * fade).astype(np.float32)

def rms(s):
    s = s[np.abs(s) > 0.02]; return float(np.sqrt(np.mean(s ** 2))) if len(s) else 1e-6

# ---------------------------------------------------------------- Pausas naturais
# Respiro total entre palavras (segundos), conforme a pontuação. Fim de linha = troca de cena.
PAUSA = {".": 0.40, ":": 0.32, ",": 0.18}
PAUSA_FIM_DE_LINHA = 0.55
PAUSA_ANTES_DO_FINAL = 0.70

def espacar(mp3_entrega, palavras):
    """Abre pausas na gravação original nos pontos, vírgulas e dois-pontos, e ajusta o tempo das palavras."""
    original = os.path.join(AUDIO, "locucao-davi-andrei-original.mp3")
    if not os.path.exists(original):
        shutil.copy(mp3_entrega, original)
    voz = ler(original)
    fins_de_linha, k = [], -1
    for linha in TEXTO.split("\n"):
        k += len(linha.split()); fins_de_linha.append(k)
    pedacos, novas, inicio, desloc = [], [], 0, 0.0
    fade = int(0.008 * SR)
    for i, (w, s, e) in enumerate(palavras):
        novas.append((w, s + desloc, e + desloc))
        if i == len(palavras) - 1: break
        if i == fins_de_linha[-2]: alvo = PAUSA_ANTES_DO_FINAL
        elif i in fins_de_linha: alvo = PAUSA_FIM_DE_LINHA
        else: alvo = PAUSA.get(w[-1], 0)
        prox = palavras[i + 1][1]; gap = prox - e
        extra = alvo - gap
        if extra <= 0.02: continue
        corte = int((e + min(gap / 2, 0.06)) * SR)
        trecho = voz[inicio:corte].copy(); trecho[-fade:] *= np.linspace(1, 0, fade)
        pedacos += [trecho, np.zeros(int(extra * SR), np.float32)]
        inicio = corte; desloc += extra
        voz[corte:corte + fade] *= np.linspace(0, 1, fade)
    pedacos.append(voz[inicio:])
    nova = np.concatenate(pedacos)
    gravar_mp3(nova, mp3_entrega)
    print(f"pausas: voz de {len(voz)/SR:.1f}s -> {len(nova)/SR:.1f}s")
    return mp3_entrega, novas

def main():
    mp3 = os.path.join(ENTREGA, "locucao-davi-andrei.mp3")
    ws = [w for w in json.load(open(os.path.join(AUDIO, "palavras-elevenlabs.json")))["words"] if w.get("type", "word") == "word"]
    palavras = [(w["text"], w["start"], w["end"]) for w in ws]
    assert [norm(p[0]) for p in palavras] == [norm(w) for w in PALAVRAS], "tempo das palavras não bate com o texto"
    mp3, palavras = espacar(mp3, palavras)
    palavras = [(w, s + INICIO_VOZ, e + INICIO_VOZ) for w, s, e in palavras]

    blocos, i = [], 0
    for leg in LEGENDAS:
        n = len(leg.split()); w = palavras[i:i + n]
        blocos.append({"texto": leg, "ini": w[0][1], "fim": w[-1][2], "i0": i, "n": n}); i += n
    def tempo_palavra(alvo, depois=0):
        for k, (w, s, e) in enumerate(palavras):
            if k >= depois and norm(w) == alvo: return s, k
        raise KeyError(alvo)
    t_trincam, _ = tempo_palavra("trincam")
    t_saem, _ = tempo_palavra("saem")
    t_charcot, _ = tempo_palavra("charcot")
    t_desligar, _ = tempo_palavra("desligar")
    dur = palavras[-1][2] + CAUDA
    tl = {"duracao": round(dur, 3), "blocos": blocos,
          "cenas": [0.0] + [round(blocos[c]["ini"] - 0.14, 3) for c in CENAS[1:]],
          "eventos": {"trincam": t_trincam, "saem": t_saem, "charcot": t_charcot, "desligar": t_desligar},
          "palavras": [{"p": "Charcot." if norm(w) == "charcot" else w, "i": round(s, 3), "f": round(e, 3)} for w, s, e in palavras]}
    json.dump(tl, open(os.path.join(AQUI, "timeline.json"), "w"), ensure_ascii=False, indent=1)

    # mixagem: cada efeito vem do seu próprio arquivo nomeado
    n = int(dur * SR) + SR; mix = np.zeros(n, np.float32)
    voz = ler(mp3); voz = voz / max(1e-6, rms(voz)) * 0.12   # nível de referência da voz
    def por(sinal, t, ganho):
        k = int(max(0, t) * SR); m = min(len(sinal), n - k); mix[k:k + m] += sinal[:m] * ganho
    por(voz, INICIO_VOZ, 1.0)
    db = lambda x: 10 ** (x / 20)
    def norm_pk(s):  # normaliza o pico e corta o silêncio do começo do efeito
        s = s / max(1e-6, np.max(np.abs(s)))
        k = int(np.argmax(np.abs(s) > 0.08)); return s[max(0, k - int(0.005 * SR)):]
    imp = norm_pk(ler(os.path.join(ENTREGA, "sfx-impacto-grave.mp3")))
    tri = norm_pk(ler(os.path.join(ENTREGA, "sfx-trinca-osso.mp3")))
    who = norm_pk(ler(os.path.join(ENTREGA, "sfx-transicao-suave.mp3")))
    por(imp, 0.02, 0.55)                          # gancho: o texto bate na tela
    por(imp, t_charcot - 0.04, 0.55 * db(-9))     # revelação do nome
    por(tri, t_trincam + 0.06, 0.42)              # ossos trincam
    por(tri, t_saem + 0.02, 0.42 * db(-9))        # saem do lugar
    for tc in tl["cenas"][1:-1]:                  # transição leve em cada troca de cena
        por(who, tc - 0.18, 0.30 * db(-13))
    por(who, tl["cenas"][-1] - 0.25, 0.30)        # entrada da tela final
    m = trilha(n / SR); m = m / rms(m) * 0.12 * db(-22)
    mix += m
    mix = mix / max(1.0, np.max(np.abs(mix)) / 0.95)
    wavfile.write(os.path.join(AUDIO, "mix.wav"), SR, (mix * 32767).astype(np.int16))
    print(f"ok · duração {dur:.1f}s · cenas", tl["cenas"])

if __name__ == "__main__":
    main()
