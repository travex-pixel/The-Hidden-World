// Loads the 3D kit (renderer/g3.js + three.js) into a renderer page when the episode's scene file uses it (E.g3).
// The kit is bundled in memory with esbuild on each run; nothing is written to the repo.
// usage: await injectG3(page, plan, { dry })   (call after index.html is loaded and before the scene file is added)
import { readFileSync } from 'node:fs';
import { resolve, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');

export function usesG3(plan) { return /\bg3\b/.test(readFileSync(resolve(root, plan.scenes_js), 'utf8')); }

export async function injectG3(page, plan, opts = {}) {
  if (!usesG3(plan)) return false;
  const esbuild = await import('esbuild');
  const out = await esbuild.build({ entryPoints: [resolve(root, 'renderer/g3.js')], bundle: true, format: 'iife', write: false, minify: true, logLevel: 'silent' });
  await page.addScriptTag({ content: out.outputFiles[0].text });
  await page.evaluate(o => { window.HW.g3.dry = !!o.dry; }, opts);
  return true;
}
