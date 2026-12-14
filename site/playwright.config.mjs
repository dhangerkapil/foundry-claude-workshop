import { defineConfig, devices } from '@playwright/test';

const PORT = 4321;
export default defineConfig({
  testDir: './tests/e2e',
  timeout: 60_000,
  reporter: [['list']],
  // CI installs Playwright's Chromium; locally the installed Edge is used
  // unless PW_CHANNEL names another channel.
  use: {
    baseURL: `http://localhost:${PORT}/foundry-claude-workshop/`,
    channel: process.env.PW_CHANNEL || (process.env.CI ? undefined : 'msedge'),
  },
  projects: [
    { name: 'desktop', use: { ...devices['Desktop Chrome'], viewport: { width: 1366, height: 900 } } },
    { name: 'mobile', use: { ...devices['Pixel 7'] } },
  ],
  webServer: {
    command: `npx astro preview --port ${PORT}`,
    url: `http://localhost:${PORT}/foundry-claude-workshop/`,
    reuseExistingServer: !process.env.CI,
    timeout: 60_000,
  },
});
