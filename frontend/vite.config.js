import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Vite 8 config. The dev server proxies every request that starts with /api
// to the FastAPI backend (port 8000), so the browser never hits CORS issues.
// In production Nginx does the same job (see nginx.conf).
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true,
      },
    },
  },
  build: {
    outDir: "dist",
    sourcemap: false,
  },
});
