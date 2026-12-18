import { defineConfig } from "@playwright/test";
const port = "18765";
export default defineConfig({
  testDir: "./tests",
  testMatch: "**/*.spec.ts",
  workers: 1,
  use: {
    channel: "chrome",
    baseURL: "http://127.0.0.1:" + port,
    viewport: { width: 1366, height: 768 },
  },
  webServer: {
    command: ".venv\\Scripts\\python.exe -m infra.server",
    port: Number(port),
    env: {
      INFRA_DB: ".local/e2e-" + Date.now() + ".sqlite",
      INFRA_PORT: port,
      INFRA_NO_BROWSER: "1",
    },
  },
});
