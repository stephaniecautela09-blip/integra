"""Gera locução, efeitos, trilha, mixagem e a linha do tempo (timeline.json).

1) Tenta o ElevenLabs (voz "Davi Andrei", com marcação de tempo por letra).
2) Se não conseguir, gera uma voz PROVISÓRIA (espeak/mbrola) e efeitos sintetizados,
   com nomes terminados em "-provisorio", para trocar depois.

Uso: python3 gerar_audio.py [--provisorio]
"""
import json, os, re, subprocess, sys, base64, unicodedata, urllib.request, urllib.error
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

AQUI = os.path.dirname(os.path.abspath(__file__))
AUDIO = os.path.join(AQUI, "audio")
ENTREGA = os.path.abspath(os.path.join(AQUI, "..", "..", "integra-fratura-por-estresse-26-11"))
os.makedirs(AUDIO, exist_ok=True); os.makedirs(ENTREGA, exist_ok=True)
SR = 44100
INICIO_VOZ = 0.25   # segundos de respiro antes da primeira palavra
CAUDA = 3.2         # tempo da tela final depois da última palavra

TEXTO = """Não foi queda. Não foi pancada. E o osso trincou mesmo assim.
Isso tem nome: fratura por estresse.
Ela não vem de um acidente. Vem da repetição. Impacto pequeno, todo dia: a corrida que aumentou de repente, o treino sem descanso, muitas horas em pé.
O osso se renova o tempo todo. Quando a carga chega mais rápido do que ele consegue se refazer, aparece uma trinca fina.
O sinal costuma ser assim: dor que aparece no esforço e melhora no repouso. Com o tempo, ela começa cada vez mais cedo.
E tem um detalhe: no começo, o raio-X pode vir normal. Por isso, dor que volta sempre no mesmo ponto merece avaliação.
Dor no osso que não passa não é para aguentar calado.
Quanto antes, mais caminho."""

# Blocos de legenda (palavra-chave entre *asteriscos* fica em argila)
LEGENDAS = [
    "Não foi *queda*.", "Não foi *pancada*.", "E o osso *trincou* mesmo assim.",
    "Isso tem nome: *fratura por estresse*.", "Ela não vem de um *acidente*.", "Vem da *repetição*.",
    "Impacto *pequeno*, todo dia:", "a *corrida* que aumentou de repente,", "o *treino* sem descanso,",
    "muitas *horas em pé*.", "O osso se *renova* o tempo todo.", "Quando a *carga* chega mais rápido",
    "do que ele consegue se *refazer*,", "aparece uma *trinca fina*.", "O *sinal* costuma ser assim:",
    "dor que aparece no *esforço*", "e melhora no *repouso*.", "Com o tempo, ela começa cada vez *mais cedo*.",
    "E tem um *detalhe*:", "no começo, o *raio-X* pode vir normal.", "Por isso, dor que *volta sempre*",
    "no mesmo ponto merece *avaliação*.", "Dor no osso que não passa", "não é para *aguentar calado*.",
    "Quanto antes, *mais caminho*.",
]

def norm(p):
    p = unicodedata.normalize("NFD", p.lower())
    p = "".join(c for c in p if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]", "", p)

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

# ---------------------------------------------------------------- ElevenLabs
API = "https://api.elevenlabs.io"
def el(metodo, rota, corpo=None):
    req = urllib.request.Request(API + rota, method=metodo,
                                 data=json.dumps(corpo).encode() if corpo else None,
                                 headers={"Content-Type": "application/json"})
    chave = os.environ.get("ELEVENLABS_API_KEY")
    if chave and chave != "proxy-injected":
        req.add_header("xi-api-key", chave)
    with urllib.request.urlopen(req, timeout=180) as r:
        return r.read()

def elevenlabs():
    vozes = json.loads(el("GET", "/v2/voices?page_size=100&search=Davi"))["voices"]
    voz = next((v for v in vozes if "davi" in v["name"].lower() and "andrei" in v["name"].lower()), None)
    if not voz:
        raise RuntimeError("voz 'Davi Andrei' não encontrada na conta: " + ", ".join(v["name"] for v in vozes))
    print("voz:", voz["name"], voz["voice_id"])
    r = json.loads(el("POST", f"/v1/text-to-speech/{voz['voice_id']}/with-timestamps", {
        "text": TEXTO, "model_id": "eleven_multilingual_v2", "language_code": "pt",
        "voice_settings": {"stability": 0.55, "similarity_boost": 0.8, "style": 0.1, "use_speaker_boost": True, "speed": 1.0},
    }))
    mp3 = os.path.join(ENTREGA, "locucao-davi-andrei.mp3")
    open(mp3, "wb").write(base64.b64decode(r["audio_base64"]))
    al = r["alignment"]
    # letras -> palavras
    palavras, atual, ini, fim = [], "", None, None
    for ch, s, e in zip(al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]):
        if ch.isspace():
            if atual: palavras.append((atual, ini, fim)); atual = ""
            continue
        if not atual: ini = s
        atual += ch; fim = e
    if atual: palavras.append((atual, ini, fim))
    assert len(palavras) == len(PALAVRAS), (len(palavras), len(PALAVRAS))
    sfx = {
        "sfx-trinca-osso": ("Single dry subtle crack of a bone or thin dry branch snapping, short, close, no reverb", 1.0),
        "sfx-passos-corrida": ("Rhythmic running footsteps on asphalt, steady jogging pace, soft sneakers, no ambience", 3.0),
        "sfx-transicao-suave": ("Soft short airy whoosh transition, gentle and elegant", 1.2),
    }
    arquivos = {}
    for nome, (prompt, dur) in sfx.items():
        dados = el("POST", "/v1/sound-generation", {"text": prompt, "duration_seconds": dur, "prompt_influence": 0.6})
        caminho = os.path.join(ENTREGA, nome + ".mp3"); open(caminho, "wb").write(dados)
        arquivos[nome] = caminho
    return mp3, palavras, arquivos, False

# ---------------------------------------------------------------- Provisório
def provisorio():
    print("usando voz PROVISÓRIA (espeak/mbrola)")
    pedacos, palavras, t = [], [], 0.0
    for leg in LEGENDAS:
        txt = leg.replace("*", "")
        w = os.path.join(AUDIO, "_tmp.wav")
        subprocess.run(["espeak-ng", "-v", "mb-br3", "-s", "158", "-w", w, txt], check=True)
        d = ler(w); os.remove(w)
        nz = np.where(np.abs(d) > 0.01)[0]; d = d[nz[0]:nz[-1] + 1]
        dur = len(d) / SR
        ws = txt.split(); pesos = np.array([len(x) + 1.5 for x in ws]); pesos = pesos / pesos.sum()
        acc = t
        for x, p in zip(ws, pesos):
            palavras.append((x, acc, acc + p * dur)); acc += p * dur
        pausa = 0.42 if txt[-1] in ".:" else (0.16 if txt[-1] == "," else 0.06)
        pedacos += [d, np.zeros(int(pausa * SR), np.float32)]
        t += dur + pausa
    voz = np.concatenate(pedacos); voz = voz / np.max(np.abs(voz)) * 0.9
    mp3 = os.path.join(ENTREGA, "locucao-provisoria.mp3"); gravar_mp3(voz, mp3)
    rng = np.random.default_rng(7)
    def env(n, a, d):
        x = np.arange(n) / SR; return (1 - np.exp(-x / a)) * np.exp(-x / d)
    # trinca: estalo seco curto (ruído filtrado + clique)
    n = int(0.35 * SR); ruido = rng.standard_normal(n).astype(np.float32)
    trinca = sosfilt(butter(4, [1800, 7000], "bandpass", fs=SR, output="sos"), ruido) * env(n, 0.0005, 0.018)
    trinca += sosfilt(butter(2, 900, "lowpass", fs=SR, output="sos"), ruido) * env(n, 0.0008, 0.03) * 0.6
    # passos: batidas graves ritmadas (~170 passos/min), 3 s
    n = int(3.0 * SR); passos = np.zeros(n, np.float32); m = int(0.12 * SR)
    for i, tt in enumerate(np.arange(0.05, 2.8, 0.355)):
        k = int(tt * SR); r = rng.standard_normal(m).astype(np.float32)
        b = sosfilt(butter(2, [120, 2500], "bandpass", fs=SR, output="sos"), r) * env(m, 0.002, 0.03)
        passos[k:k + m] += b * (0.8 + 0.2 * (i % 2))
    # whoosh: ruído com filtro que sobe e desce
    n = int(1.2 * SR); r = rng.standard_normal(n).astype(np.float32); out = np.zeros(n, np.float32)
    for j in range(12):
        a, b = j * n // 12, (j + 1) * n // 12; fc = 300 + 2600 * np.sin(np.pi * (j + .5) / 12)
        out[a:b] = sosfilt(butter(2, [fc * 0.6, fc * 1.4], "bandpass", fs=SR, output="sos"), r[a:b])
    whoosh = out * np.sin(np.pi * np.arange(n) / n) ** 2
    arquivos = {}
    for nome, s in {"sfx-trinca-osso": trinca, "sfx-passos-corrida": passos, "sfx-transicao-suave": whoosh}.items():
        caminho = os.path.join(ENTREGA, nome + "-provisorio.mp3"); gravar_mp3(s / np.max(np.abs(s)) * 0.9, caminho)
        arquivos[nome] = caminho
    return mp3, palavras, arquivos, True

# ---------------------------------------------------------------- Trilha própria (piano calmo, sintetizada aqui, sem direitos)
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
    fade = np.ones(n); f = int(2.5 * SR); fade[:int(1.0 * SR)] = np.linspace(0, 1, int(1.0 * SR)); fade[-f:] = np.linspace(1, 0, f)
    return (out * fade).astype(np.float32)

def rms(s):
    s = s[np.abs(s) > 0.02]; return float(np.sqrt(np.mean(s ** 2))) if len(s) else 1e-6

# ---------------------------------------------------------------- Pausas naturais
# Respiro total entre palavras (segundos), conforme a pontuação. Fim de linha do texto = troca de assunto.
PAUSA = {".": 0.52, ":": 0.42, ",": 0.26}
PAUSA_FIM_DE_LINHA = 0.78

def espacar(mp3_entrega, palavras):
    """Abre pausas na gravação original nos pontos, vírgulas e dois-pontos, e ajusta o tempo das palavras."""
    original = os.path.join(AUDIO, "locucao-davi-andrei-original.mp3")
    if not os.path.exists(original):
        import shutil; shutil.copy(mp3_entrega, original)
    voz = ler(original)
    fins_de_linha, k = set(), -1
    for linha in TEXTO.split("\n"):
        k += len(linha.split()); fins_de_linha.add(k)
    pedacos, novas, inicio, desloc = [], [], 0, 0.0
    fade = int(0.008 * SR)
    for i, (w, s, e) in enumerate(palavras):
        novas.append((w, s + desloc, e + desloc))
        if i == len(palavras) - 1: break
        alvo = PAUSA_FIM_DE_LINHA if i in fins_de_linha else PAUSA.get(w[-1], 0)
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
    forcar = "--provisorio" in sys.argv
    # Arquivos já gerados pelo plugin do ElevenLabs (voz + efeitos + tempo de cada palavra)
    mp3_plugin = os.path.join(ENTREGA, "locucao-davi-andrei.mp3")
    pal_plugin = os.path.join(AUDIO, "palavras-elevenlabs.json")
    try:
        if forcar: raise RuntimeError("provisório pedido")
        if os.path.exists(mp3_plugin) and os.path.exists(pal_plugin):
            ws = [w for w in json.load(open(pal_plugin))["words"] if w.get("type", "word") == "word"]
            palavras = [(w["text"], w["start"], w["end"]) for w in ws]
            assert [norm(p[0]) for p in palavras] == [norm(w) for w in PALAVRAS], "transcrição não bate com o texto"
            sfx = {k: os.path.join(ENTREGA, k + ".mp3") for k in ("sfx-trinca-osso", "sfx-passos-corrida", "sfx-transicao-suave")}
            mp3, palavras = espacar(mp3_plugin, palavras)
            prov = False
            print("usando arquivos do plugin ElevenLabs")
        else:
            mp3, palavras, sfx, prov = elevenlabs()
    except (urllib.error.HTTPError, urllib.error.URLError, RuntimeError, KeyError) as e:
        msg = e.read().decode()[:300] if isinstance(e, urllib.error.HTTPError) else str(e)
        print("ElevenLabs indisponível:", msg)
        mp3, palavras, sfx, prov = provisorio()

    palavras = [(w, s + INICIO_VOZ, e + INICIO_VOZ) for w, s, e in palavras]
    # blocos de legenda com tempo
    blocos, i = [], 0
    for leg in LEGENDAS:
        n = len(leg.split()); ws = palavras[i:i + n]
        blocos.append({"texto": leg, "ini": ws[0][1], "fim": ws[-1][2], "i0": i, "n": n}); i += n
    def tempo_palavra(alvo, depois=0):
        for k, (w, s, e) in enumerate(palavras):
            if k >= depois and norm(w) == alvo: return s, k
        raise KeyError(alvo)
    t_trincou, _ = tempo_palavra("trincou")
    t_trinca, _ = tempo_palavra("trinca")
    t_corrida, _ = tempo_palavra("corrida")
    dur = palavras[-1][2] + CAUDA
    cenas = [0, 1, 3, 4, 6, 10, 14, 18, 22, 24]  # bloco que abre cada cena
    tl = {"duracao": round(dur, 3), "provisorio": prov, "blocos": blocos,
          "cenas": [0.0] + [round(blocos[c]["ini"] - 0.12, 3) for c in cenas[1:]],
          "eventos": {"trincou": t_trincou, "trinca": t_trinca, "corrida": t_corrida},
          "palavras": [{"p": w, "i": round(s, 3), "f": round(e, 3)} for w, s, e in palavras]}
    t_whoosh = tl["cenas"][-1] - 0.25
    json.dump(tl, open(os.path.join(AQUI, "timeline.json"), "w"), ensure_ascii=False, indent=1)

    # mixagem
    n = int(dur * SR) + SR; mix = np.zeros(n, np.float32)
    voz = ler(mp3); voz = voz / max(1e-6, rms(voz)) * 0.12   # nível de referência da voz
    def por(sinal, t, ganho):
        k = int(t * SR); m = min(len(sinal), n - k); mix[k:k + m] += sinal[:m] * ganho
    por(voz, INICIO_VOZ, 1.0)
    db = lambda x: 10 ** (x / 20)
    tri, pas, who = (ler(sfx[k]) for k in ("sfx-trinca-osso", "sfx-passos-corrida", "sfx-transicao-suave"))
    def norm_pk(s):  # normaliza o pico e corta o silêncio do começo do efeito
        s = s / max(1e-6, np.max(np.abs(s)))
        k = int(np.argmax(np.abs(s) > 0.08)); return s[max(0, k - int(0.005 * SR)):]
    por(norm_pk(tri), t_trincou + 0.05, 0.42 * db(0))
    por(norm_pk(tri), t_trinca + 0.05, 0.42 * db(-8))
    por(norm_pk(pas), t_corrida - 0.1, 0.30 * db(-6))
    por(norm_pk(who), t_whoosh, 0.30)
    for tc in tl["cenas"][1:-1]:               # transição leve em cada troca de cena
        por(norm_pk(who), tc - 0.18, 0.30 * db(-13))
    m = trilha(n / SR); m = m / rms(m) * 0.12 * db(-22)
    mix += m
    mix = mix / max(1.0, np.max(np.abs(mix)) / 0.95)
    wavfile.write(os.path.join(AUDIO, "mix.wav"), SR, (mix * 32767).astype(np.int16))
    print(f"ok · duração {dur:.1f}s · provisório={prov}")

if __name__ == "__main__":
    main()
