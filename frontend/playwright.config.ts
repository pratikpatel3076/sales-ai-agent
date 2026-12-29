import { defineConfig } from "@playwright/test";

const url = "http://127.0.0.1:3100";

export default defineConfig({
  testDir: "e2e",
  forbidOnly: Boolean(process.env.CI),
  use: { baseURL: url },
  webServer: {
    // Tests the last build, so run "npm run build" first
    command: "npm run start -- -p 3100",
    url: `${url}/login`,
    // Nothing listens on this port, so the UI really can't reach a backend unless a test fakes one
    env: { CORE_API_URL: "http://127.0.0.1:9", AI_API_URL: "http://127.0.0.1:9" },
  },
});
