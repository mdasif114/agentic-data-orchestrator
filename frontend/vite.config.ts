import { defineConfig } from "vitest/config";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: { host: "127.0.0.1", port: 3000, strictPort: true, proxy: { "/api": { target: process.env.AGENT_API_URL ?? "http://127.0.0.1:8010", timeout: 110000, proxyTimeout: 110000 } } },
  preview: { host: "127.0.0.1", port: 3000, strictPort: true },
  test: { environment: "jsdom", setupFiles: ["./src/test/setup.ts"] },
});
