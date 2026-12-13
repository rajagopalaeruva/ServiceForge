/**
 * Base URL of the REST API. Set VITE_API_BASE_URL to change it (for example in a .env.local file).
 * The default is the backend's normal dev port (8080), same as the former Angular app. End-to-end runs set 18080.
 */
export const apiBaseUrl: string =
  import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8080/api';