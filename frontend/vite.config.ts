import { defineConfig } from "vite";
export default defineConfig({
  server: {
    host: "localhost",
    port: 8080,
    strictPort: true,
    proxy: {
      "/api": "http://127.0.0.1:8000",
      "/ws": { target: "ws://127.0.0.1:8000", ws: true },
    },
  },
  test: { include: ["src/**/*.test.ts"] },
});
