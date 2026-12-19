import { defineConfig } from '@playwright/test';

// E2E smoke tests for the React UI. The webServer reuses an already-running
// vite dev server on port 5199 when present (`make dev` or manual).
export default defineConfig({
  testDir: './e2e',
  fullyParallel: false,
  use: {
    baseURL: 'http://localhost:5199',
    viewport: { width: 1440, height: 900 },
  },
  webServer: {
    command: 'npx vite --port 5199 --strictPort',
    url: 'http://localhost:5199',
    reuseExistingServer: true,
    timeout: 60_000,
  },
});
