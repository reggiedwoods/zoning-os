import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";
import security from "./security-headers.json" with { type: "json" };

// The dev server injects its React-refresh preamble and CSS modules as inline tags.
// A nonce permits exactly those; 'unsafe-inline' is never used. Builds get the exact CSP.
const DEV_NONCE = "zoning-os-dev";
const DEV_CSP = security.csp
  .replace("script-src 'self'", `script-src 'self' 'nonce-${DEV_NONCE}'`)
  .replace("style-src 'self'", `style-src 'self' 'nonce-${DEV_NONCE}'`);

const headers = (csp: string) => ({
  "Content-Security-Policy": csp,
  ...security.headers,
});

const proxy = {
  "/api": { target: process.env.API_PROXY_TARGET ?? "http://localhost:4000" },
};

export default defineConfig(({ command }) => ({
  plugins: [react()],
  html: command === "serve" ? { cspNonce: DEV_NONCE } : {},
  server: {
    host: "0.0.0.0",
    port: 3001,
    strictPort: true,
    allowedHosts: ["localhost", "web"],
    headers: headers(DEV_CSP),
    proxy,
  },
  preview: {
    host: "0.0.0.0",
    port: 3001,
    strictPort: true,
    allowedHosts: ["localhost", "web"],
    headers: headers(security.csp),
    proxy,
  },
  test: {
    globals: true,
    environment: "jsdom",
    setupFiles: "./src/test/setup.ts",
    restoreMocks: true,
    css: { modules: { classNameStrategy: "non-scoped" } },
    coverage: {
      provider: "v8",
      include: ["src/**/*.{ts,tsx}"],
      exclude: [
        "src/main.tsx",
        "src/mocks/browser.ts",
        "src/test/**",
        "src/**/*.test.*",
        "src/api/schema.d.ts",
      ],
      reporter: ["text-summary", "html"],
      thresholds: { lines: 70, branches: 70 },
    },
  },
}));
