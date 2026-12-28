import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  // no PC, a página conversa com testes/extras/nuvem_local.py
  server: { proxy: { "/api": "http://127.0.0.1:47316" } },
});
