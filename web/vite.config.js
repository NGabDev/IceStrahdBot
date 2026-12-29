import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  build: { rollupOptions: { input: ["index.html", "mesa.html", "owlbear/index.html"] } }, // regras (pública), Mesa do Mestre e a janelinha do Owlbear
  // no PC, as páginas conversam com testes/extras/nuvem_local.py
  server: { proxy: { "/api": "http://127.0.0.1:47316" } },
});
