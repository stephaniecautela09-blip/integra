// Troca o trecho do computador (com a foto de cirurgia na TV) por imagens reais, mantendo a edição e o áudio originais.
// Uso: node montar.js VIDEO_ORIGINAL.mov [saida.mp4]
const { chromium } = require("playwright"); const { spawn, execFileSync } = require("child_process");
const fs = require("fs"), path = require("path");
const AQUI = __dirname, FPS = 30;
const CFG = JSON.parse(fs.readFileSync(path.join(AQUI, "imagens.json"), "utf8"));
const PAL = JSON.parse(fs.readFileSync(path.join(AQUI, "transcricao-whisper.json"), "utf8")).flatMap(s => s.palavras)
  .map(w => ({ p: w.p.trim().replace(/^exigem$/, "exige"), i: w.i, f: w.f })).filter(w => w.i >= CFG.inicio - 0.3 && w.i < CFG.fim);
const [video, saida = path.join(AQUI, "..", "..", "integra-osteointegracao-imagens-reais", "integra-osteointegracao-reels.mp4")] = process.argv.slice(2);
fs.mkdirSync(path.dirname(saida), { recursive: true });
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  await p.addInitScript(`window.CFG=${JSON.stringify(CFG)};window.PAL=${JSON.stringify(PAL)};`);
  await p.goto("file://" + path.join(AQUI, "montagem.html")); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(500);
  const trecho = path.join(AQUI, "trecho.mp4"), n = Math.round((CFG.fim - CFG.inicio) * FPS);
  const ff = spawn("ffmpeg", ["-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", String(FPS), "-i", "-", "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p", trecho], { stdio: ["pipe", "inherit", "inherit"] });
  for (let f = 0; f < n; f++) { await p.evaluate(t => render(t), CFG.inicio + f / FPS); const buf = await p.screenshot({ type: "jpeg", quality: 93 }); if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once("drain", r)); }
  ff.stdin.end(); await new Promise(r => ff.on("close", r)); await b.close();
  execFileSync("ffmpeg", ["-y", "-loglevel", "error", "-i", video, "-i", trecho, "-filter_complex",
    `[0:v]fps=${FPS},scale=1080:1920:flags=lanczos,setsar=1[a];[1:v]setpts=PTS+${CFG.inicio}/TB[b];[a][b]overlay=enable='between(t,${CFG.inicio},${CFG.fim - 0.001})':eof_action=pass[v]`,
    "-map", "[v]", "-map", "0:a", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", saida], { stdio: "inherit" });
  console.log("pronto:", saida);
})();
