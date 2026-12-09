// Run against a new, loopback-only demo desk.
const { chromium } = require("playwright");
const fs = require("node:fs");
const path = require("node:path");

(async () => {
  const out = path.resolve("factory/reports/browser");
  fs.mkdirSync(out, { recursive: true });
  const browser = await chromium.launch({ executablePath: "/usr/bin/chromium" });
  try {
    const page = await browser.newPage({ viewport: { width: 1024, height: 900 } });
    await page.goto(process.env.FACTORY_DESK_URL || "http://127.0.0.1:3027/");
    await page.getByLabel("Series").fill("naruto-bell");
    await page.locator("textarea").fill("What if Naruto rang an alarm that only the birds could hear?");
    await page.getByRole("button", { name: "Save premise" }).click();
    await page.locator("textarea").fill(fs.readFileSync("factory/examples/direction.json", "utf8"));
    await page.screenshot({ path: path.join(out, "direction.png") });
    await page.getByRole("button", { name: "Approve direction" }).click();
    await page.locator("textarea").fill(fs.readFileSync("factory/examples/answers.json", "utf8"));
    await page.getByRole("button", { name: "Generate draft" }).click({timeout:120000});
    await page.getByRole("button", { name: "Approve review" }).waitFor({timeout:120000});
    await page.locator('img[src="/media/s1.jpg"]').scrollIntoViewIfNeeded();
    await page.screenshot({ path: path.join(out,"review.png") });
    await page.getByRole("button", { name: "Approve review" }).click({timeout:120000});
    await page.getByText("approved · Manual provider · $0").waitFor({timeout:120000});
    await page.screenshot({ path: path.join(out, "approved.png") });
    const exported = await page.request.get(new URL("/export.zip", page.url()).href);
    if (!exported.ok() || (await exported.body()).readUInt16LE(0) !== 0x4b50) throw new Error("ZIP export failed");
    console.log("Both browser gates and approved ZIP download passed");
  } finally { await browser.close(); }
})().catch(err => { console.error(err); process.exitCode = 1; });
