import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// Forwards API calls to the FastAPI backend started with `uvicorn app.main:app`.
const apiTarget = "http://127.0.0.1:8000";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: { "/devices": apiTarget },
  },
  preview: {
    proxy: { "/devices": apiTarget },
  },
});
