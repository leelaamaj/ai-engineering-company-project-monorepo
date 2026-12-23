import { readFileSync, writeFileSync } from "node:fs";
import { brotliCompressSync } from "node:zlib";

// Keep the original files for clients without Brotli support.
for (const file of [
  "index.html",
  "application.html",
  "styles.css",
  "i18n.js",
  "validation.js",
]) {
  writeFileSync(file + ".br", brotliCompressSync(readFileSync(file)));
}
