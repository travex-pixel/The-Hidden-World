// Frame renderer: loads renderer/index.html in headless Chromium, renders every frame deterministically,
// and pipes PNG frames into ffmpeg to produce a silent H.264 video.
// usage: node pipeline/render.mjs <plan.json> <out_silent.mp4>
import { chromium } from 'playwright';
import { injectG3, usesG3 } from './g3.mjs';
import { spawn } from 'node:child_process';
import { readFileSync, writeFileSync, unlinkSync } from 'node:fs';
import { resolve, dirname } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const [planPath, outPath] = process.argv.slice(2);
if (!planPath || !outPath) { console.error('usage: node render.mjs plan.json out.mp4'); process.exit(2); }
const plan = JSON.parse(readFileSync(planPath, 'utf8'));
const { width, height, fps, seed, timeline, episode, scenes_js } = plan;
const total = timeline[timeline.length - 1].end;
const nFrames = Math.round(total * fps);

// A 3D episode renders about 2 s a frame in software WebGL, so its frames are split into contiguous ranges rendered by
// parallel browsers (HW_RENDER_JOBS, default 3) and joined losslessly; every frame is a pure function of its time.
const g3 = usesG3(plan);
const jobs = Math.max(1, Math.min(8, parseInt(process.env.HW_RENDER_JOBS || (g3 ? '3' : '1'), 10) || 1));
const t0 = Date.now();

async function renderRange(job, i0, i1, out) {
  const browser = await chromium.launch({ args: ['--font-render-hinting=none', '--disable-gpu'] });
  const page = await browser.newPage({ viewport: { width, height }, deviceScaleFactor: 1 });
  page.on('pageerror', e => { console.error('[page error]', e.message); process.exitCode = 1; });
  await page.goto(pathToFileURL(resolve(here, '../renderer/index.html')).href);
  await injectG3(page, plan, { dry: false });   // the 3D kit, when the scene file uses it
  await page.addScriptTag({ path: resolve(here, '..', scenes_js) });
  await page.evaluate(() => document.fonts.ready);
  await page.evaluate(({ episode, timeline, seed, visual, art, cast }) => window.HW.setup(episode, timeline, seed, visual, art, cast), { episode, timeline, seed, visual: plan.visual, art: plan.art, cast: plan.cast });
  const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', String(fps), '-i', '-', '-an', ...(plan.vf ? ['-vf', plan.vf] : []),
    '-c:v', 'libx264', '-preset', plan.preset || 'medium', '-crf', String(plan.crf ?? 20), '-pix_fmt', 'yuv420p', '-r', String(fps), out], { stdio: ['pipe', 'inherit', 'inherit'] });
  const ffDone = new Promise((res, rej) => ff.on('close', c => c === 0 ? res() : rej(new Error('ffmpeg exit ' + c))));
  let lastScene = -1; const tag = jobs > 1 ? `[render ${job + 1}/${jobs}]` : '[render]';
  for (let i = i0; i < i1; i++) {
    const t = i / fps;
    const sceneIdx = await page.evaluate(async t => { const i = window.HW.frame(t); await window.HW.ready(); return i; }, t);
    if (sceneIdx !== lastScene) { console.log(`${tag} scene ${sceneIdx + 1}/${timeline.length} (${timeline[sceneIdx].id}) at ${t.toFixed(2)}s`); lastScene = sceneIdx; }
    const png = await page.screenshot({ type: 'jpeg', quality: g3 ? 97 : 95, animations: 'disabled', caret: 'hide' }); // JPEG: ~6x faster than PNG in Chromium for grainy frames
    if (!ff.stdin.write(png)) await new Promise(r => ff.stdin.once('drain', r));
    if ((i - i0) % 150 === 0 && i > i0) console.log(`${tag} ${i - i0}/${i1 - i0} frames, ${((Date.now() - t0) / 1000).toFixed(0)}s elapsed`);
  }
  ff.stdin.end();
  await ffDone;
  await browser.close();
}

if (jobs === 1) await renderRange(0, 0, nFrames, outPath);
else {
  const per = Math.ceil(nFrames / jobs), parts = [];
  for (let j = 0; j < jobs; j++) { const a = j * per, b = Math.min(nFrames, a + per); if (a < b) parts.push([j, a, b, outPath.replace(/\.mp4$/, `.part${j}.mp4`)]); }
  await Promise.all(parts.map(p => renderRange(...p)));
  const list = outPath.replace(/\.mp4$/, '.parts.txt');
  writeFileSync(list, parts.map(p => `file '${resolve(p[3])}'\n`).join(''));
  await new Promise((res, rej) => spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', list, '-c', 'copy', outPath], { stdio: 'inherit' }).on('close', c => c === 0 ? res() : rej(new Error('ffmpeg concat exit ' + c))));
  for (const p of parts) unlinkSync(p[3]); unlinkSync(list);
}
console.log(`[render] done: ${nFrames} frames in ${((Date.now() - t0) / 1000).toFixed(0)}s -> ${outPath}`);
