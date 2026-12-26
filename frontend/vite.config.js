import { defineConfig } from "vite";
import vue from "@vitejs/plugin-vue";

// Python serves the compiled app and API from the same loopback address.
export default defineConfig({
  plugins: [vue()],
  build: {
    outDir: "../app/web/dist",
    emptyOutDir: true,
    rollupOptions: {
      output: {
        entryFileNames: "dashboard.js",
        assetFileNames: "style[extname]",
      },
    },
  },
});
