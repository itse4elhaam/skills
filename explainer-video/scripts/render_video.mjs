#!/usr/bin/env node
/**
 * Render scene_player.html to keyframe PNG stills (--stills / --still-beats) or
 * a 1920x1080 30fps MP4. Supports GPU encoding (--gpu, auto-probing h264_nvenc
 * for Colab GPU offloading) and RAM staging of intermediate chunks in /dev/shm
 * (auto-selected when >= 2 GiB is free, override via --stage-dir) to avoid NVMe
 * write wear during local renders. Respects CAPPED_CPUS when run via capped.sh.
 */
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { spawn, execFileSync } from "node:child_process";
import { createRequire } from "node:module";

function parseArgs(argv) {
  const opts = {
    workDir: null,
    html: null,
    manifest: null,
    audio: null,
    out: null,
    stills: false,
    stillBeats: false,
    single: false,
    workers: null,
    fps: 30,
    gpu: false,
    stageDir: null,
  };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === "--work-dir") opts.workDir = argv[++i];
    else if (a === "--html") opts.html = argv[++i];
    else if (a === "--manifest") opts.manifest = argv[++i];
    else if (a === "--audio") opts.audio = argv[++i];
    else if (a === "--out") opts.out = argv[++i];
    else if (a === "--stills") opts.stills = true;
    else if (a === "--still-beats") { opts.stills = true; opts.stillBeats = true; }
    else if (a === "--parallel") opts.single = false;
    else if (a === "--single") opts.single = true;
    else if (a === "--workers") opts.workers = Number(argv[++i]);
    else if (a === "--fps") opts.fps = Number(argv[++i]);
    else if (a === "--gpu") opts.gpu = true;
    else if (a === "--stage-dir") opts.stageDir = argv[++i];
    else if (a === "--help" || a === "-h") {
      console.log(
        "Usage: render_video.mjs --work-dir <dir> [--out <video.mp4>] [--stills] [--still-beats] [--parallel|--single] [--workers N] [--fps 30] [--gpu] [--stage-dir <dir>]"
      );
      process.exit(0);
    } else {
      throw new Error(`Unknown argument: ${a}`);
    }
  }
  if (!opts.workDir) throw new Error("--work-dir is required");
  opts.workDir = path.resolve(opts.workDir);
  opts.html = path.resolve(opts.html || path.join(opts.workDir, "scene_player.html"));
  opts.manifest = path.resolve(opts.manifest || path.join(opts.workDir, "manifest.json"));
  opts.audio = path.resolve(opts.audio || path.join(opts.workDir, "audio", "narration_master.m4a"));
  if (!opts.stills && !opts.out) throw new Error("--out <video.mp4> is required unless --stills is set");
  if (opts.out) opts.out = path.resolve(opts.out);
  return opts;
}

function getAvailableMemBytes() {
  try {
    const meminfo = fs.readFileSync("/proc/meminfo", "utf8");
    const match = meminfo.match(/^MemAvailable:\s+(\d+)\s+kB$/m);
    if (match) return Number(match[1]) * 1024;
  } catch {
    // non-Linux fallback
  }
  return os.freemem();
}

function computeParallelBudget(sceneCount, requestedWorkers) {
  const totalCpus = Math.max(1, os.cpus().length);
  const availBytes = getAvailableMemBytes();
  const availGiB = availBytes / (1024 ** 3);
  // Reserve 4 GiB RAM headroom and budget ~700 MiB per Chrome + ffmpeg worker.
  const ramHeadroomGiB = 4.0;
  const workerMemGiB = 0.7;
  const ramMaxWorkers = Math.max(1, Math.floor(Math.max(0, availGiB - ramHeadroomGiB) / workerMemGiB));

  let budgetCpus;
  if (process.env.CAPPED_CPUS) {
    budgetCpus = Math.max(1, Number(process.env.CAPPED_CPUS));
  } else {
    // Target ~80-85% of logical CPUs, always leaving 2-3 logical CPUs free on multi-core hosts.
    const headroomCpus = totalCpus <= 4 ? 1 : Math.max(2, Math.min(3, Math.ceil(totalCpus * 0.15)));
    budgetCpus = Math.max(1, totalCpus - headroomCpus);
  }

  const cpuMaxWorkers = Math.max(1, Math.floor(budgetCpus / 2));
  const autoWorkers = Math.min(sceneCount, cpuMaxWorkers, ramMaxWorkers);
  const maxWorkers = requestedWorkers
    ? Math.max(1, Math.min(sceneCount, ramMaxWorkers, requestedWorkers))
    : Math.max(1, autoWorkers);
  const threadsPerWorker = Math.max(1, Math.min(4, Math.floor(budgetCpus / maxWorkers)));

  return {
    totalCpus,
    budgetCpus,
    availGiB,
    maxWorkers,
    threadsPerWorker,
  };
}

function probeNvenc() {
  try {
    execFileSync(
      "ffmpeg",
      ["-v", "error", "-f", "lavfi", "-i", "color=black:s=64x64:d=0.04", "-frames:v", "1", "-c:v", "h264_nvenc", "-f", "null", "-"],
      { stdio: "ignore" }
    );
    return true;
  } catch {
    return false;
  }
}

function getVideoCodecArgs(useGpu, preset) {
  if (useGpu && probeNvenc()) {
    return {
      label: "h264_nvenc",
      args: ["-c:v", "h264_nvenc", "-preset", "p4", "-cq", "19", "-pix_fmt", "yuv420p"],
    };
  }
  if (useGpu) {
    console.log("Notice: --gpu requested but h264_nvenc is unavailable; falling back to libx264.");
  }
  return {
    label: "libx264",
    args: ["-c:v", "libx264", "-preset", preset, "-crf", "18", "-pix_fmt", "yuv420p"],
  };
}

function resolveStageDir(opts) {
  if (opts.stageDir) {
    const dir = path.resolve(opts.stageDir);
    fs.mkdirSync(dir, { recursive: true });
    return { dir, cleanup: false, inRam: dir.startsWith("/dev/shm") };
  }
  const shmRoot = "/dev/shm";
  try {
    fs.accessSync(shmRoot, fs.constants.W_OK);
    const st = fs.statfsSync(shmRoot);
    const freeBytes = Number(st.bavail) * Number(st.bsize);
    if (freeBytes >= 2 * 1024 ** 3) {
      const dir = path.join(shmRoot, `explainer-video-${process.pid}-${Date.now()}`);
      fs.mkdirSync(dir, { recursive: true });
      return { dir, cleanup: true, inRam: true };
    }
  } catch {
    // /dev/shm unavailable or insufficient space; fall back to workDir
  }
  const dir = path.join(opts.workDir, "chunks");
  fs.mkdirSync(dir, { recursive: true });
  return { dir, cleanup: false, inRam: false };
}

function loadPlaywright() {
  const req = createRequire(import.meta.url);
  const candidates = ["playwright"];
  if (process.env.NODE_PATH) {
    for (const dir of process.env.NODE_PATH.split(path.delimiter).filter(Boolean)) {
      candidates.push(path.join(dir, "playwright"));
    }
  }
  candidates.push(
    path.resolve(path.dirname(process.execPath), "../lib/node_modules/playwright"),
    "/usr/local/lib/node_modules/playwright",
    "/usr/lib/node_modules/playwright"
  );
  for (const c of candidates) {
    try {
      return req(c);
    } catch {
      // try next candidate
    }
  }
  throw new Error(
    "Could not load 'playwright'. Install it globally or set NODE_PATH to the directory containing playwright."
  );
}

function findChromeExecutable() {
  const candidates = [
    process.env.CHROME_PATH,
    "/usr/bin/google-chrome",
    "/usr/bin/chromium",
    "/usr/bin/chromium-browser",
    "/snap/bin/chromium",
  ].filter(Boolean);
  for (const p of candidates) {
    if (fs.existsSync(p)) return p;
  }
  return undefined;
}

async function openScenePage(chromium, htmlPath, manifest) {
  const executablePath = findChromeExecutable();
  const launchOpts = {
    headless: true,
    args: ["--no-sandbox", "--disable-dev-shm-usage", "--font-render-hinting=none"],
  };
  if (executablePath) launchOpts.executablePath = executablePath;

  const browser = await chromium.launch(launchOpts);
  const context = await browser.newContext({
    viewport: { width: 1920, height: 1080 },
    deviceScaleFactor: 1,
  });
  const page = await context.newPage();

  const errors = [];
  page.on("pageerror", (err) => errors.push(`pageerror: ${err.message}`));
  page.on("console", (msg) => {
    if (msg.type() === "error") errors.push(`console.error: ${msg.text()}`);
  });

  await page.goto("file://" + htmlPath, { waitUntil: "networkidle" });
  await page.evaluate(async () => {
    if (document.fonts && document.fonts.ready) await document.fonts.ready;
  });
  await page.evaluate((m) => window.initVideo(m), manifest);
  return { browser, context, page, errors };
}

function assertNoErrors(errors, label) {
  if (errors.length) {
    throw new Error(`Browser errors during ${label}:\n  ${errors.join("\n  ")}`);
  }
}

async function renderStills(chromium, opts, manifest) {
  const stillsDir = path.join(opts.workDir, "stills");
  fs.mkdirSync(stillsDir, { recursive: true });
  const { browser, page, errors } = await openScenePage(chromium, opts.html, manifest);
  const saved = [];

  try {
    for (const sc of manifest.scenes) {
      const num = sc.number || String(sc.index + 1).padStart(2, "0");
      if (opts.stillBeats && Array.isArray(sc.beats) && sc.beats.length > 1) {
        for (const b of sc.beats) {
          const sampleT = b.voice_start + Math.max(0.15, (b.voice_end - b.voice_start) * 0.72);
          await page.evaluate((t) => window.renderAt(t), sampleT);
          const out = path.join(stillsDir, `${num}_${sc.id}_b${String(b.index + 1).padStart(2, "0")}_${b.id}.png`);
          await page.screenshot({ path: out, type: "png" });
          saved.push({ out, t: sampleT });
        }
      } else {
        const sampleT = sc.qa_time !== undefined ? sc.qa_time : sc.start + sc.duration * 0.78;
        await page.evaluate((t) => window.renderAt(t), sampleT);
        const out = path.join(stillsDir, `${num}_${sc.id}.png`);
        await page.screenshot({ path: out, type: "png" });
        saved.push({ out, t: sampleT });
      }
    }
    assertNoErrors(errors, "stills capture");
  } finally {
    await browser.close();
  }

  console.log(`Captured ${saved.length} stills in ${stillsDir}:`);
  for (const s of saved) {
    console.log(`  ${s.out} (t=${s.t.toFixed(2)}s)`);
  }
}

function verifyMp4(outMp4, manifest) {
  const probeRaw = execFileSync(
    "ffprobe",
    ["-v", "error", "-show_format", "-show_streams", "-of", "json", outMp4],
    { encoding: "utf8" }
  );
  const probe = JSON.parse(probeRaw);
  const vStream = (probe.streams || []).find((s) => s.codec_type === "video");
  const aStream = (probe.streams || []).find((s) => s.codec_type === "audio");
  if (!vStream) throw new Error(`No video stream found in ${outMp4}`);
  if (!aStream) throw new Error(`No audio stream found in ${outMp4}`);

  const dur = Number(probe.format?.duration || 0);
  const sizeMb = (Number(probe.format?.size || 0) / (1024 * 1024)).toFixed(2);
  const mid = Math.max(0.1, dur * 0.5);
  execFileSync(
    "ffmpeg",
    ["-v", "error", "-ss", mid.toFixed(2), "-i", outMp4, "-frames:v", "1", "-f", "null", "-"],
    { stdio: "inherit" }
  );

  console.log(
    `Verified MP4: ${outMp4}\n` +
    `  Video: ${vStream.codec_name} ${vStream.width}x${vStream.height} ${vStream.pix_fmt} @ ${vStream.r_frame_rate}\n` +
    `  Audio: ${aStream.codec_name} ${aStream.sample_rate}Hz ${aStream.channels}ch\n` +
    `  Duration: ${dur.toFixed(2)}s (manifest ${manifest.total_duration.toFixed(2)}s) · Size: ${sizeMb} MB · Midpoint decode: OK`
  );
}

async function renderSingleStream(chromium, opts, manifest) {
  fs.mkdirSync(path.dirname(opts.out), { recursive: true });
  const threads = process.env.CAPPED_CPUS || "4";
  const codec = getVideoCodecArgs(opts.gpu, "medium");
  const totalFrames = Math.ceil(manifest.total_duration * opts.fps);
  console.log(
    `Rendering ${totalFrames} frames (${manifest.total_duration.toFixed(2)}s @ ${opts.fps}fps, single-stream, codec=${codec.label}, ffmpeg threads=${threads})...`
  );

  const { browser, context, page, errors } = await openScenePage(chromium, opts.html, manifest);
  const cdp = await context.newCDPSession(page);
  const ff = spawn(
    "ffmpeg",
    [
      "-y",
      "-threads", String(threads),
      "-f", "image2pipe",
      "-vcodec", "mjpeg",
      "-framerate", String(opts.fps),
      "-i", "-",
      "-i", opts.audio,
      ...codec.args,
      "-c:a", "copy",
      "-movflags", "+faststart",
      "-shortest",
      opts.out,
    ],
    { stdio: ["pipe", "inherit", "inherit"] }
  );

  const t0 = Date.now();
  try {
    for (let f = 0; f < totalFrames; f++) {
      await page.evaluate((ts) => window.renderAt(ts), f / opts.fps);
      const { data } = await cdp.send("Page.captureScreenshot", { format: "jpeg", quality: 90 });
      const buf = Buffer.from(data, "base64");
      if (!ff.stdin.write(buf)) {
        await new Promise((res) => ff.stdin.once("drain", res));
      }
      if (f > 0 && f % 600 === 0) {
        const elapsed = ((Date.now() - t0) / 1000).toFixed(1);
        console.log(`Progress: ${f}/${totalFrames} (${((f / totalFrames) * 100).toFixed(1)}%) in ${elapsed}s`);
      }
    }
    ff.stdin.end();
    await new Promise((res, rej) => {
      ff.on("close", (code) => (code === 0 ? res() : rej(new Error(`ffmpeg exited ${code}`))));
    });
    assertNoErrors(errors, "single-stream render");
  } finally {
    await browser.close();
  }
  console.log(`Encoded in ${((Date.now() - t0) / 1000).toFixed(1)}s`);
  verifyMp4(opts.out, manifest);
}

async function renderParallel(chromium, opts, manifest) {
  fs.mkdirSync(path.dirname(opts.out), { recursive: true });
  const stage = resolveStageDir(opts);
  const chunksDir = stage.dir;
  const codec = getVideoCodecArgs(opts.gpu, "fast");

  const totalFrames = Math.ceil(manifest.total_duration * opts.fps);
  const ranges = manifest.scenes.map((sc, idx) => {
    const startFrame = idx === 0 ? 0 : Math.round(sc.start * opts.fps);
    const endFrame = idx === manifest.scenes.length - 1 ? totalFrames : Math.round(manifest.scenes[idx + 1].start * opts.fps);
    return { sc, startFrame, endFrame };
  });

  const budget = computeParallelBudget(ranges.length, opts.workers);
  console.log(
    `Rendering ${totalFrames} frames across ${ranges.length} scenes ` +
    `(${budget.maxWorkers} parallel workers x ${budget.threadsPerWorker} ffmpeg threads; codec=${codec.label}; ` +
    `staging=${chunksDir}${stage.inRam ? " [RAM]" : ""}; ` +
    `CPU budget ${budget.budgetCpus}/${budget.totalCpus}, MemAvailable ${budget.availGiB.toFixed(1)} GiB)...`
  );

  const t0 = Date.now();
  const chunkPaths = new Array(ranges.length);
  let nextIdx = 0;

  async function workerLoop() {
    while (true) {
      const idx = nextIdx++;
      if (idx >= ranges.length) return;
      const { sc, startFrame, endFrame } = ranges[idx];
      const chunkPath = path.join(chunksDir, `chunk_${String(idx).padStart(2, "0")}.mp4`);
      const { browser, context, page, errors } = await openScenePage(chromium, opts.html, manifest);
      const cdp = await context.newCDPSession(page);
      const ff = spawn(
        "ffmpeg",
        [
          "-y",
          "-threads", String(budget.threadsPerWorker),
          "-f", "image2pipe",
          "-vcodec", "mjpeg",
          "-framerate", String(opts.fps),
          "-i", "-",
          ...codec.args,
          "-an",
          chunkPath,
        ],
        { stdio: ["pipe", "ignore", "ignore"] }
      );
      const wt0 = Date.now();
      try {
        for (let f = startFrame; f < endFrame; f++) {
          await page.evaluate((ts) => window.renderAt(ts), f / opts.fps);
          const { data } = await cdp.send("Page.captureScreenshot", { format: "jpeg", quality: 90 });
          const buf = Buffer.from(data, "base64");
          if (!ff.stdin.write(buf)) {
            await new Promise((res) => ff.stdin.once("drain", res));
          }
        }
        ff.stdin.end();
        await new Promise((res, rej) => {
          ff.on("close", (code) => (code === 0 ? res() : rej(new Error(`chunk ${idx} ffmpeg exited ${code}`))));
        });
        assertNoErrors(errors, `scene ${sc.id}`);
      } finally {
        await browser.close();
      }
      chunkPaths[idx] = chunkPath;
      console.log(
        `[done] scene ${idx + 1}/${ranges.length} (${endFrame - startFrame} frames) in ${((Date.now() - wt0) / 1000).toFixed(1)}s`
      );
    }
  }

  try {
    await Promise.all(Array.from({ length: maxWorkersOrOne(budget.maxWorkers) }, () => workerLoop()));

    const listFile = path.join(chunksDir, "concat.txt");
    fs.writeFileSync(listFile, chunkPaths.map((p) => `file '${p.replace(/'/g, "'\\''")}'`).join("\n"));

    execFileSync(
      "ffmpeg",
      [
        "-y",
        "-f", "concat",
        "-safe", "0",
        "-i", listFile,
        "-i", opts.audio,
        "-c:v", "copy",
        "-c:a", "copy",
        "-movflags", "+faststart",
        "-shortest",
        opts.out,
      ],
      { stdio: "ignore" }
    );
  } finally {
    if (stage.cleanup) {
      fs.rmSync(chunksDir, { recursive: true, force: true });
    }
  }

  console.log(`Parallel encode + mux finished in ${((Date.now() - t0) / 1000).toFixed(1)}s`);
  verifyMp4(opts.out, manifest);
}

function maxWorkersOrOne(n) {
  return Math.max(1, n);
}

async function main() {
  const opts = parseArgs(process.argv.slice(2));
  const manifest = JSON.parse(fs.readFileSync(opts.manifest, "utf8"));
  const { chromium } = loadPlaywright();

  if (opts.stills) {
    await renderStills(chromium, opts, manifest);
  } else if (opts.single || manifest.scenes.length <= 1) {
    await renderSingleStream(chromium, opts, manifest);
  } else {
    await renderParallel(chromium, opts, manifest);
  }
}

main().catch((err) => {
  console.error(err.stack || err.message || err);
  process.exit(1);
});
