import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  build: { rollupOptions: { input: ["index.html", "mesa.html"] } }, // regras (pública) e Mesa do Mestre
  // no PC, as páginas conversam com testes/extras/nuvem_local.py
  server: { proxy: { "/api": "http://127.0.0.1:47316" } },
});
