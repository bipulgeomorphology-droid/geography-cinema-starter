#!/usr/bin/env node
/**
 * Deterministic 60fps Headless CesiumJS 3D Terrain Flyover Capture
 * Supports CLI overrides for 1-tap GitHub Actions mobile workflow.
 */
import { chromium } from "playwright";
import { spawn } from "node:child_process";
import path from "node:path";
import fs from "node:fs";

const args = Object.fromEntries(
  process.argv.slice(2).reduce((acc, cur, idx, arr) => {
    if (cur.startsWith("--")) acc.push([cur.slice(2), arr[idx + 1]]);
    return acc;
  }, [])
);

const TOKEN = process.env.CESIUM_ION_TOKEN;
if (!TOKEN) {
  console.error("ERROR: Set CESIUM_ION_TOKEN in GitHub Secrets or .env file.");
  process.exit(1);
}

const WIDTH = Number(args.width || 1080);
const HEIGHT = Number(args.height || 1920);
const FPS = Number(args.fps || 30);
const SECONDS = Number(args.seconds || 10);
const TOTAL_FRAMES = Math.round(FPS * SECONDS);
const OUT_FILE = args.out || "output/geo_flyover.mp4";
const LABEL = args.label || "CIRQUE DE MAFATE · 21°03'S 55°25'E";
const LAT = Number(args.lat ?? -21.0539);
const LON = Number(args.lon ?? 55.4205);
const ALT = Number(args.alt ?? 1100);

fs.mkdirSync(path.dirname(OUT_FILE), { recursive: true });

// Auto-generate a dramatic orbital-to-ridge 4-point Catmull-Rom spline around any target lat/lon
const SCENE_CONFIG = {
  token: TOKEN,
  label: LABEL,
  target: { lon: LON, lat: LAT, alt: ALT },
  waypoints: [
    { lon: LON - 0.036, lat: LAT - 0.040, alt: ALT + 3200 },
    { lon: LON - 0.018, lat: LAT - 0.018, alt: ALT + 1700 },
    { lon: LON - 0.005, lat: LAT - 0.006, alt: ALT + 850 },
    { lon: LON + 0.012, lat: LAT + 0.009, alt: ALT + 1150 }
  ]
};

const isMov = OUT_FILE.toLowerCase().endsWith(".mov");
const codecArgs = isMov
  ? ["-c:v", "prores_ks", "-profile:v", "3", "-pix_fmt", "yuv422p10le"]
  : ["-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart"];

const ffmpeg = spawn("ffmpeg", [
  "-y",
  "-f", "image2pipe",
  "-vcodec", "png",
  "-r", String(FPS),
  "-i", "-",
  ...codecArgs,
  "-r", String(FPS),
  "-video_track_timescale", String(FPS * 1000),
  OUT_FILE
], { stdio: ["pipe", "inherit", "inherit"] });

const browser = await chromium.launch({
  headless: true,
  args: [
    "--use-gl=angle",
    "--enable-webgl",
    "--ignore-gpu-blocklist",
    "--disable-dev-shm-usage"
  ]
});

const page = await browser.newPage({ viewport: { width: WIDTH, height: HEIGHT } });
const sceneUrl = "file://" + path.resolve("scene/cesium_flyover.html");
await page.goto(sceneUrl, { waitUntil: "networkidle" });
await page.evaluate(cfg => window.initGeoScene(cfg), SCENE_CONFIG);
await page.waitForFunction(() => window.__GEO_READY === true, { timeout: 45000 });

console.log(`Capturing ${TOTAL_FRAMES} deterministic frames (${WIDTH}x${HEIGHT} @ ${FPS}fps) -> ${OUT_FILE}`);
for (let f = 0; f < TOTAL_FRAMES; f++) {
  const tNorm = f / Math.max(1, TOTAL_FRAMES - 1);
  await page.evaluate(t => window.__stepFrame(t), tNorm);
  const pngBuffer = await page.screenshot({ type: "png" });
  if (!ffmpeg.stdin.write(pngBuffer)) {
    await new Promise(resolve => ffmpeg.stdin.once("drain", resolve));
  }
  if (f % FPS === 0) console.log(`  Rendered ${(f / FPS).toFixed(1)}s / ${SECONDS}s`);
}

ffmpeg.stdin.end();
await new Promise((resolve, reject) => ffmpeg.on("close", code => (code === 0 ? resolve() : reject(new Error(`FFmpeg exited ${code}`)))));
await browser.close();
console.log("Done:", OUT_FILE);
