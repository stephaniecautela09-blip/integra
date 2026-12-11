// Troca o trecho do computador (com a foto de cirurgia na TV) por imagens reais, mantendo a edição e o áudio originais.
// Também põe a identificação do médico (nome, CRM e RQE) no fim, exigida pelo CFM.
// Uso: node montar.js VIDEO_ORIGINAL.mov [saida.mp4]
const { chromium } = require("playwright"); const { spawn, execFileSync } = require("child_process");
const fs = require("fs"), path = require("path");
const AQUI = __dirname, FPS = 30;
const CFG = JSON.parse(fs.readFileSync(path.join(AQUI, "imagens.json"), "utf8"));
const PAL = JSON.parse(fs.readFileSync(path.join(AQUI, "transcricao-whisper.json"), "utf8")).flatMap(s => s.palavras)
  .map(w => ({ p: w.p.trim().replace(/^exigem$/, "exige"), i: w.i, f: w.f })).filter(w => w.i >= CFG.inicio - 0.3 && w.i < CFG.fim);
const [video, saida = path.join(AQUI, "..", "..", "integra-osteointegracao-imagens-reais", "integra-osteointegracao-reels.mp4")] = process.argv.slice(2);
fs.mkdirSync(path.dirname(saida), { recursive: true });
async function abrir(b, modo) {
  const p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  await p.addInitScript(`window.CFG=${JSON.stringify(CFG)};window.PAL=${JSON.stringify(PAL)};window.MODO=${JSON.stringify(modo)};`);
  await p.goto("file://" + path.join(AQUI, "montagem.html"));
  await p.evaluate(() => Promise.all([document.fonts.ready, ...[...document.images].map(i => i.decode())]));
  await p.evaluate(() => ajustar()); await p.waitForTimeout(300); return p;
}
(async () => {
  const b = await chromium.launch();
  // 1) identificação do médico (PNG transparente)
  const ident = path.join(AQUI, "identificacao.png");
  const pi = await abrir(b, "ident"); await pi.screenshot({ path: ident, omitBackground: true }); await pi.close();
  // 2) trecho das imagens reais
  const p = await abrir(b, "trecho");
  const trecho = path.join(AQUI, "trecho.mp4"), n = Math.round((CFG.fim - CFG.inicio) * FPS);
  const ff = spawn("ffmpeg", ["-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", String(FPS), "-i", "-", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", trecho], { stdio: ["pipe", "inherit", "inherit"] });
  for (let f = 0; f < n; f++) { await p.evaluate(t => render(t), CFG.inicio + f / FPS); const buf = await p.screenshot({ type: "jpeg", quality: 94 }); if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once("drain", r)); }
  ff.stdin.end(); await new Promise(r => ff.on("close", r)); await b.close();
  // 3) junta tudo sobre o vídeo da Iasmin (áudio original intacto)
  const id = CFG.identificacao;
  execFileSync("ffmpeg", ["-y", "-loglevel", "error", "-i", video, "-i", trecho, "-loop", "1", "-i", ident, "-filter_complex",
    `[0:v]fps=${FPS},scale=1080:1920:flags=lanczos,setsar=1[a];[1:v]setpts=PTS+${CFG.inicio}/TB[b];` +
    `[a][b]overlay=enable='between(t,${CFG.inicio},${CFG.fim - 0.001})':eof_action=pass[c];` +
    `[2:v]format=rgba,fade=t=in:st=${id.ini}:d=0.45:alpha=1,fade=t=out:st=${id.fim - 0.3}:d=0.3:alpha=1[d];[c][d]overlay=enable='between(t,${id.ini},${id.fim})':shortest=1[v]`,
    "-map", "[v]", "-map", "0:a", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", saida], { stdio: "inherit" });
  console.log("pronto:", saida);
})();
