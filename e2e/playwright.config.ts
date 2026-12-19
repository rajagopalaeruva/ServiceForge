import { defineConfig } from '@playwright/test';
import * as path from 'path';

// Windows/PowerShell only (the backend restart uses Get-NetTCPConnection).
// FRONTEND=react (default, the app in ../frontend). FRONTEND=angular is only for a base-tag worktree and
// needs ANGULAR_DIR = that Angular frontend folder. The assessment (section 7) calls the switch E2E_APP;
// this suite keeps FRONTEND/ANGULAR_DIR.
const frontend = process.env.FRONTEND ?? 'react';
const backendJar =
  process.env.BACKEND_JAR ?? path.resolve(__dirname, '../backend/target/serviceforge-backend-0.1.0.jar');

const frontendServer =
  frontend === 'react'
    ? {
        // The React default API base is http://localhost:8080/api (parity with Angular). The e2e backend
        // runs on 18080 only, so the dev server gets the override. Never let the suite reach 8080.
        command: 'npm run dev',
        env: { ...(process.env as Record<string, string>), VITE_API_BASE_URL: 'http://localhost:18080/api' },
        cwd: path.resolve(__dirname, '../frontend'),
        url: 'http://localhost:4200',
        reuseExistingServer: false,
        timeout: 180_000,
      }
    : {
        command: 'npx ng serve --port 4200',
        cwd: process.env.ANGULAR_DIR,
        url: 'http://localhost:4200',
        reuseExistingServer: false,
        timeout: 240_000,
      };

if (frontend === 'angular' && !process.env.ANGULAR_DIR) {
  throw new Error('ANGULAR_DIR must point to the Angular frontend folder when FRONTEND=angular');
}

export default defineConfig({
  testDir: '.',
  testMatch: '*.spec.ts',
  workers: 1,
  fullyParallel: false,
  retries: 0,
  reporter: [['list']],
  timeout: 30_000,
  globalTeardown: './support/global-teardown.ts',
  use: {
    baseURL: 'http://localhost:4200',
  },
  webServer: [
    {
      // Backend on 18080 only, never 8080. Each spec file restarts it (see support/backend.ts).
      command: `java -jar "${backendJar}" --server.port=18080`,
      cwd: __dirname,
      url: 'http://localhost:18080/api/technicians',
      reuseExistingServer: false,
      timeout: 120_000,
    },
    frontendServer,
  ],
});
