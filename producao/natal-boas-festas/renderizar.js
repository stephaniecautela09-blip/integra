// Coloca as imagens de Natal por cima do vídeo editado pela Iasmin, só entre 4,0 s e 8,63 s.
// Fora dessa janela o vídeo dela fica igual (imagem, legenda, logo, transições e áudio dela).
// Uso: node renderizar.js /caminho/copy_BD832DD5-377A-4F40-AB62-C62BC59FF326.mov   -> vídeo + capa
//      node renderizar.js capa                                                     -> só a capa
const { chromium } = require("playwright");
const { spawn } = require("child_process");
const fs = require("fs"), path = require("path");

const AQUI = __dirname;
const ENTREGA = path.resolve(AQUI, "..", "..", "integra-natal-boas-festas-dez");
fs.mkdirSync(ENTREGA, { recursive: true });
const TL = JSON.parse(fs.readFileSync(process.env.TIMELINE || path.join(AQUI, "timeline.json"), "utf8"));
const FPS = TL.fps;

async function preparar(page) {
  await page.evaluate(() => document.fonts.ready);
  await page.evaluate(() => Promise.all([
    document.fonts.load('800 40px "Montserrat"', "SEJA ÇÃ"),
    document.fonts.load('400 90px "Fraunces"', "Natal"),
    document.fonts.load('600 50px "Inter"', "Natal"),
  ]).catch(() => 0));
  await page.evaluate(() => Promise.all([...document.images].filter(i => i.src).map(i => i.decode().catch(() => 0))));
}

(async () => {
  const args = process.argv.slice(2);
  const browser = await chromium.launch();

  // capa (sugestão; usa img/capa-quadro.jpg tirado por preparar.sh)
  if (fs.existsSync(path.join(AQUI, "img", "capa-quadro.jpg"))) {
    const capa = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
    await capa.goto("file://" + path.join(AQUI, "capa.html"));
    await preparar(capa);
    await capa.screenshot({ path: path.join(ENTREGA, "integra-natal-capa.png") });
    await capa.close();
  }
  if (args[0] === "capa" || !args[0]) { await browser.close(); return; }

  const video = path.resolve(args[0]);
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
  await page.addInitScript(`window.TL = ${JSON.stringify(TL)};`);
  await page.goto("file://" + path.join(AQUI, "cena.html"));
  await preparar(page);

  const f0 = Math.round(TL.insercao.ini * FPS), f1 = Math.round(TL.insercao.fim * FPS); // 120 .. 259
  const saida = process.env.SAIDA || path.join(ENTREGA, "integra-natal-reels-com-imagens.mp4");
  const ff = spawn("ffmpeg", ["-y", "-loglevel", "error",
    "-i", video,
    "-f", "image2pipe", "-framerate", String(FPS), "-i", "-",
    "-filter_complex",
    `[0:v]fps=${FPS},scale=1080:1920:flags=lanczos,setsar=1[b];` +
    `[1:v]setpts=PTS-STARTPTS+${f0}/(${FPS}*TB)[o];` +
    `[b][o]overlay=0:0:eof_action=pass,format=yuv420p[v]`,
    "-map", "[v]", "-map", "0:a", "-c:v", "libx264", "-preset", "medium", "-crf", "16",
    "-c:a", "copy", "-movflags", "+faststart", saida], { stdio: ["pipe", "inherit", "inherit"] });

  for (let f = f0; f <= f1; f++) {
    await page.evaluate(t => render(t), f / FPS);
    const buf = await page.screenshot({ type: "jpeg", quality: 95 });
    if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once("drain", r));
  }
  ff.stdin.end();
  await new Promise(r => ff.on("close", r));
  await browser.close();
  console.log("pronto:", saida);
})();
