import { defineConfig } from "vite";

// The dashboard cards (zephyr-prices-card, zephyr-sets-card): one module, loaded on demand
// by zephyr-cards.js. Separate from the panel so a dashboard does not load the whole panel.
export default defineConfig({
  build: {
    outDir: "../custom_components/zephyr/frontend",
    emptyOutDir: false,
    target: "es2022",
    minify: true,
    sourcemap: false,
    lib: {
      entry: "src/cards.ts",
      formats: ["es"],
      fileName: () => "zephyr-cards-impl.js",
    },
  },
});
