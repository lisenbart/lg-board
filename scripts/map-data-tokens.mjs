#!/usr/bin/env node
/* Map the 75 "--lg-data-<hex>" tokens (old random colours moved into lg-style.css during fix15)
   onto the role tokens of the LG style. One visual language = only role tokens.

   node scripts/map-data-tokens.mjs            → dry run: prints a table (token, hex, → role, where used)
   node scripts/map-data-tokens.mjs --write    → rewrites var(--lg-data-…) in assets/*.css and assets/*.js,
                                                 removes the --lg-data-… definitions from lg-style.css
   --keep=0f766e,ffd54a                         → leave these tokens as they are (true data colours), rename later
*/
import { readFileSync, writeFileSync, readdirSync } from "node:fs";
import { join } from "node:path";

const A = join(process.cwd(), "public-v2", "assets");
const WRITE = process.argv.includes("--write");
const KEEP = new Set((process.argv.find((a) => a.startsWith("--keep=")) || "").replace("--keep=", "").split(",").filter(Boolean).map((s) => s.toLowerCase()));

const styleP = join(A, "lg-style.css");
let style = readFileSync(styleP, "utf8");
const defs = [...style.matchAll(/(--lg-data-([0-9a-fA-F]{6}))\s*:\s*(#[0-9a-fA-F]{6})\s*;/g)].map((m) => ({ tok: m[1], key: m[2].toLowerCase(), hex: m[3] }));

function hsl(hex) {
  const n = parseInt(hex.slice(1), 16), r = (n >> 16) / 255, g = ((n >> 8) & 255) / 255, b = (n & 255) / 255;
  const max = Math.max(r, g, b), min = Math.min(r, g, b), l = (max + min) / 2, d = max - min;
  let h = 0, s = 0;
  if (d) {
    s = d / (1 - Math.abs(2 * l - 1));
    h = max === r ? ((g - b) / d) % 6 : max === g ? (b - r) / d + 2 : (r - g) / d + 4;
    h = (h * 60 + 360) % 360;
  }
  return { h, s, l };
}
// hue family → role tokens [strong, ink(dark text), soft(bg)]
const FAM = {
  red:    ["--lg-red", "--lg-red-ink", "--lg-red-soft"],
  orange: ["--lg-orange", "--lg-orange-ink", "--lg-orange-soft"],
  yellow: ["--lg-yellow", "--lg-orange-ink", "--lg-orange-soft"],
  green:  ["--lg-green", "--lg-green-ink", "--lg-green-soft"],
  blue:   ["--lg-blue", "--lg-blue-ink", "--lg-blue-soft"],
  plum:   ["--lg-plum", "--lg-plum", "--lg-plum-soft"],
  navy:   ["--lg-navy", "--lg-navy", "--lg-navy-soft"],
};
function family(h) {
  if (h >= 335 || h < 15) return "red";
  if (h < 42) return "orange";
  if (h < 65) return "yellow";
  if (h < 175) return "green";
  if (h < 255) return "blue";
  if (h < 290) return "navy";
  return "plum";
}
function role(hex) {
  const { h, s, l } = hsl(hex);
  if (s < 0.14) { // greys
    if (l < 0.25) return "--lg-ink";
    if (l < 0.5) return "--lg-ink-2";
    if (l < 0.7) return "--lg-ink-3";
    if (l < 0.86) return "--lg-line-input";
    if (l < 0.95) return "--lg-fill";
    return "--lg-card";
  }
  const f = family(h);
  if (f === "navy" && s >= 0.35 && l >= 0.3) return "--lg-st-check"; // purple = the Studio-check status family
  if (l < 0.3 && (f === "blue" || f === "navy" || f === "plum") && s < 0.6) return "--lg-navy"; // old dark sidebars / slate
  if (l < 0.3) return s >= 0.5 ? FAM[f][1] : "--lg-ink"; // dark saturated → that family's text colour
  if (s < 0.3 && l < 0.6) return "--lg-ink-2"; // slate text
  if (l >= 0.86) return FAM[f][2]; // soft backgrounds
  if (l < 0.42) return FAM[f][1]; // dark text on soft bg
  return FAM[f][0];
}

const files = readdirSync(A).filter((n) => (n.endsWith(".css") && n !== "lg-style.css") || n.endsWith(".js"));
const texts = Object.fromEntries(files.map((f) => [f, readFileSync(join(A, f), "utf8")]));
const rows = defs.map((d) => {
  const where = [];
  for (const [f, t] of Object.entries(texts)) {
    const re = new RegExp(`([^{}]*)\\{[^}]*var\\(${d.tok}\\b`, "g");
    let m; while ((m = re.exec(t))) where.push(`${f}: ${m[1].trim().replace(/\s+/g, " ").slice(-60)}`);
    if (f.endsWith(".js") && t.includes(d.tok)) where.push(`${f}: (js)`);
  }
  return { ...d, to: KEEP.has(d.key) ? "(keep)" : role(d.hex), where };
});

console.log("token".padEnd(18), "hex".padEnd(9), "→ role".padEnd(18), "used in");
for (const r of rows) console.log(r.key.padEnd(18), r.hex.padEnd(9), r.to.padEnd(18), r.where.length ? r.where.slice(0, 3).join(" | ") : "UNUSED");
console.log(`\n${rows.length} data tokens · ${rows.filter((r) => !r.where.length).length} unused · ${rows.filter((r) => r.to === "(keep)").length} kept`);

if (WRITE) {
  for (const [f, t] of Object.entries(texts)) {
    let out = t;
    for (const r of rows) if (r.to !== "(keep)") out = out.replace(new RegExp(`var\\(${r.tok}\\b`, "g"), `var(${r.to}`);
    if (out !== t) writeFileSync(join(A, f), out);
  }
  for (const r of rows) if (r.to !== "(keep)") style = style.replace(new RegExp(`\\s*${r.tok}\\s*:[^;]+;`), "");
  writeFileSync(styleP, style);
  console.log("written. Now check every page visually (see prompt), then re-run npm run lint:ui.");
}
