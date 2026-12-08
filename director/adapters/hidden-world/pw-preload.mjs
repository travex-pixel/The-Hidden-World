// Loaded via NODE_OPTIONS=--import only when DIRECTOR_CHROMIUM_PATH is set.
// Points the engine's unmodified render.mjs at a pre-installed Chromium when
// the pinned Playwright's own browser build is not present (cloud sessions).
import { chromium } from 'playwright';
const exe = process.env.DIRECTOR_CHROMIUM_PATH;
if (exe) {
  const launch = chromium.launch.bind(chromium);
  chromium.launch = (opts = {}) => launch({ ...opts, executablePath: exe, args: [...(opts.args || []), '--no-sandbox'] });
}
