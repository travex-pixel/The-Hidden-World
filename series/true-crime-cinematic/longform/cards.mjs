// Screenshots each HTML card to a PNG with a transparent background.
// usage: node cards.mjs <dir with *.html>   (a card's size comes from its <body data-w data-h>)
import { chromium } from 'playwright';
import fs from 'fs';
import path from 'path';
const dir = process.argv[2];
const browser = await chromium.launch();
for (const f of fs.readdirSync(dir).filter(f => f.endsWith('.html')).sort()) {
  const html = fs.readFileSync(path.join(dir, f), 'utf8');
  const w = +(html.match(/data-w="(\d+)"/) || [0, 1920])[1], h = +(html.match(/data-h="(\d+)"/) || [0, 1080])[1];
  const page = await browser.newPage({ viewport: { width: w, height: h }, deviceScaleFactor: 1 });
  await page.goto('file://' + path.resolve(dir, f));
  await page.evaluate(() => document.fonts.ready);
  await page.screenshot({ path: path.join(dir, f.replace(/\.html$/, '.png')), omitBackground: true });
  await page.close();
}
await browser.close();
