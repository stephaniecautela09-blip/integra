// Renderiza o vídeo quadro a quadro (Chromium + ffmpeg).
// Uso: node renderizar.js                       -> capa + vídeo
//      node renderizar.js capa                  -> só a capa
//      node renderizar.js quadros 1.2 5 9.5     -> só imagens de conferência nesses segundos
// Antes: python3 gerar_audio.py (gera audio/mix.wav e timeline.json)
//        python3 preparar_imagens.py (gera clipes/ e cortes.json)
// Os quadros do rosto (rosto/r0001.jpg ...) saem do vídeo original da Iasmin:
//   ffmpeg -i ORIGINAL.mov -t 5.22 -vf "scale=1080:1920,fps=30" -q:v 2 rosto/r%04d.jpg
const { chromium } = require("playwright");
const { spawn } = require("child_process");
const fs = require("fs"), path = require("path");

const AQUI = __dirname;
const ENTREGA = path.resolve(AQUI, "..", "..", "integra-avaliacoes-diferentes-11-12");
const TL = JSON.parse(fs.readFileSync(path.join(AQUI, "timeline.json"), "utf8"));
const CORTES = JSON.parse(fs.readFileSync(path.join(AQUI, "cortes.json"), "utf8"));
const FPS = 30;

(async () => {
  fs.mkdirSync(ENTREGA, { recursive: true });
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
  await page.addInitScript(`window.TL = ${JSON.stringify(TL)}; window.CORTES = ${JSON.stringify(CORTES)};`);
  await page.goto("file://" + path.join(AQUI, "cena.html"));
  await page.evaluate(() => document.fonts.ready);
  await page.waitForFunction(() => document.fonts.check('600 50px "Inter"') && document.fonts.check('500 100px "Fraunces"'));
  await page.evaluate(() => Promise.all([...document.images].filter(i => i.src).map(i => i.decode())));

  const args = process.argv.slice(2);
  if (args[0] === "quadros") {
    const dir = path.join(AQUI, "conferencia"); fs.mkdirSync(dir, { recursive: true });
    for (const s of args.slice(1)) {
      await page.evaluate(t => render(t), parseFloat(s));
      await page.screenshot({ path: path.join(dir, `quadro-${s}.png`) });
    }
    await browser.close(); return;
  }

  // capa (quadro do vídeo + texto, em capa.html)
  const capa = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
  await capa.goto("file://" + path.join(AQUI, "capa.html"));
  await capa.evaluate(() => document.fonts.ready);
  await capa.evaluate(() => Promise.all([...document.images].map(i => i.decode())));
  await capa.screenshot({ path: path.join(ENTREGA, "integra-avaliacoes-diferentes-capa.png") });
  await capa.close();
  if (args[0] === "capa") { await browser.close(); return; }

  if (!fs.existsSync(path.join(AQUI, "audio", "mix.wav"))) { console.error("Falta audio/mix.wav: rode antes python3 gerar_audio.py"); process.exit(1); }
  const total = Math.ceil(TL.duracao * FPS);
  const saida = path.join(ENTREGA, "integra-avaliacoes-diferentes-reels.mp4");
  const ff = spawn("ffmpeg", ["-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", String(FPS), "-i", "-",
    "-i", path.join(AQUI, "audio", "mix.wav"), "-map", "0:v", "-map", "1:a",
    "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-r", String(FPS),
    "-ar", "48000", "-c:a", "aac", "-b:a", "192k", "-t", String(total / FPS), "-movflags", "+faststart", saida], { stdio: ["pipe", "inherit", "inherit"] });
  for (let f = 0; f < total; f++) {
    await page.evaluate(t => render(t), f / FPS);
    const buf = await page.screenshot({ type: "jpeg", quality: 93 });
    if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once("drain", r));
    if (f % 150 === 0) console.log(`quadro ${f}/${total}`);
  }
  ff.stdin.end();
  await new Promise(r => ff.on("close", r));
  await browser.close();
  console.log("pronto:", saida);
})();
