import { chromium } from "playwright";
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { randomUUID } from "node:crypto";
const server = spawn(
  ".venv/bin/python",
  [
    "-c",
    `
import tempfile,uvicorn,accounts,dashboard
from pathlib import Path
with tempfile.TemporaryDirectory() as tmp:
    accounts.DB=Path(tmp)/"accounts.db"
    dashboard.b.CONFIG=Path(tmp)/"none"
    dashboard.jobs={}
    uvicorn.run(dashboard.app,host="127.0.0.1",port=0,access_log=False)
`,
  ],
  { cwd: "..", stdio: ["ignore", "ignore", "pipe"] },
);
const url = await new Promise((resolve, reject) => {
  server.stderr.on("data", (chunk) => {
    const match = chunk.toString().match(/http:\/\/127\.0\.0\.1:\d+/);
    if (match) resolve(match[0]);
  });
  server.on("exit", () => reject(Error("Test server stopped")));
});
const browser = await chromium.launch({ channel: "chrome", headless: true });
try {
  const p = await browser.newPage({ viewport: { width: 1440, height: 940 } });
  p.on("pageerror", (e) => console.error(e));
  p.setDefaultTimeout(5000);
  await p.goto(url);
  const pass = randomUUID();
  async function credentials(page, email, name) {
    if (name) await page.getByLabel("Your name").fill(name);
    await page.getByLabel("Email", { exact: true }).fill(email);
    await page.getByLabel("Password", { exact: true }).fill(pass);
  }
  await credentials(p, "admin@example.org", "Test Admin");
  await p.getByText("Create admin account").click();
  await p.getByText("Manage team", { exact: true }).click();
  await p.getByLabel("Invite by email").fill("officer@example.org");
  await p.getByText("Create code").click();
  const code = await p.locator(".invite code").innerText();
  const other = await browser.newPage();
  other.setDefaultTimeout(5000);
  await other.goto(url);
  await other.getByText("Have an invitation?", { exact: false }).click();
  await credentials(other, "officer@example.org", "Test Officer");
  await other.getByLabel("Invitation code").fill(code);
  await other.getByText("Join workspace").click();
  await other.locator(".profile").waitFor();
  assert.equal(await other.getByText("Manage team").count(), 0);
  await other.locator(".profile").click();
  await other.getByText("Sign out").click();
  await other.getByText("Welcome back").waitFor();
  await credentials(other, "officer@example.org");
  await other.getByRole("button", { name: "Sign in", exact: true }).click();
  await other.locator(".profile").waitFor();
  await other.close();
  await p.keyboard.press("Escape");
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
  await p.locator(".lib").filter({ hasText: "Check current weather" }).click();
  await p.getByText("Fill example").click();
  assert.match(
    await p.getByLabel("Partner prompt").inputValue(),
    /San Francisco/,
  );
  await p.keyboard.press("Escape");
  await p.locator(".lib").filter({ hasText: "Tag, summarize" }).first().click();
  await p.getByText("Try example").click();
  await p
    .locator("pre")
    .filter({ hasText: "Fictional demo" })
    .waitFor({ timeout: 4000 });
  console.log("Passed");
} finally {
  await browser.close();
  server.kill("SIGINT");
}
