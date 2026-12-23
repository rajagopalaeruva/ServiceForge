/// <reference types="vite/client" />

interface ImportMetaEnv {
  readonly VITE_API_BASE_URL?: string; // default http://localhost:8080/api
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
