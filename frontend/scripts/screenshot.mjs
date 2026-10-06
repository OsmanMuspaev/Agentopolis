import { chromium } from "@playwright/test";

const url = process.argv[2] || "http://localhost:5173";
const out = process.argv[3] || "/tmp/agentopolis.png";
const waitMs = Number(process.argv[4] || 5000);

const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1600, height: 950 } });

const logs = [];
page.on("console", (msg) => logs.push(`[${msg.type()}] ${msg.text()}`));
page.on("pageerror", (err) => logs.push(`[pageerror] ${err.message}`));
page.on("requestfailed", (req) =>
  logs.push(`[requestfailed] ${req.url()} ${req.failure()?.errorText}`)
);
page.on("response", (res) => {
  if (res.status() >= 400) logs.push(`[http ${res.status()}] ${res.url()}`);
});

await page.goto(url, { waitUntil: "networkidle" }).catch(() => {});
await page.waitForTimeout(waitMs);
await page.screenshot({ path: out });

console.log(logs.slice(0, 60).join("\n") || "(no console output)");
console.log(`saved: ${out}`);

await browser.close();
