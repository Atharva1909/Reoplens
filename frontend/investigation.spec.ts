import { test, expect } from "@playwright/test";
import { execFileSync } from "node:child_process";
import { mkdtempSync, mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { tmpdir } from "node:os";

test("investigate one snapshot across graph, Git and trace views", async ({
  page,
}) => {
  const root = mkdtempSync(join(tmpdir(), "repolens-history-"));
  const git = (...args: string[]) =>
    execFileSync(
      "git",
      [
        "-c",
        "user.name=Fixture Author",
        "-c",
        "user.email=fixture@example.invalid",
        "-c",
        "commit.gpgsign=false",
        ...args,
      ],
      { cwd: root },
    );
  git("init");
  mkdirSync(join(root, "Backend"));
  writeFileSync(
    join(root, "Backend", "helper.py"),
    "def read_value(n): return n\n",
  );
  git("add", "Backend/helper.py");
  const file = join(root, "Backend", "main.py");
  for (const n of [1, 2]) {
    writeFileSync(
      file,
      "def submit():\n    return read_value(" +
        n +
        ")\nfrom helper import read_value\n",
    );
    git("add", "Backend/main.py");
    git("commit", "-m", "Iteration " + n);
  }
  await page.goto("/");
  const click = (name: string) =>
    page.getByRole("button", { name, exact: true }).click();
  await page.getByRole("button", { name: "Import repository" }).click();
  await page.locator("input").fill(root);
  await click("Analyze repository");
  await expect(page.getByText("Indexed files")).toBeVisible({ timeout: 90000 });
  await page.reload();
  await click("Knowledge graph");
  await click("All files");
  await expect(page.locator(".react-flow__node")).toHaveCount(2);
  await page
    .locator(".react-flow__node")
    .filter({ hasText: "main.py" })
    .click();
  await expect(
    page.locator(".react-flow__node").filter({ hasText: "submit" }),
  ).toBeVisible();
  await page.locator(".react-flow__node").filter({ hasText: "submit" }).click();
  await expect(
    page.locator(".react-flow__node").filter({ hasText: "read_value" }),
  ).toBeVisible();
  await click("Back");
  await click("Back");
  await expect(page.getByLabel("Explore file")).toBeVisible();
  await click("Files");
  await expect(page.locator(".react-flow__edge-path").first()).toBeVisible();
  await page
    .locator(".react-flow__node")
    .filter({ hasText: "main.py" })
    .click();
  await click("Functions & classes");
  await expect(
    page.locator(".react-flow__node").filter({ hasText: "read_value" }),
  ).toBeVisible();
  await page
    .locator(".react-flow__node")
    .filter({ hasText: "read_value" })
    .click();
  await expect(
    page.locator(".react-flow__node").filter({ hasText: "Used by" }),
  ).toContainText("submit");
  await click("Back");
  await click("Open source");
  await expect(page.locator("pre")).toContainText("def submit");
  await click("Git history");
  await expect(page.locator("article section")).toHaveCount(2);
  await click("Investigate error");
  await page.locator("textarea").fill('File "main.py", line 2, in submit');
  await click("Find likely locations");
  const result = page.locator("article section").nth(1);
  await expect(result).toContainText("Line last changed in", {
    timeout: 30000,
  });
  await expect(result).toContainText("Fixture Author");
  await result.locator("button").click();
  await expect(page.locator(".highlight b")).toHaveText("2");
});
