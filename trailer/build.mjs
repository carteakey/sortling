// Render the trailer: scene.html -> frames (headless Chromium, window.__seek(t) per frame) -> video, then the mix -> the master.
//
// usage:
//   node build.mjs --at 2.0,8.3,19.0          stills at those times -> build/stills/t<time>.png (for looking)
//   node build.mjs --sample 30                every 30th frame -> build/stills/ (a contact sheet's worth)
//   node build.mjs                            the full render: build/video.mp4 (no sound), build/sfx.json
//   node build.mjs --mux                      build/video.mp4 + build/mix.wav -> build/sortling-trailer.mp4 (-14 LUFS)
// options: --workers 4, --from S --to S (a range), --fps 60
//          --variant wake   the wake-up opening (scene.html?v=wake); every output gets the suffix, e.g. build/sortling-trailer-wake.mp4
//
// Playwright comes from k-squared's node_modules (K2, default ~/repos/k-squared). The art comes from the sortling checkout
// above this folder (or SORTLING), served at the root so the scene's /assets/ paths resolve.
import { createRequire } from "node:module";
import { createReadStream, existsSync, mkdirSync, rmSync, statSync, writeFileSync } from "node:fs";
import { spawn, spawnSync, execFileSync } from "node:child_process";
import http from "node:http";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const HERE = path.dirname(fileURLToPath(import.meta.url));
// the sortling checkout this trailer sits in (trailer/): the scene loads its art from /assets/
function sortlingRoot() {
  if (process.env.SORTLING) return path.resolve(process.env.SORTLING);
  for (let d = HERE; d !== path.dirname(d); d = path.dirname(d)) if (existsSync(path.join(d, "sortling.py"))) return d;
  throw new Error("can't find the sortling checkout above this folder: set SORTLING=/path/to/sortling");
}
const REPO = sortlingRoot(), SCENE = "/" + path.relative(REPO, HERE).split(path.sep).join("/") + "/scene.html";
const K2 = process.env.K2 || path.join(os.homedir(), "repos", "k-squared");
const { chromium } = createRequire(path.join(K2, "package.json"))("playwright");
const BUILD = path.join(HERE, "build");

const a = { at: null, sample: 0, workers: 4, from: 0, to: null, mux: false, fps: null, variant: "" };
for (let v = process.argv.slice(2), i = 0; i < v.length; i++) {
  const k = v[i];
  if (k === "--at") a.at = v[++i].split(",").map(Number);
  else if (k === "--sample") a.sample = +v[++i];
  else if (k === "--workers") a.workers = +v[++i];
  else if (k === "--from") a.from = +v[++i];
  else if (k === "--to") a.to = +v[++i];
  else if (k === "--fps") a.fps = +v[++i];
  else if (k === "--mux") a.mux = true;
  else if (k === "--variant") a.variant = v[++i];
  else throw new Error(`unknown argument ${k}`);
}

function serve() {
  const MIME = { ".html": "text/html", ".png": "image/png", ".jpg": "image/jpeg", ".woff2": "font/woff2", ".wav": "audio/wav", ".js": "text/javascript", ".json": "application/json" };
  const server = http.createServer((req, res) => {
    const f = path.join(REPO, decodeURIComponent(req.url.split("?")[0]));
    if (!f.startsWith(REPO)) { res.writeHead(403); return res.end(); }
    try { if (statSync(f).isFile()) { res.writeHead(200, { "Content-Type": MIME[path.extname(f)] || "application/octet-stream" }); return createReadStream(f).pipe(res); } } catch {}
    res.writeHead(404); res.end();
  });
  return new Promise((r) => server.listen(0, "127.0.0.1", () => r(server)));
}

async function openPage(browser, port) {
  const page = await browser.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 });
  const errors = [];
  page.on("pageerror", (e) => { errors.push(e.message); console.error("[pageerror]", e.message); });
  page.on("console", (m) => { if (m.type() === "error") console.error("[console]", m.text()); });
  await page.goto(`http://127.0.0.1:${port}${SCENE}?capture=1${a.variant ? `&v=${a.variant}` : ""}`);
  await page.evaluate(() => window.__ready);
  if (errors.length || !(await page.evaluate(() => typeof window.__seek === "function"))) throw new Error(`scene.html failed to load: ${errors.join("; ")}`);
  return page;
}

async function stills(browser, port, times) {
  const out = path.join(BUILD, "stills"); mkdirSync(out, { recursive: true });
  const page = await openPage(browser, port);
  for (const t of times) {
    await page.evaluate((t) => window.__seek(t), t);
    await page.evaluate(() => new Promise((r) => requestAnimationFrame(() => r())));
    const f = path.join(out, `t${t.toFixed(3).padStart(7, "0")}.png`);
    await page.screenshot({ path: f });
  }
  console.log(`stills  ${times.length} -> ${path.relative(HERE, out)}/`);
}

async function chunk(browser, port, f0, f1, fps, file) {
  const page = await openPage(browser, port);
  const ff = spawn("ffmpeg", ["-y", "-hide_banner", "-loglevel", "error", "-f", "image2pipe", "-framerate", String(fps), "-c:v", "png", "-i", "-",
    "-c:v", "libx264", "-preset", "medium", "-crf", "12", "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", file],
    { stdio: ["pipe", "inherit", "inherit"] });
  const done = new Promise((r, j) => ff.on("close", (c) => (c ? j(new Error(`ffmpeg ${c}`)) : r())));
  for (let f = f0; f < f1; f++) {
    await page.evaluate((t) => window.__seek(t), f / fps);
    const buf = await page.screenshot({ type: "png" });
    if (!ff.stdin.write(buf)) await new Promise((r) => ff.stdin.once("drain", r));
  }
  ff.stdin.end(); await done; await page.close();
}

function loudness(file) {
  const r = spawnSync("ffmpeg", ["-hide_banner", "-nostats", "-i", file, "-af", "loudnorm=print_format=json", "-f", "null", "-"], { encoding: "utf8" });
  return JSON.parse(r.stderr.match(/\{[^{}]*\}/g).at(-1));
}

const SUF = a.variant ? `-${a.variant}` : "";

if (a.mux) {
  const video = path.join(BUILD, `video${SUF}.mp4`), wav = path.join(BUILD, `mix${SUF}.wav`), out = path.join(BUILD, `sortling-trailer${SUF}.mp4`);
  const m = loudness(wav);
  const gain = Math.min(-14 - parseFloat(m.input_i), -1.5 - parseFloat(m.input_tp));
  console.log(`loud    mix ${m.input_i} LUFS, true peak ${m.input_tp} dBTP -> gain ${gain.toFixed(2)} dB`);
  execFileSync("ffmpeg", ["-y", "-hide_banner", "-loglevel", "error", "-i", video, "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
    "-af", `volume=${gain.toFixed(2)}dB`, "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-movflags", "+faststart", "-shortest", out], { stdio: "inherit" });
  const f = loudness(out);
  console.log(`master  ${path.relative(HERE, out)}: ${f.input_i} LUFS, true peak ${f.input_tp} dBTP`);
  process.exit(0);
}

mkdirSync(BUILD, { recursive: true });
const server = await serve(), port = server.address().port;
const browser = await chromium.launch({ headless: true });
const probe = await openPage(browser, port);
const TOTAL = await probe.evaluate(() => window.__TOTAL_DURATION__), FPS = a.fps || (await probe.evaluate(() => window.__FPS__));
writeFileSync(path.join(BUILD, `sfx${SUF}.json`), JSON.stringify(await probe.evaluate(() => window.__SFX__), null, 0));
await probe.close();

if (a.at) await stills(browser, port, a.at);
else if (a.sample) {
  const ts = []; for (let f = Math.round(a.from * FPS); f < Math.round((a.to ?? TOTAL) * FPS); f += a.sample) ts.push(f / FPS);
  await stills(browser, port, ts);
} else {
  const f0 = Math.round(a.from * FPS), f1 = Math.round((a.to ?? TOTAL) * FPS), n = f1 - f0;
  const dir = path.join(BUILD, `chunks${SUF}`); rmSync(dir, { recursive: true, force: true }); mkdirSync(dir, { recursive: true });
  const per = Math.ceil(n / a.workers), files = [];
  const t0 = Date.now();
  console.log(`frames  ${n} at ${FPS} fps, ${a.workers} workers`);
  await Promise.all(Array.from({ length: a.workers }, (_, w) => {
    const s = f0 + w * per, e = Math.min(f1, s + per); const file = path.join(dir, `c${w}.mp4`); files[w] = file;
    return s < e ? chunk(browser, port, s, e, FPS, file) : Promise.resolve();
  }));
  writeFileSync(path.join(dir, "list.txt"), files.filter(existsSync).map((f) => `file '${f}'`).join("\n"));
  execFileSync("ffmpeg", ["-y", "-hide_banner", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", path.join(dir, "list.txt"), "-c", "copy", path.join(BUILD, `video${SUF}.mp4`)], { stdio: "inherit" });
  console.log(`video   build/video${SUF}.mp4 in ${((Date.now() - t0) / 1000).toFixed(0)} s`);
}
await browser.close(); server.close();
