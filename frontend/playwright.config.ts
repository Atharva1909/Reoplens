import { defineConfig } from "@playwright/test";
import { mkdtempSync } from "node:fs";
import { join } from "node:path";
import { tmpdir } from "node:os";
const root = mkdtempSync(join(tmpdir(), "repolens-ui-"));
export default defineConfig({
  testDir: ".",
  workers: 1,
  timeout: 240000,
  use: { channel: "chrome", baseURL: "http://127.0.0.1:5196" },
  webServer: [
    {
      command:
        (process.platform === "win32"
          ? "..\\env\\Scripts\\python.exe"
          : "../env/bin/python") +
        " -m uvicorn app.main:app --host 127.0.0.1 --port 8196",
      cwd: "../backend",
      url: "http://127.0.0.1:8196/api/health",
      env: {
        DATABASE_URL: join(root, "test.db"),
        VECTOR_DB_PATH: join(root, "vectors"),
        REPO_STORAGE_PATH: join(root, "repos"),
      },
    },
    {
      command: "npm run dev -- --host 127.0.0.1 --port 5196 --strictPort",
      url: "http://127.0.0.1:5196",
      env: { API_PORT: "8196" },
    },
  ],
});
