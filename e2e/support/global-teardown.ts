import { stopBackendOnPort } from './backend';

// Stops any backend this run restarted on 18080 (the webServer only knows its own first process).
export default async function globalTeardown(): Promise<void> {
  stopBackendOnPort();
}
