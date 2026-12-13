import { apiBaseUrl } from '../config';

/** Thrown for a non-2xx answer. `body` is the parsed ApiError body when there is one. */
export class ApiRequestError extends Error {
  readonly status: number;
  readonly body: { message?: string } | null;

  constructor(status: number, body: { message?: string } | null) {
    super(body?.message ?? `HTTP ${status}`);
    this.status = status;
    this.body = body;
  }
}

export async function request<T>(method: 'GET' | 'POST', path: string, body?: unknown): Promise<T> {
  const init: RequestInit = { method };
  if (body !== undefined) {
    init.headers = { 'Content-Type': 'application/json' };
    init.body = JSON.stringify(body);
  }
  // A network failure rejects with a TypeError and carries no body, like Angular's HttpErrorResponse.
  const response = await fetch(`${apiBaseUrl}${path}`, init);
  if (!response.ok) {
    let parsed: { message?: string } | null = null;
    try {
      parsed = (await response.json()) as { message?: string };
    } catch {
      parsed = null;
    }
    throw new ApiRequestError(response.status, parsed);
  }
  return (await response.json()) as T;
}

/** The server's ApiError `message` when present, otherwise the fallback text. */
export function errorMessageOf(err: unknown, fallback: string): string {
  return (err instanceof ApiRequestError && err.body?.message) || fallback;
}