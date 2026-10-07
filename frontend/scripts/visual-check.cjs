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
  await page.waitForTimeout(4000);

  const cells = await page.evaluate(() => {
    const s = window.__agentopolisScene;
    const map = s?.mapInfo;
    if (!map) return null;
    const w = map.width;
    const h = map.height;
    const pick = (code) => {
      for (let y = 0; y < h; y++) {
        for (let x = 0; x < w; x++) {
          if (map.tiles[x * h + y] === code) return { x, y };
        }
      }
      return null;
    };
    return { water: pick("w"), forest: pick("f"), city: pick("c") };
  });
  console.log("cells:", JSON.stringify(cells));

  const camTo = async (tx, ty, zoom) => {
    await page.evaluate(
      ([x, y, z]) => {
        const s = window.__agentopolisScene;
        s.cameras.main.setZoom(z);
        s.cameras.main.centerOn(x * 32 + 16, y * 32 + 16);
      },
      [tx, ty, zoom]
    );
  };

  // Water: two frames 1.2s apart (animation drift check)
  if (cells?.water) {
    await camTo(cells.water.x, cells.water.y, 2.5);
    await page.waitForTimeout(700);
    await shot(page, "vis-water-1");
    await page.waitForTimeout(1200);
    await shot(page, "vis-water-2");
  }

  // Forest floor variety
  if (cells?.forest) {
    await camTo(cells.forest.x, cells.forest.y, 2.5);
    await page.waitForTimeout(700);
    await shot(page, "vis-forest");
  }

  // City: lamp glow + sign + sidewalk
  if (cells?.city) {
    await camTo(cells.city.x, cells.city.y, 2.2);
    await page.waitForTimeout(900);
    await shot(page, "vis-city");
  }

  // Tree sway: park on forest, two shots apart
  if (cells?.forest) {
    await camTo(cells.forest.x + 3, cells.forest.y + 3, 3);
    await page.waitForTimeout(700);
    await shot(page, "vis-sway-1");
    await page.waitForTimeout(600);
    await shot(page, "vis-sway-2");
  }

  // Selected agent: ring
  const agents = await page.evaluate(() => window.__agentopolisScene?.agentScreenPositions() ?? []);
  console.log("agents:", JSON.stringify(agents.slice(0, 6)));
  if (agents[0]) {
    await page.evaluate((id) => window.__agentopolisScene?.focusAgent(id), agents[0].id);
    await page.waitForTimeout(1200);
    const pos = await page.evaluate(
      (id) => window.__agentopolisScene?.agentScreenPositions().find((a) => a.id === id) ?? null,
      agents[0].id
    );
    if (pos) {
      const canvas = await page.$("canvas");
      const box = await canvas.boundingBox();
      await page.mouse.click(box.x + pos.x, box.y + pos.y);
      await page.waitForTimeout(900);
    }
    await shot(page, "vis-agent-ring");
  }

  // Overview at 0.6
  await page.evaluate(() => {
    const s = window.__agentopolisScene;
    s.cameras.main.setZoom(0.6);
    s.cameras.main.centerOn(50 * 32, 50 * 32);
  });
  await page.waitForTimeout(900);
  await shot(page, "vis-overview");

  await browser.close();
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
