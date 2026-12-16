import { defineConfig } from "@playwright/test";

const DB = process.env.E2E_DATABASE_URL || "sqlite:////tmp/rentmate-e2e.sqlite3";

export default defineConfig({
  testDir: "./e2e",
  timeout: 45000,
  workers: 1,
  retries: process.env.CI ? 1 : 0,
  reporter: [["list"]],
  use: { baseURL: "http://127.0.0.1:5173", trace: "retain-on-failure" },
  webServer: [
    {
      command:
        "python -m flask db upgrade && python -m flask seed-data && python -m flask run --host 127.0.0.1 --port 5000",
      cwd: "..",
      url: "http://127.0.0.1:5000/health",
      reuseExistingServer: !process.env.CI,
      timeout: 60000,
      env: { DATABASE_URL: DB, FLASK_APP: "backend.app:create_app" },
    },
    {
      command: "npx vite --host 127.0.0.1 --port 5173",
      url: "http://127.0.0.1:5173",
      reuseExistingServer: !process.env.CI,
      timeout: 60000,
    },
  ],
});
