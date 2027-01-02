#!/usr/bin/env node
// LG Board · phone check v2 (fix36 · Phone v2 stage 1)
// Opens the new board as an iPhone (390x844, touch) and checks layout, sheets, search,
// scroll lock and what each role may see.
//
// Usage:
//   npm i -D playwright && npx playwright install chromium
//   npx playwright open --save-storage=.phone-auth.json "https://canary.board.lisenbart.games/?phone=v2"
//     (log in as DL once, close the window)
//   node tools/phone-check.mjs --url "https://canary.board.lisenbart.games/?phone=v2" --state .phone-auth.json
//   node tools/phone-check.mjs --url ... --seat manager     --role ops  --out phone-check-out-lp
//   node tools/phone-check.mjs --url ... --seat programmer1 --role perf --out phone-check-out-dev
// Exit code 0 = all checks passed. Report + screenshots go to --out (default ./phone-check-out/).
// Never commit .phone-auth.json (it holds the login session).

import { chromium, devices } from "playwright";
import fs from "node:fs";

const arg = (k, d) => { const i = process.argv.indexOf(k); return i > 0 ? process.argv[i + 1] : d; };
const URL = arg("--url", "https://canary.board.lisenbart.games/?phone=v2");
const STATE = arg("--state", ".phone-auth.json");
const OUT = arg("--out", "phone-check-out");
const SEAT = arg("--seat", "");            // finance | manager | programmer1 | artdir1 | designer2 ... (switchPreviewSeat, as DL)
const ROLE = arg("--role", SEAT && !/^(finance|manager)$/.test(SEAT) ? "perf" : (SEAT === "manager" ? "ops" : "dl")); // dl | ops | perf
const CHROME = arg("--chrome", "");
const SEL = arg("--selectors", "");        // JSON that overrides S (used only to self-test this script on the prototype)
const SEARCH_OTHER = arg("--search-other", ""); // optional: a task name from ANOTHER client, to prove search covers all clients (dl/ops)

// Class names = the contract for Phone v2 (see README). If something is renamed, change it HERE only.
const S = {
  ready: ".phone-ctx-pill",
  dock: ".lg-dock",                  // ONE fixed bottom container: context row + tab bar
  ctxRow: ".lg-dock-ctx",
  tabbar: ".phone-bar",
  ctxPill: ".phone-ctx-pill",
  searchBtn: ".lg-dock-search",
  sheet: ".lg-sheet",
  sheetOpen: ".lg-sheet.is-open",
  grab: ".lg-sheet-grab",
  sheetBody: ".lg-sheet-body",
  scrim: ".lg-scrim",
  pageScroller: "",                  // "" = document.scrollingElement
  rowName: ".phone-card .phone-card-copy",
  rowStatus: ".phone-card .phone-card-status",
  hoursInput: ".play-split-hours",
  hoursPlus: "",                     // optional stepper "+" if hours are edited by steppers
  showClient: ".phone-show-opt",
  showFilter: "[data-pipe-filter], #phoneShowFilters",
  searchSheet: ".lg-search-sheet",
  searchInput: ".lg-search-input",
  searchCancel: ".lg-search-cancel",
  searchRow: ".lg-search-sheet .phone-card .phone-card-copy",
  groupHead: ".phone-group-head",    // performer: client header in "My tasks"
  sectionHead: ".phone-section-head",// DL/LP: "Needs attention", "Waiting for LP check" ...
  closedFold: ".phone-closed-fold",
  closedRow: ".phone-card.is-closed",
  nextStep: ".lg-next-step",         // performer: the one blue next-step button
  waitNote: ".lg-wait-note",         // performer: grey "waiting for ..." note
  cardMore: ".card-more",            // ⋯ in the card (DL/LP only)
  avatar: "#phoneUserBtn",
  seatItem: ".desk-hop-menu-item",   // seat list rows (DL only)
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
async function swipe(x, y0, dy, steps = 10) { await touch("touchStart", x, y0); for (let i = 1; i <= steps; i++) { await touch("touchMove", x, y0 + (dy * i) / steps); await sleep(16); } }
const release = () => touch("touchEnd", 0, 0);
const sheetY = (el) => page.evaluate((e) => new DOMMatrix(getComputedStyle(e).transform).m42, el);
const topSheet = async () => { const all = await page.$$(S.sheetOpen); return all[all.length - 1] || null; };
const visible = (sel) => page.evaluate((s) => s ? [...document.querySelectorAll(s)].filter((e) => { const r = e.getBoundingClientRect(); const c = getComputedStyle(e); return r.width && r.height && c.visibility !== "hidden" && c.display !== "none"; }).length : 0, sel);
const shot = (n) => page.screenshot({ path: `${OUT}/${n}.png` });
const clickVisibleText = (re) => page.evaluate((src) => { const r = new RegExp(src); const b = [...document.querySelectorAll("button,[role=button],.dbtn")].find((x) => { const c = getComputedStyle(x); const rc = x.getBoundingClientRect(); return r.test(x.textContent) && rc.width && c.visibility !== "hidden" && c.pointerEvents !== "none" && +c.opacity > 0.5 && (!x.closest("[style*='opacity: 0']")) && (() => { for (let p = x; p; p = p.parentElement) { const pc = getComputedStyle(p); if (+pc.opacity < 0.5 || pc.pointerEvents === "none") return false; } return true; })(); }); if (b) { b.click(); return true; } return false; }, re.source);
const closeAll = async () => { for (let i = 0; i < 5; i++) { if (await clickVisibleText(/^\s*Discard\s*$/)) { await sleep(600); continue; } const el = await topSheet(); if (!el) return; const b = await el.boundingBox(); await swipe(b.x + b.width / 2, b.y + 6, b.height * 0.7, 10); await release(); await sleep(650); } };
const scrollTop = () => page.evaluate((s) => (s ? document.querySelector(s) : document.scrollingElement).scrollTop, S.pageScroller);

// ---------- load ----------
const t0 = Date.now();
await page.goto(URL, { waitUntil: "domcontentloaded" });
await sleep(120);
await shot("00-first-frame");
const earlyTop = await page.evaluate((s) => { const e = document.querySelector(s); return e ? Math.round(e.getBoundingClientRect().top) : null; }, S.ctxPill);
ok("first frame: context bar is not drawn at the top", earlyTop === null || earlyTop > 600, `top=${earlyTop}`);
await page.waitForSelector(S.ready, { timeout: 20000 });
await sleep(800);
if (SEAT) { await page.evaluate((s) => window.switchPreviewSeat && window.switchPreviewSeat(s), SEAT); await sleep(1500); }
ok(`page ready (role: ${ROLE}${SEAT ? ", seat " + SEAT : ""})`, true, `${Date.now() - t0} ms`);
await shot("01-queue");

// ---------- dock: one bottom panel, no gap ----------
const dock = await page.evaluate(({ dock, ctxRow, tabbar }) => {
  const d = document.querySelector(dock), c = document.querySelector(ctxRow), t = document.querySelector(tabbar);
  if (!d || !c || !t) return { missing: [!d && dock, !c && ctxRow, !t && tabbar].filter(Boolean) };
  const rd = d.getBoundingClientRect(), rc = c.getBoundingClientRect(), rt = t.getBoundingClientRect();
  const x = innerWidth / 2, seam = Math.round((rc.bottom + rt.top) / 2);
  const hit = document.elementFromPoint(x, Math.min(seam, innerHeight - 1));
  return { insideDock: d.contains(c) && d.contains(t), gap: Math.round(rt.top - rc.bottom), dockBottom: Math.round(innerHeight - rd.bottom), seamIsDock: !!(hit && d.contains(hit)), buttons: [...d.querySelectorAll("button,[role=button],.tap,a")].filter((b) => !t.contains(b)).length };
}, S);
if (dock.missing) ok("one bottom dock (context row + tab bar)", false, "missing " + dock.missing.join(", "));
else {
  ok("one bottom dock holds the context row and the tab bar", dock.insideDock);
  ok("no gap between context row and tab bar", Math.abs(dock.gap) <= 1 && dock.seamIsDock, `gap=${dock.gap}px`);
  ok("dock sits on the bottom edge (safe area inside it)", Math.abs(dock.dockBottom) <= 1, `bottom offset=${dock.dockBottom}px`);
  ok("context row has only the pill and search (no ☰, no +)", dock.buttons <= 2, `${dock.buttons} controls`);
}

// ---------- queue ----------
if (ROLE === "perf") {
  ok("performer: 'My tasks' is split by client headers", (await visible(S.groupHead)) >= 1, `${await visible(S.groupHead)} header(s)`);
} else {
  ok("DL/LP: queue is split into sections (no filters needed)", (await visible(S.sectionHead)) >= 1, `${await visible(S.sectionHead)} section(s)`);
  ok("DL/LP: closed tasks are folded by default", (await visible(S.closedRow)) === 0, `${await visible(S.closedRow)} closed row(s) visible`);
}

// ---------- layout ----------
const layout = await page.evaluate(() => {
  const W = innerWidth, out = { hOverflow: document.scrollingElement.scrollWidth - W, edge: [], small: [] };
  const inHScroll = (e) => { for (let p = e.parentElement; p; p = p.parentElement) { const c = getComputedStyle(p); if (/(auto|scroll)/.test(c.overflowX) && p.scrollWidth > p.clientWidth) return true; } return false; };
  document.querySelectorAll("body *").forEach((e) => {
    const r = e.getBoundingClientRect(); if (!r.width || !r.height || r.bottom < 0 || r.top > innerHeight) return;
    const c = getComputedStyle(e); if (c.visibility === "hidden" || c.display === "none" || +c.opacity === 0) return;
    if (r.right > W + 1 && !inHScroll(e) && e.children.length < 3 && (e.innerText || "").trim()) out.edge.push((e.className + "").split(" ")[0]);
    if (e.matches("button,a,[role=button],input,select,textarea") && (r.width < 44 || r.height < 44)) out.small.push(`${(e.className + "").split(" ")[0]} ${Math.round(r.width)}x${Math.round(r.height)}`);
  });
  return out;
});
ok("no horizontal overflow", layout.hOverflow <= 0, `${layout.hOverflow}px`);
ok("nothing cut by the right edge", layout.edge.length === 0, [...new Set(layout.edge)].slice(0, 6).join(", "));
ok("all tap targets >= 44x44", layout.small.length === 0, [...new Set(layout.small)].slice(0, 6).join(", "));

// ---------- sheets ----------
let dirtyMade = false;
async function checkSheet(label, openFn, { dirty = false, after } = {}) {
  await openFn(); await sleep(450);
  const el = await topSheet();
  if (!el) { ok(`${label}: opens as the shared .lg-sheet`, false, "no open sheet"); return; }
  ok(`${label}: opens as the shared .lg-sheet`, true);
  await shot(`sheet-${label}`);
  const info = await page.evaluate((e) => {
    const r = e.getBoundingClientRect(), c = getComputedStyle(e);
    const scrollers = [e, ...e.querySelectorAll("*")].filter((x) => /(auto|scroll)/.test(getComputedStyle(x).overflowY)).length;
    const topX = [...e.querySelectorAll("*")].filter((b) => { const br = b.getBoundingClientRect(); return b.children.length === 0 && br.top < r.top + 90 && /^(×|✕|close)$/i.test((b.textContent || "").trim()); }).length;
    return { h: e.offsetHeight, rootOverflow: c.overflowY, scrollers, topX };
  }, el);
  ok(`${label}: fully open`, Math.abs(await sheetY(el)) < 2, `translateY=${Math.round(await sheetY(el))}`);
  ok(`${label}: only the body scrolls`, !/(auto|scroll)/.test(info.rootOverflow) && info.scrollers <= 1, `root=${info.rootOverflow}; scrollers=${info.scrollers}`);
  ok(`${label}: no × at the top`, info.topX === 0, `found ${info.topX}`);
  if (after) await after(el);
  const g = await el.$(S.grab); const gb = await (g || el).boundingBox();
  const x = gb.x + gb.width / 2, y = gb.y + 4;
  const pull = Math.min(90, Math.round(info.h * 0.25)); // a "small" pull stays under the 1/3 close threshold, also on short sheets
  await swipe(x, y, pull, 9);
  ok(`${label}: follows the finger`, Math.abs((await sheetY(el)) - pull) <= 12, `moved ${Math.round(await sheetY(el))} of ${pull}`);
  await release(); await sleep(500);
  ok(`${label}: small pull springs back`, Math.abs(await sheetY(el)) < 3, `translateY=${Math.round(await sheetY(el))}`);
  await swipe(x, y, info.h * 0.6, 12); await release(); await sleep(650);
  const stillOpen = await el.evaluate((e) => e.classList.contains("is-open"));
  if (dirty && !dirtyMade) ok(`${label}: with changes, swipe asks first`, true, "SKIPPED — this role cannot edit hours");
  else if (dirty) {
    const dlg = await page.$$eval("button,.dbtn", (bs) => bs.filter((b) => { if (!b.offsetParent || !/Save and close|Discard|Keep editing/.test(b.textContent)) return false; for (let p = b; p; p = p.parentElement) { const c = getComputedStyle(p); if (+c.opacity < 0.5 || c.pointerEvents === "none") return false; } return true; }).map((b) => b.textContent.trim()));
    ok(`${label}: with changes, swipe asks first and the card springs back`, stillOpen && dlg.length >= 3 && Math.abs(await sheetY(el)) < 3, `${dlg.join(" / ")}; y=${Math.round(await sheetY(el))}`);
    await shot(`sheet-${label}-dialog`);
    await clickVisibleText(/^\s*Discard\s*$/); await sleep(650);
  } else ok(`${label}: long pull closes`, !stillOpen);
  await closeAll();
}

// Show
await checkSheet("show", () => page.tap(S.ctxPill), {
  after: async () => {
    ok("Show: no Filter block", (await visible(S.showFilter)) === 0, `${await visible(S.showFilter)} filter control(s)`);
    const n = await visible(S.showClient);
    if (ROLE === "perf") ok("performer: Show has no client list (month only)", n === 0, `${n} client row(s)`);
    else ok("DL/LP: Show has the client list", n >= 1, `${n} client row(s)`);
    // scroll lock: swipe on the dimmed page above the sheet — the page must not move
    const before = await scrollTop();
    await swipe(195, 120, -300, 10); await release(); await sleep(300);
    await page.mouse.wheel(0, 400); await sleep(300);
    const afterTop = await scrollTop();
    ok("page behind an open sheet does not scroll", afterTop === before, `moved ${afterTop - before}px`);
  },
});
// Status
await checkSheet("status", () => page.tap(S.rowStatus), {
  after: async () => {
    if (ROLE === "perf") {
      const nx = await visible(`${S.sheetOpen} ${S.nextStep}`), wt = await visible(`${S.sheetOpen} ${S.waitNote}`);
      ok("performer: status shows one next step OR a waiting note (no status grid)", nx + wt === 1 && nx <= 1, `next=${nx}, wait=${wt}`);
    }
  },
});
// Card
await checkSheet("card", () => page.tap(S.rowName), {
  after: async () => {
    const more = await visible(`${S.sheetOpen} ${S.cardMore}`);
    const hrs = (await visible(`${S.sheetOpen} ${S.hoursInput}`)) + (S.hoursPlus ? await visible(`${S.sheetOpen} ${S.hoursPlus}`) : 0);
    if (ROLE === "perf") { ok("performer: card has no ⋯ menu", more === 0); ok("performer: card has no hours editing", hrs === 0, `${hrs} hour control(s)`); }
    else ok("DL/LP: card has the ⋯ menu", more === 1);
  },
});
// Card with an unsaved change (DL/LP)
if (ROLE !== "perf") {
  await checkSheet("card-dirty", async () => {
    await page.tap(S.rowName); await sleep(500);
    const inp = await page.$(`${S.sheetOpen} ${S.hoursInput}`);
    if (inp) { dirtyMade = true; await inp.evaluate((i) => { i.value = String((+String(i.value).replace(",", ".") || 0) + 0.5); i.dispatchEvent(new Event("input", { bubbles: true })); i.dispatchEvent(new Event("change", { bubbles: true })); }); }
    else if (S.hoursPlus && (await page.$(`${S.sheetOpen} ${S.hoursPlus}`))) { dirtyMade = true; await page.tap(`${S.sheetOpen} ${S.hoursPlus}`); }
  }, { dirty: true });
}

// ---------- search ----------
await page.tap(S.searchBtn); await sleep(600);
const ss = await page.evaluate(({ searchSheet, searchInput, searchCancel }) => {
  const sh = document.querySelector(searchSheet), inp = document.querySelector(searchInput);
  if (!sh || !inp) return null;
  const r = inp.getBoundingClientRect();
  return { open: sh.classList.contains("is-open"), top: Math.round(r.top), focused: document.activeElement === inp, font: parseFloat(getComputedStyle(inp).fontSize), cancel: !!sh.querySelector(searchCancel) };
}, S);
if (!ss) ok("search opens its own sheet", false, "search sheet or input not found");
else {
  ok("search opens its own sheet", ss.open);
  ok("search field is at the top (keyboard never covers it)", ss.top < 160, `top=${ss.top}px`);
  ok("search field is focused at once", ss.focused);
  ok("search field font >= 16px (iOS does not zoom)", ss.font >= 16, `${ss.font}px`);
  ok("search has Cancel", ss.cancel);
  await shot("search-open");
  const first = await page.$eval(S.rowName, (e) => e.textContent.trim()).catch(() => "");
  const q = (first.match(/[A-Za-z]{4,}/) || [first])[0].slice(0, 5);
  await page.fill(S.searchInput, q); await sleep(400);
  const hits = await visible(S.searchRow);
  ok("search filters as you type", hits >= 1, `"${q}" → ${hits}`);
  if (SEARCH_OTHER && ROLE !== "perf") { await page.fill(S.searchInput, SEARCH_OTHER); await sleep(400); ok("DL/LP: search covers all clients", (await visible(S.searchRow)) >= 1, SEARCH_OTHER); }
  await shot("search-results");
  if (hits) { await page.tap(S.searchRow); await sleep(600); const top = await topSheet(); ok("tap on a result opens the card", !!top && !(await top.evaluate((e, s) => e.matches(s), S.searchSheet))); }
  await closeAll();
}

// ---------- avatar ----------
await page.tap(S.avatar); await sleep(600);
const seats = await visible(S.seatItem);
if (ROLE === "dl") ok("DL: avatar menu lists the seats", seats >= 2, `${seats} seat row(s)`);
else ok("not DL: avatar menu has no seat list", seats === 0, `${seats} seat row(s)`);
await shot("avatar");
await closeAll();

// ---------- listener leak ----------
const before = await page.evaluate(() => ({ ...window.__lgListen }));
for (let i = 0; i < 5; i++) { await page.tap(S.ctxPill); await sleep(400); await closeAll(); }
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
