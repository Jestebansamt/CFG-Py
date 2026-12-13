import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    // En desarrollo, la API corre aparte: python -m cfgpy serve
    proxy: { "/analyze": "http://127.0.0.1:8000" },
    // Los ejemplos se leen de examples/, que está fuera de frontend/.
    fs: { allow: [".."] },
  },
  build: {
    // Monaco y ELK son grandes, pero se sirven desde este mismo equipo.
    chunkSizeWarningLimit: 6000,
    rolldownOptions: {
      onwarn(aviso, avisar) {
        // React Flow trae una directiva para el compilador de React, que aquí no se usa.
        if (aviso.code === "MODULE_LEVEL_DIRECTIVE" && aviso.message.includes("node_modules")) return;
        avisar(aviso);
      },
    },
  },
});
