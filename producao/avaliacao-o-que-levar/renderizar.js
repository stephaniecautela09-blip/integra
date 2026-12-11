// Renderiza o Reels quadro a quadro (Chromium + ffmpeg).
// Uso: node renderizar.js                      -> vídeo + capa
//      node renderizar.js quadros 4.5 7 10      -> só imagens de conferência nesses segundos
//      node renderizar.js capa                  -> só a capa
const { chromium } = require("playwright");
const { spawn } = require("child_process");
const fs = require("fs"), path = require("path");

const AQUI = __dirname;
const ENTREGA = path.resolve(AQUI, "..", "..", "integra-o-que-levar-avaliacao-reels");
const TL = JSON.parse(fs.readFileSync(path.join(AQUI, "timeline.json"), "utf8"));
const FPS = 30;

async function abrir(browser, arquivo) {
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
  await page.addInitScript(`window.TL = ${JSON.stringify(TL)};`);
  await page.goto("file://" + path.join(AQUI, arquivo));
  await page.evaluate(() => document.fonts.ready);
  await page.waitForFunction(() => document.fonts.check('700 50px "Inter"') && document.fonts.check('500 100px "Fraunces"'));
  await page.evaluate(() => Promise.all([...document.images].map(i => i.decode().catch(() => {}))));
  return page;
}

(async () => {
  const browser = await chromium.launch();
  const args = process.argv.slice(2);

  if (args[0] !== "quadros") {
    const capa = await abrir(browser, "capa.html");
    await capa.screenshot({ path: path.join(ENTREGA, "integra-o-que-levar-avaliacao-capa.png") });
    await capa.close();
    if (args[0] === "capa") { await browser.close(); return; }
  }

  const page = await abrir(browser, "cena.html");
  if (args[0] === "quadros") {
    const dir = path.join(AQUI, "conferencia"); fs.mkdirSync(dir, { recursive: true });
    for (const s of args.slice(1)) {
      await page.evaluate(t => render(t), parseFloat(s));
      await page.screenshot({ path: path.join(dir, `quadro-${s}.png`) });
    }
    await browser.close(); return;
  }

  if (!fs.existsSync(path.join(AQUI, "audio", "mix.wav"))) { console.error("Falta audio/mix.wav: rode antes python3 gerar_audio.py"); process.exit(1); }
  const total = Math.ceil(TL.duracao * FPS);
  const saida = path.join(ENTREGA, "integra-o-que-levar-avaliacao-reels.mp4");
  const ff = spawn("ffmpeg", ["-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", String(FPS), "-i", "-",
    "-i", path.join(AQUI, "audio", "mix.wav"), "-map", "0:v", "-map", "1:a",
    "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-r", String(FPS),
    "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000", "-c:a", "aac", "-b:a", "192k",
    "-t", String(total / FPS), "-movflags", "+faststart", saida], { stdio: ["pipe", "inherit", "inherit"] });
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
