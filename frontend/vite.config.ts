import react from "@vitejs/plugin-react";
import { defineConfig, loadEnv } from "vite";

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), "");
  return {
    plugins: [react()],
    server: { port: 5173, proxy: { "/api": env.VITE_PROXY_TARGET || "https://jobfit-ai-pr4n.onrender.com" } },
    build: { rollupOptions: { output: { manualChunks: { charts: ["recharts"], motion: ["framer-motion"] } } } },
  };
});
