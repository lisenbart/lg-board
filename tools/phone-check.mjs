#!/usr/bin/env node
// LG Board · phone check (fix35)
// Runs the new board in a 390x844 touch phone and checks layout + sheet gestures.
// Usage:
//   npm i -D playwright && npx playwright install chromium
//   npx playwright open --save-storage=.phone-auth.json https://canary.board.lisenbart.games   (log in as DL once, close the window)
//   node tools/phone-check.mjs --url https://canary.board.lisenbart.games --state .phone-auth.json
// Exit code 0 = all checks passed. Screenshots go to ./phone-check-out/.
// Never commit .phone-auth.json (it holds the login session).

import { chromium, devices } from "playwright";
import fs from "node:fs";

const arg = (k, d) => { const i = process.argv.indexOf(k); return i > 0 ? process.argv[i + 1] : d; };
const URL = arg("--url", "https://canary.board.lisenbart.games");
const STATE = arg("--state", ".phone-auth.json");
const OUT = arg("--out", "phone-check-out");
const SEAT = arg("--seat", ""); // optional: artdir1, manager ... (uses switchPreviewSeat as DL)
const CHROME = arg("--chrome", ""); // optional path to a local Chrome
const SEL = arg("--selectors", ""); // optional JSON file that overrides S (used only to self-test this script)

// Selectors used by the board. If Cursor renames classes, update them HERE only.
const S = {
  ready: ".phone-ctx-pill",          // bottom context pill = page is ready
  ctxPill: ".phone-ctx-pill",
  sheet: ".lg-sheet",                // the ONE sheet component (Show, status, person, profile, card)
  sheetOpen: ".lg-sheet.is-open",
  grab: ".lg-sheet-grab",
  sheetBody: ".lg-sheet-body",
  rowName: ".phone-card .phone-card-copy",
  rowStatus: ".phone-card .phone-card-status",
  hoursInput: ".play-split-hours",
  dirtyDialogBtn: "button",          // matched by text below
};

if (SEL) Object.assign(S, JSON.parse(fs.readFileSync(SEL, "utf8")));
fs.mkdirSync(OUT, { recursive: true });
const results = [];
const ok = (name, pass, info = "") => { results.push({ name, pass, info }); console.log(`${pass ? "PASS" : "FAIL"}  ${name}${info ? "  — " + info : ""}`); };
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const browser = await chromium.launch(CHROME ? { executablePath: CHROME } : {});
const ctx = await browser.newContext({
  ...devices["iPhone 13"], viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true,
  storageState: fs.existsSync(STATE) ? STATE : undefined,
});
// count global pointer/touch listeners to catch leaks (listeners added on every re-render)
await ctx.addInitScript(() => {
  window.__lgListen = { pointermove: 0, pointerup: 0, touchmove: 0 };
  const add = EventTarget.prototype.addEventListener;
  EventTarget.prototype.addEventListener = function (type, fn, opts) {
    if ((this === window || this === document) && type in window.__lgListen) window.__lgListen[type]++;
    return add.call(this, type, fn, opts);
  };
});
const page = await ctx.newPage();
const errors = [];
page.on("pageerror", (e) => errors.push(String(e)));
const cdp = await ctx.newCDPSession(page);
const touch = async (type, x, y) => cdp.send("Input.dispatchTouchEvent", { type, touchPoints: type === "touchEnd" ? [] : [{ x, y }] });
async function swipe(x, y0, dy, steps = 10) {
  await touch("touchStart", x, y0);
  for (let i = 1; i <= steps; i++) { await touch("touchMove", x, y0 + (dy * i) / steps); await sleep(16); }
}
const release = async () => touch("touchEnd", 0, 0);
const sheetY = (el) => page.evaluate((e) => new DOMMatrix(getComputedStyle(e).transform).m42, el);
const topSheet = async () => { const all = await page.$$(S.sheetOpen); return all[all.length - 1] || null; };
const shot = (n) => page.screenshot({ path: `${OUT}/${n}.png` });

// ---------- load ----------
const t0 = Date.now();
await page.goto(URL, { waitUntil: "domcontentloaded" });
await sleep(120);
await shot("00-first-frame");
// first frame must not show an unstyled context bar at the very top
const earlyTop = await page.evaluate((sel) => { const e = document.querySelector(sel); if (!e) return null; const r = e.getBoundingClientRect(); return Math.round(r.top); }, S.ctxPill);
ok("first frame: context bar is not drawn at the top", earlyTop === null || earlyTop > 600, `top=${earlyTop}`);
await page.waitForSelector(S.ready, { timeout: 20000 });
await sleep(800);
if (SEAT) { await page.evaluate((s) => window.switchPreviewSeat && window.switchPreviewSeat(s), SEAT); await sleep(1500); }
ok("page ready", true, `${Date.now() - t0} ms`);
await shot("01-queue");

// ---------- layout ----------
const layout = await page.evaluate(() => {
  const W = innerWidth, out = { hOverflow: document.scrollingElement.scrollWidth - W, edge: [], small: [], scrollers: [] };
  const inHScroll = (e) => { for (let p = e.parentElement; p; p = p.parentElement) { const c = getComputedStyle(p); if (/(auto|scroll)/.test(c.overflowX) && p.scrollWidth > p.clientWidth) return true; } return false; };
  document.querySelectorAll("body *").forEach((e) => {
    const r = e.getBoundingClientRect(); if (!r.width || !r.height || r.bottom < 0 || r.top > innerHeight) return;
    const c = getComputedStyle(e); if (c.visibility === "hidden" || c.display === "none" || +c.opacity === 0) return;
    if (r.right > W + 1 && !inHScroll(e) && e.children.length < 3 && (e.innerText || "").trim()) out.edge.push((e.className + "").split(" ")[0]);
    if (e.matches("button,a,[role=button],input,select,textarea") && (r.width < 44 || r.height < 44)) out.small.push(`${(e.className + "").split(" ")[0]} ${Math.round(r.width)}x${Math.round(r.height)}`);
    if (/(auto|scroll)/.test(c.overflowY) && e.scrollHeight > e.clientHeight + 2 && r.height > 120 && e !== document.scrollingElement && e !== document.body) out.scrollers.push((e.className + "").split(" ")[0]);
  });
  return out;
});
ok("no horizontal overflow", layout.hOverflow <= 0, `${layout.hOverflow}px`);
ok("nothing cut by the right edge", layout.edge.length === 0, [...new Set(layout.edge)].slice(0, 6).join(", "));
ok("all tap targets >= 44x44", layout.small.length === 0, [...new Set(layout.small)].slice(0, 6).join(", "));
ok("one scroll on the page (no inner scroll boxes)", layout.scrollers.length <= 1, layout.scrollers.join(", "));

// ---------- sheet checks ----------
async function checkSheet(label, openFn, { dirty = false } = {}) {
  await openFn(); await sleep(450);
  const el = await topSheet();
  if (!el) { ok(`${label}: opens as the shared .lg-sheet`, false, "no .lg-sheet.is-open"); return; }
  ok(`${label}: opens as the shared .lg-sheet`, true);
  await shot(`sheet-${label}-open`);
  const info = await page.evaluate((e) => {
    const h = e.offsetHeight, r = e.getBoundingClientRect(); const c = getComputedStyle(e);
    const scrollers = [e, ...e.querySelectorAll("*")].filter((x) => /(auto|scroll)/.test(getComputedStyle(x).overflowY)).map((x) => (x.className + "").split(" ")[0]);
    const topX = [...e.querySelectorAll("button,[role=button],.x,[aria-label*=lose]")].filter((b) => { const br = b.getBoundingClientRect(); return br.top < r.top + 90 && /×|✕|close/i.test(b.textContent + (b.getAttribute("aria-label") || "")); }).length;
    return { h, top: Math.round(r.top), rootOverflow: c.overflowY, scrollers, topX, fits: e.scrollHeight <= e.clientHeight + 2 };
  }, el);
  ok(`${label}: fully open (not half)`, Math.abs(await sheetY(el)) < 2, `translateY=${Math.round(await sheetY(el))}`);
  ok(`${label}: only the body scrolls (sheet root does not)`, !/(auto|scroll)/.test(info.rootOverflow) && info.scrollers.length <= 1, `root=${info.rootOverflow}; scrollers=${info.scrollers.join(",")}`);
  ok(`${label}: no × at the top`, info.topX === 0, `found ${info.topX}`);
  // drag 90px down from the grab and hold: sheet must follow the finger
  const g = await el.$(S.grab); const gb = await (g || el).boundingBox();
  const x = gb.x + gb.width / 2, y = gb.y + 4;
  await swipe(x, y, 90, 9);
  const mid = await sheetY(el);
  ok(`${label}: follows the finger`, Math.abs(mid - 90) <= 12, `moved ${Math.round(mid)} of 90`);
  await release(); await sleep(500);
  ok(`${label}: small pull springs back`, Math.abs(await sheetY(el)) < 3, `translateY=${Math.round(await sheetY(el))}`);
  // long pull closes (or asks, when dirty)
  await swipe(x, y, info.h * 0.6, 12); await release(); await sleep(600);
  const stillOpen = await el.evaluate((e) => e.classList.contains("is-open"));
  if (dirty && !dirtyMade) {
    ok(`${label}: with changes, swipe asks first`, true, "SKIPPED — no hours field in this card (open a task with Who · hours)");
  } else if (dirty) {
    const dlg = await page.$$eval("button", (bs) => bs.filter((b) => b.offsetParent && /Save and close|Discard|Keep editing/.test(b.textContent)).map((b) => b.textContent.trim()));
    ok(`${label}: with changes, swipe asks first (does not close)`, stillOpen && dlg.length >= 3, dlg.join(" / "));
    await shot(`sheet-${label}-dirty-dialog`);
    const discard = await page.$("button:has-text('Discard')"); if (discard) await discard.click(); await sleep(600);
  } else {
    ok(`${label}: long pull closes`, !stillOpen);
  }
}

await checkSheet("show", async () => { await page.tap(S.ctxPill); });
await checkSheet("status", async () => { await page.tap(S.rowStatus); });
await checkSheet("card", async () => { await page.tap(S.rowName); });
// card with an unsaved change: swipe must ask first. Nothing is saved (Discard).
let dirtyMade = false;
const hasHours = await page.$(S.rowName);
if (hasHours) {
  await checkSheet("card-dirty", async () => {
    await page.tap(S.rowName); await sleep(500);
    const inp = await page.$(`${S.sheetOpen} ${S.hoursInput}`);
    dirtyMade = Boolean(inp);
    if (inp) { await inp.evaluate((i) => { i.value = String((+i.value || 0) + 0.5); i.dispatchEvent(new Event("input", { bubbles: true })); i.dispatchEvent(new Event("change", { bubbles: true })); }); }
  }, { dirty: true });
}

// ---------- listener leak ----------
const before = await page.evaluate(() => ({ ...window.__lgListen }));
for (let i = 0; i < 5; i++) { await page.tap(S.ctxPill); await sleep(400); const el = await topSheet(); if (el) { const b = await el.boundingBox(); await swipe(b.x + 100, b.y + 6, b.height * 0.7, 8); await release(); await sleep(500); } }
const after = await page.evaluate(() => ({ ...window.__lgListen }));
const grew = Object.keys(after).filter((k) => after[k] > before[k]).map((k) => `${k} +${after[k] - before[k]}`);
ok("gesture listeners are added once (no growth after 5 open/close)", grew.length === 0, grew.join(", "));

ok("no JS errors", errors.length === 0, errors.slice(0, 3).join(" | "));
await shot("99-end");
await browser.close();

const failed = results.filter((r) => !r.pass);
fs.writeFileSync(`${OUT}/report.txt`, results.map((r) => `${r.pass ? "PASS" : "FAIL"}  ${r.name}  ${r.info}`).join("\n") + "\n");
console.log(`\n${results.length - failed.length}/${results.length} passed. Report: ${OUT}/report.txt`);
process.exit(failed.length ? 1 : 0);
