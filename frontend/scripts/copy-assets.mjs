// Copies the used font files (SIL OFL 1.1) and the logo next to the built panel.
import { copyFileSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";

const out = "../custom_components/zephyr/frontend/fonts";
const files = [
  ["@fontsource/inter", "inter-latin-400-normal.woff2"],
  ["@fontsource/inter", "inter-latin-600-normal.woff2"],
  ["@fontsource/inter", "inter-latin-700-normal.woff2"],
  ["@fontsource/space-grotesk", "space-grotesk-latin-700-normal.woff2"],
];
mkdirSync(out, { recursive: true });
for (const [pkg, file] of files) copyFileSync(`node_modules/${pkg}/files/${file}`, `${out}/${file}`);
const licence = (pkg) => readFileSync(`node_modules/${pkg}/LICENSE`, "utf8");
writeFileSync(
  `${out}/LICENSE.txt`,
  `Inter\n=====\n${licence("@fontsource/inter")}\n\nSpace Grotesk\n=============\n${licence("@fontsource/space-grotesk")}\n`,
);
copyFileSync("../custom_components/zephyr/brand/icon.png", "../custom_components/zephyr/frontend/logo.png");
// House picture on the screen Stroom (an illustration, not a real house).
// house.webp: the old house; house-3/house-2: the default and alternative house (scripts/house_build.py).
for (const f of ["house.webp", "house-3.webp", "house-2.webp"]) copyFileSync(`assets/${f}`, `../custom_components/zephyr/frontend/${f}`);
// The small loader of the dashboard cards (hand written, loaded on every page by panel.py).
copyFileSync("static/zephyr-cards.js", "../custom_components/zephyr/frontend/zephyr-cards.js");
console.log(`assets: ${files.length} fonts, the logo and the house pictures`);
