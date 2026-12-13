import { execFileSync, spawn } from 'child_process';
import * as fs from 'fs';
import * as os from 'os';
import * as path from 'path';

const PORT = 18080; // never 8080
const JAR =
  process.env.BACKEND_JAR ?? path.resolve(__dirname, '../../backend/target/serviceforge-backend-0.1.0.jar');

export function stopBackendOnPort(): void {
  if (process.platform !== 'win32') {
    throw new Error('e2e backend restart is Windows/PowerShell only (Get-NetTCPConnection, Stop-Process)');
  }
  execFileSync(
    'powershell',
    [
      '-NoProfile',
      '-Command',
      `Get-NetTCPConnection -State Listen -LocalPort ${PORT} -ErrorAction SilentlyContinue | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force }`,
    ],
    { stdio: 'ignore' },
  );
}

async function up(): Promise<boolean> {
  try {
    const r = await fetch(`http://localhost:${PORT}/api/technicians`);
    return r.ok;
  } catch {
    return false;
  }
}

/** Stops the backend on 18080, starts a fresh one (fresh seed) and waits until it answers. */
export async function restartBackend(): Promise<number> {
  const t0 = Date.now();
  stopBackendOnPort();
  for (let i = 0; i < 100 && (await up()); i++) await new Promise((r) => setTimeout(r, 100));
  const log = fs.openSync(path.join(os.tmpdir(), 'sf-e2e-backend-restart.log'), 'a');
  const child = spawn('java', ['-jar', JAR, `--server.port=${PORT}`], {
    detached: true,
    stdio: ['ignore', log, log],
    windowsHide: true,
  });
  child.unref();
  for (let i = 0; i < 600; i++) {
    if (await up()) return Date.now() - t0;
    await new Promise((r) => setTimeout(r, 200));
  }
  throw new Error('backend did not come up on 18080 within 120 s');
}
