import { chromium } from "playwright";
import assert from "node:assert/strict";
const browser = await chromium.launch({ channel: "chrome", headless: true });
try {
  const p = await browser.newPage({ viewport: { width: 1440, height: 940 } });
  p.on("pageerror", (e) => console.error(e));
  await p.goto("http://127.0.0.1:8765/", { waitUntil: "networkidle" });
  await p.screenshot({ path: "/tmp/club-desktop.png" });
  await p.setViewportSize({ width: 390, height: 844 });
  await p.screenshot({ path: "/tmp/club-mobile.png" });
  assert(
    await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth),
  );
  await p
    .getByLabel("Plan with Club Ops")
    .fill("Plan a workshop for 45 students with $350");
  await p.getByLabel("Review event").click();
  assert.equal(await p.locator("[name=people]").inputValue(), "45");
  assert.equal(await p.locator("[name=budget]").inputValue(), "350");
  await p.keyboard.press("Escape");
  await p.getByLabel("Toggle sidebar").click();
  await p.getByText("Agent library", { exact: true }).click();
  await p.locator(".lib").first().click();
  await p.getByText("Try example").click();
  await p
    .locator("pre")
    .filter({ hasText: "Fictional demo" })
    .waitFor({ timeout: 4000 });
  console.log("Passed");
} finally {
  await browser.close();
}
