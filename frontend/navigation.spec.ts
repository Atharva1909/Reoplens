import { test, expect } from "@playwright/test";
import { resolve } from "node:path";
test("live sample repository", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto("/");
  await page.getByRole("button", { name: "Import repository" }).click();
  await page.locator("input").fill(resolve("../examples/sample-repository"));
  const click = async (name: string) =>
    page.getByRole("button", { name, exact: true }).click();
  await click("Analyze repository");
  await expect(page.getByText("Indexed files")).toBeVisible({ timeout: 90000 });
  await click("Source explorer");
  await page.locator("summary").filter({ hasText: "auth/" }).click();
  await click("src/auth/service.py");
  await expect(page.locator("pre")).toContainText("def login_user");
  await click("Explore connections");
  await expect(page.locator(".react-flow__node").first()).toBeVisible();
  await click("Investigate error");
  await page
    .locator("textarea")
    .fill('File "src/auth/service.py", line 15, in login_user');
  await click("Find likely locations");
  await expect(page.getByText("#1 · Stack frame")).toBeVisible({
    timeout: 30000,
  });
  await click("Ask RepoLens");
  await page.locator("textarea").fill("Where is login_user defined?");
  await page.locator("form button").click();
  await expect(page.locator(".answer").first()).toContainText("service.py", {
    timeout: 130000,
  });
  expect(errors).toEqual([]);
});
