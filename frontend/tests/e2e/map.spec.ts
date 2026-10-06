import { expect, test } from "@playwright/test";

declare global {
  interface Window {
    __agentopolisScene?: {
      agentScreenPositions: () => { id: string; x: number; y: number }[];
      focusAgent: (agentId: string) => void;
      selectedIndex: string | null;
    };
  }
}

test.beforeEach(async ({ page }) => {
  await page.goto("/");
  await page.waitForFunction(() => Boolean(window.__agentopolisScene));
  await page.waitForTimeout(2000);
});

test("map renders the world with agents and UI shell", async ({ page }) => {
  await expect(page.getByRole("heading", { name: "AGENTOPOLIS" })).toBeVisible();
  await expect(page.getByText("ONLINE")).toBeVisible();
  await expect(page.locator("canvas")).toBeVisible();
  await expect(page.getByText("ВЫБЕРИТЕ АГЕНТА")).toBeVisible();
  await expect(page.getByText("БИОМЫ")).toBeVisible();

  await expect(page.getByText(/АГЕНТОВ:\s*5/)).toBeVisible();
  await expect(page.getByText(/ОБЪЕКТОВ:\s*1[0-9]/)).toBeVisible();
});

test("clicking an agent opens its panel", async ({ page }) => {
  const canvas = await page.locator("canvas").boundingBox();
  expect(canvas).not.toBeNull();
  if (!canvas) return;

  let agents = await page.evaluate(() => window.__agentopolisScene?.agentScreenPositions() ?? []);
  let visible = agents.filter(
    (a) => a.x > 40 && a.x < canvas.width - 40 && a.y > 40 && a.y < canvas.height - 40
  );

  if (visible.length === 0 && agents[0]) {
    await page.evaluate((id) => window.__agentopolisScene?.focusAgent(id), agents[0].id);
    await page.waitForTimeout(500);
    agents = await page.evaluate(() => window.__agentopolisScene?.agentScreenPositions() ?? []);
    visible = agents.filter(
      (a) => a.x > 40 && a.x < canvas.width - 40 && a.y > 40 && a.y < canvas.height - 40
    );
  }
  test.skip(visible.length === 0, "no agent is inside the viewport");

  await page.mouse.click(canvas.x + visible[0].x, canvas.y + visible[0].y);

  await expect(page.getByText("ХАРАКТЕРИСТИКИ")).toBeVisible();
  await expect(page.getByText("ЗДОРОВЬЕ")).toBeVisible();
  await expect(page.getByText("ТЕКУЩАЯ ЦЕЛЬ")).toBeVisible();

  const selected = await page.evaluate(() => window.__agentopolisScene?.selectedIndex ?? null);
  expect(selected).toBe(visible[0].id);
});

test("injecting a command adds an event card", async ({ page }) => {
  const counter = page.getByText(/СОБЫТИЙ:\s*\d+/);
  const before = Number((await counter.innerText()).replace(/\D+/g, ""));

  const input = page.locator(".chat-input input");
  await input.click();
  await input.fill("В городе сильный дождь");
  await input.press("Enter");

  await expect(page.locator(".event-card").first()).toContainText("В городе сильный дождь");
  await expect
    .poll(async () => Number((await counter.innerText()).replace(/\D+/g, "")))
    .toBe(before + 1);
});
