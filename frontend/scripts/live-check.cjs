const { chromium } = require("playwright");

const URL = process.env.CHECK_URL || "http://localhost:5174/";

async function shot(page, name) {
  await page.screenshot({ path: `/tmp/${name}.png` });
  console.log(`saved /tmp/${name}.png`);
}

async function main() {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  await page.goto(URL, { waitUntil: "domcontentloaded" });
  await page.waitForFunction(() => Boolean(window.__agentopolisScene), { timeout: 20000 });
  await page.waitForTimeout(3500);

  const canvas = await page.$("canvas");
  const box = await canvas.boundingBox();
  await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2);

  await shot(page, "live-a-normal");

  // focus an agent and open its panel (nickname/avatar/panel checks)
  const agents = await page.evaluate(() => window.__agentopolisScene?.agentScreenPositions() ?? []);
  console.log("agents:", JSON.stringify(agents.slice(0, 6)));
  if (agents[0]) {
    await page.evaluate((id) => window.__agentopolisScene?.focusAgent(id), agents[0].id);
    await page.waitForTimeout(1200);
    const pos = await page.evaluate(
      (id) => window.__agentopolisScene?.agentScreenPositions().find((a) => a.id === id) ?? null,
      agents[0].id
    );
    if (pos && pos.x >= 0 && pos.y >= 0) {
      await page.mouse.click(box.x + pos.x, box.y + pos.y);
      await page.waitForTimeout(800);
    }
    await shot(page, "live-b-selected");
  }

  // zoom out to 0.5 (bald-spot check)
  for (let i = 0; i < 25; i++) await page.mouse.wheel(0, 400);
  await page.waitForTimeout(1200);
  await shot(page, "live-c-zoomout");

  // zoom in to 3 (name/bubble scaling check)
  for (let i = 0; i < 55; i++) await page.mouse.wheel(0, -400);
  await page.waitForTimeout(1200);
  await shot(page, "live-d-zoomin");

  // back to normal
  for (let i = 0; i < 30; i++) await page.mouse.wheel(0, 300);
  await page.waitForTimeout(800);
  await shot(page, "live-e-normal2");

  await browser.close();
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
