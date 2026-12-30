#!/usr/bin/env node
// LG UI guard: the board has ONE visual source (assets/lg-style.css) and only its own controls.
// Fails (exit 1) on anything that bypasses them. Run: node scripts/lint-ui.mjs   (add to npm "lint:ui")
import { readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";

const ROOT = process.cwd();
const A = join(ROOT, "public-v2", "assets");
const errors = [];
const rel = (f) => f.replace(ROOT + "/", "");
const lines = (txt) => txt.split("\n");

// 1) colours only in lg-style.css
for (const f of readdirSync(A).filter((n) => n.endsWith(".css") && n !== "lg-style.css")) {
  const p = join(A, f);
  const txt = readFileSync(p, "utf8").replace(/\/\*[\s\S]*?\*\//g, (m) => m.replace(/[^\n]/g, " "));
  lines(txt).forEach((l, i) => {
    if (/#[0-9a-fA-F]{3,8}\b|rgba?\(/.test(l)) errors.push(`${rel(p)}:${i + 1}  raw colour → use a --lg-* token`);
  });
}

// 2) JS: no native dialogs, no title tooltips, no raw colours
const JS = ["app.js", "notices.js", "feel.js"].map((n) => join(A, n));
for (const p of JS) {
  let txt; try { txt = readFileSync(p, "utf8"); } catch { continue; }
  lines(txt).forEach((l, i) => {
    const at = `${rel(p)}:${i + 1}`;
    if (/(^|[^.\w])(confirm|alert|prompt)\s*\(/.test(l)) errors.push(`${at}  native dialog → await LG.confirm({...}) / toast()`);
    if (/\stitle=\\?["'`]/.test(l) || /\.title\s*=(?!=)/.test(l) && !/document\.title/.test(l)) errors.push(`${at}  title tooltip → data-tip (or drop if the text is visible)`);
    if (/#[0-9a-fA-F]{6}\b/.test(l) && !/lg-lint-ok/.test(l)) errors.push(`${at}  raw colour in JS → var(--lg-…) or person.color from data (mark data defaults with // lg-lint-ok)`);
    if (/data-lg-native/.test(l) && !/lg-lint-ok/.test(l)) errors.push(`${at}  data-lg-native opts out of LG controls — justify with // lg-lint-ok`);
  });
}

if (errors.length) {
  console.error(`LG UI guard: ${errors.length} problem(s)\n` + errors.join("\n"));
  process.exit(1);
}
console.log("LG UI guard: OK — one visual source, own controls only.");
