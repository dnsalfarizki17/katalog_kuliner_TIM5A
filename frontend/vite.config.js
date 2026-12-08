import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

const backend = process.env.VITE_BACKEND || "http://127.0.0.1:8000";
const proxy = {
  "/api": { target: backend, changeOrigin: true },
  "/uploads": { target: backend, changeOrigin: true },
};

export default defineConfig({
  plugins: [react()],
  server: {
    host: true,
    port: 5173,
    allowedHosts: true,
    proxy,
  },
  preview: {
    host: true,
    port: 5173,
    allowedHosts: true,
    proxy,
  },
});
