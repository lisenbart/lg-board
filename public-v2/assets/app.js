const STATUS = {
  quote: { label: "Quote", cls: "status-new", order: 3 },
  new: { label: "Ready to Start", cls: "status-new", order: 3 },
  wip: { label: "WIP", cls: "status-wip", order: 2 },
  revision: { label: "Need Fixing", cls: "status-revision", order: 1 },
  tlcheck: { label: "TL Check", cls: "status-tlcheck", order: 4 },
  check: { label: "Check", cls: "status-check", order: 4 },
  // Never show bare "Done" on a chip — one label = one action per board.
  done: { label: "Ready to send", cls: "status-done", order: 7 },
  approve: { label: "Client", cls: "status-approve", order: 9 },
  preview: { label: "Preview · Client", cls: "status-preview", order: 8 },
  finalize: { label: "Finalize · MD", cls: "status-finalize", order: 5 },
  sfx: { label: "Add SFX", cls: "status-sfx", order: 9.5 },
  sfxin: { label: "SFX in", cls: "status-sfxin", order: 9.6 },
  closed: { label: "Closed", cls: "status-closed", order: 10 },
  paused: { label: "On Pause", cls: "status-paused", order: 11 },
  cancelled: { label: "Cancelled", cls: "status-cancelled", order: 12 },
  clientart: { label: "Art · Client", cls: "status-sentart", order: 8 },
  finalart: { label: "to DEV", cls: "status-todev", order: 6 },
  artready: { label: "to DEV", cls: "status-todev", order: 6 },
  storyboard: { label: "Check", cls: "status-check", order: 4 },
  build: { label: "to DEV", cls: "status-todev", order: 6 },
  htmlready: { label: "Send · HTML", cls: "status-done", order: 7 },
};

const ROLE_LABEL = {
  finance: "Finance",
  manager: "Line Producer",
  teamlead: "Team Lead",
  designer: "Motion design",
  art_director: "Art Director",
  programmer: "Programmer",
  client: "Client",
};
const JOB_BADGE = {
  finance: { code: "FN", title: "Finance" },
  manager: { code: "LP", title: "Line Producer" },
  teamlead: { code: "TL", title: "Team Lead" },
  designer: { code: "MD", title: "Motion design" },
  art_director: { code: "AD", title: "Art Director" },
  programmer: { code: "DEV", title: "Programmer" },
  client: { code: "SP", title: "Client" },
};
const SEAT_COLOR = { finance: "var(--lg-seat-finance)", manager: "var(--lg-seat-manager)", teamlead: "var(--lg-seat-teamlead)", art_director: "var(--lg-seat-art)", designer: "var(--lg-seat-designer)", programmer: "var(--lg-seat-programmer)" };
function seatCode(role) {
  return JOB_BADGE[role]?.code || String(role || "?").slice(0, 3).toUpperCase();
}
function isLightColor(c){const m=/^#?([0-9a-f]{6})$/i.exec(String(c||"").trim());if(!m)return false;const n=parseInt(m[1],16),r=n>>16,g=(n>>8)&255,b=n&255;return (0.299*r+0.587*g+0.114*b)>170;}
function seatMonoHtml(role) {
  const code = seatCode(role);
  const color = SEAT_COLOR[role] || "var(--lg-ink-3)";
  return `<span class="seat-mono${code.length > 2 ? " is-3" : ""}${isLightColor(color) ? " is-light" : ""}" style="--seat:${color}" aria-hidden="true">${escapeHtml(code)}</span>`;
}
function personMonoHtml(p, glyph) {
  const label = displayName(p) || p?.name || "?";
  const code = glyph != null ? String(glyph) : monogramText(label);
  const color = personSwatch(p);
  return `<span class="seat-mono${code.length > 2 ? " is-3" : ""}${personSwatchLight(color) ? " is-light" : ""}" style="--seat:${escapeHtml(color)}" aria-hidden="true">${escapeHtml(code)}</span>`;
}
const PERSON_SWATCH = {
  artdir2: "var(--lg-person-1)",
  artdir1: "var(--lg-person-2)",
  programmer1: "var(--lg-person-3)",
  manager: "var(--lg-person-4)",
  teamlead: "var(--lg-person-5)",
  designer2: "var(--lg-person-6)",
  designer3: "var(--lg-person-7)",
  designer4: "var(--lg-person-8)",
  designer5: "var(--lg-person-9)",
  finance: "var(--lg-person-10)",
};
const PERSON_SWATCH_LIST = [
  "var(--lg-person-1)",
  "var(--lg-person-2)",
  "var(--lg-person-3)",
  "var(--lg-person-4)",
  "var(--lg-person-5)",
  "var(--lg-person-6)",
  "var(--lg-person-7)",
  "var(--lg-person-8)",
  "var(--lg-person-9)",
  "var(--lg-person-11)",
  "var(--lg-person-12)",
];
function personSwatch(p) {
  if (p?.id && PERSON_SWATCH[p.id]) return PERSON_SWATCH[p.id];
  const key = String(p?.id || p?.name || "");
  if (!key) return "var(--lg-avatar-fallback)";
  let hash = 0;
  for (let i = 0; i < key.length; i++) hash = (hash * 33 + key.charCodeAt(i)) >>> 0;
  return PERSON_SWATCH_LIST[hash % PERSON_SWATCH_LIST.length];
}
function personSwatchLight(color) {
  return color !== "var(--lg-person-10)";
}
function monogramText(name) {
  const raw = String(name || "?").trim() || "?";
  return raw.slice(0, 1);
}
function personOptionAttrs(p) {
  const av = initials(displayName(p) || p?.name || "?");
  const color = ` data-color="${escapeHtml(personSwatch(p))}"`;
  return ` data-av="${escapeHtml(av)}"${color}`;
}
const STUDIO_SEAT_PEOPLE_KEY = "lg-studio-seat-people";
function studioSeatPeople() {
  if ((state.db?.people || []).length) return state.db.people;
  return state.loginSeatPeople || [];
}
function rememberStudioSeatPeople(people) {
  const rows = (people || [])
    .filter((p) => p && DESK_HOP_ROLES.includes(p.role))
    .map((p) => ({ id: p.id, name: p.name || "", role: p.role, color: p.color || "" }));
  if (!rows.length) return;
  state.loginSeatPeople = rows;
  try {
    localStorage.setItem(STUDIO_SEAT_PEOPLE_KEY, JSON.stringify(rows));
  } catch (_) {
    /* private mode */
  }
}
async function loadLoginSeatPeople() {
  if ((state.db?.people || []).length) return;
  if (!(state.loginSeatPeople || []).length) {
    try {
      const cached = JSON.parse(localStorage.getItem(STUDIO_SEAT_PEOPLE_KEY) || "[]");
      if (Array.isArray(cached) && cached.length) state.loginSeatPeople = cached;
    } catch (_) {
      /* ignore */
    }
  }
  if ((state.loginSeatPeople || []).length) return;
  try {
    const res = await fetch("assets/seat-people.json", { cache: "no-store" });
    if (!res.ok) return;
    const pack = await res.json();
    const rows = Array.isArray(pack) ? pack : pack?.people;
    if (Array.isArray(rows) && rows.length) state.loginSeatPeople = rows;
  } catch (_) {
    /* login still paints with role colours */
  }
}
// Studio crew only — client logins live in Studio · Clients (cabinets), not Team.
const TEAM_JOBS = [
  { id: "designer", label: "Motion design" },
  { id: "art_director", label: "Art Director" },
  { id: "programmer", label: "Programmer" },
  { id: "teamlead", label: "Team Lead" },
  { id: "manager", label: "Line Producer" },
  { id: "finance", label: "Finance" },
];
// Team page sections — filter chips + grouped lists beat free drag reorder.
const TEAM_GROUPS = [
  { id: "finance", label: "Finance" },
  { id: "manager", label: "Line Producer" },
  { id: "teamlead", label: "Team Lead" },
  { id: "designer", label: "Motion design" },
  { id: "art_director", label: "Art Director" },
  { id: "programmer", label: "Programmer" },
];

const NAME_WIDTH_KEY = "lg-name-width";
const NAME_WIDTH_DEFAULT = 412;
const NAME_WIDTH_MIN = 240;
const XL_NAME_WIDTH_KEY = "lg-xl-name-width";
const XL_NAME_WIDTH_DEFAULT = 320;
const XL_NAME_WIDTH_MIN = 200;
const XL_NAME_WIDTH_MAX = 520;
const HOURS_NAME_WIDTH_KEY = "lg-hours-name-width";
const HOURS_NAME_WIDTH_DEFAULT = 420;
const HOURS_NAME_WIDTH_MIN = 200;

// LP/DL override list — full MGX vocabulary including Client (approve).
const MGX_OPS_STATUSES = ["new", "wip", "revision", "tlcheck", "done", "approve", "closed", "paused", "cancelled"];
// Playtika: no TL Check; Preview · Client + Finalize · MD for one-pass approve before rest.
const PT_OPS_STATUSES = ["new", "wip", "revision", "done", "preview", "finalize", "approve", "closed", "paused", "cancelled"];
/** Pseudo next-step: runs sendToClient (sets Client + copy). Not a studioStatus key. */
const SEND_CLIENT = "send_client";
/** Playtika only: send one-pass preview → Preview · Client (not final Client). */
const SEND_PREVIEW = "send_preview";
const STATUS_BY_ROLE = {
  designer: ["wip", "tlcheck"],
  teamlead: ["wip", "revision", "tlcheck", "done"],
  manager: MGX_OPS_STATUSES.slice(),
  finance: MGX_OPS_STATUSES.slice(),
  // MGX has no AD/DEV seats — Playables uses PLAY_STATUS_BY_ROLE + handoff.
  art_director: [],
  programmer: [],
  client: [],
};
const PLAY_OPS_STATUSES = [
  "new",
  "wip",
  "check",
  "clientart",
  "revision",
  "artready",
  "done",
  "approve",
  "sfx",
  "sfxin",
  "closed",
  "paused",
  "cancelled",
];
const PLAY_STATUS_BY_ROLE = {
  art_director: ["wip", "check", "sfxin"],
  programmer: ["wip", "check"],
  designer: ["wip", "check"],
  teamlead: [],
  manager: PLAY_OPS_STATUSES.slice(),
  finance: PLAY_OPS_STATUSES.slice(),
  client: [],
};
const LINES = ["DD", "DX", "DS", "DM"];
const STUDIO_ROLES = [
  { role: "finance", label: "DL", blurb: "Dmytro · Finance" },
  { role: "manager", label: "LP", blurb: "Анастасія · Line Producer" },
  { role: "teamlead", label: "TL", blurb: "Настя · Team Lead" },
  { role: "designer", label: "MD", blurb: "Motion design · 4 seats" },
  { role: "art_director", label: "AD", blurb: "Art Director · 2 seats" },
  { role: "programmer", label: "DEV", blurb: "Богдан · Programmer" },
];
const DIR_KEY = "lg-direction";
const CLIENT_KEY = "lg-client";
// Clients come from SYSTEM registry (/api/system/registry) + meta.clientCabinets.
// Do not hardcode SuperPlay / Playtika / Slotomania here — a cabinet-added client
// must appear without editing this file.

const MONTH_KEY = "lg-month";
const SESSION_KEY = "lg-session";

const ACCOUNTS = [
  {
    email: "dmytro@lisenbart.games",
    name: "Dmytro Lisenbart",
    blurb: "Studio",
    lockRole: "finance",
  },
  {
    email: "anastasiia@lisenbart.games",
    name: "Anastasiia",
    blurb: "Line Producer",
    lockRole: "manager",
  },
  {
    email: "lisenbart.games@gmail.com",
    name: "Designers · Drive",
    blurb: "Team Lead / Motion design",
    lockRole: null,
  },
  {
    email: "superplay@lg-board",
    name: "SuperPlay",
    blurb: "SuperPlay",
    lockRole: "client",
  },
  {
    email: "slotomania@lg-board",
    name: "Slotomania",
    blurb: "Slotomania",
    lockRole: "client",
  },
];

const state = {
  db: null,
  roleId: "",
  view: "board",
  selected: new Set(),
  openId: null,
  designerFilter: null,
  hoursDir: null,
  hoursDone: false,
  reportSort: null,
  ptBankOpen: false,
  hoursClient: "superplay",
  boardClient: localStorage.getItem("lg-client") || "superplay",
  presence: {},
  cardOpenedStamp: "",
  cardStale: false,
  month: `${new Date().getFullYear()}-${String(new Date().getMonth() + 1).padStart(2, "0")}`,
  teamDrafts: {},
  teamPins: {},
  teamOpenId: "",
  teamGroupFilter: "all",
  teamFilterOpen: false,
  cabinetsScope: "all",
  cabinetsStatusFilter: "active",
  cabinetList: null,
  clientRegistry: null,
  clientRegistryLoading: false,
  cabinetsLoading: false,
  cabinetsAddOpen: false,
  cabinetsFilterOpen: false,
  cabinetsFocusId: "",
  cabinetsExpanded: {},
  cabinetsOpenId: "",
  cabinetsAddDraft: { label: "", money: "month_end", mgx: true, play: false },
  cardDirty: null,
  commitCard: null,
  session: null,
  features: { phoneBoard: false },
  nbu: null,
  invoiceFolder: null,
  excelMonth: null,
  finApi: null,
  finApiMonth: null,
  finSnapCache: {},
  moneyClient: "all",
  moneyPeriodFrom: "",
  moneyPeriodTo: "",
  moneyPeriodPreset: "month",
  moneyPeriodPopOpen: false,
  moneyPeriodGridYear: 0,
  moneyPeriodAnchor: "",
  overviewLoading: false,
  slPack: new Set(),
  finApiLoading: null,
  drive: null,
  driveLoading: false,
  driveTried: {},
  driveQueued: {},
  driveAccessToken: sessionStorage.getItem("lgDriveToken") || "",
  search: "",
  searchFocus: false,
  searchCaret: 0,
  direction: localStorage.getItem("lg-direction") || "playables",
  previewMode: false,
};
const $ = (id) => document.getElementById(id);

// Live sync / render() often rebuilds chrome mid-gesture. Two defenses used together:
// 1) setHtmlIfChanged — skip no-op innerHTML so nodes stay under the finger
// 2) pointerup on a stable ancestor — even if a child is replaced, the release still hits
function setHtmlIfChanged(el, html, fingerKey = "htmlFinger") {
  if (!el) return false;
  if (el.dataset[fingerKey] === html) return false;
  el.innerHTML = html;
  el.dataset[fingerKey] = html;
  return true;
}
function primaryPointerUp(ev) {
  return !ev || ev.button == null || ev.button === 0;
}
function hitFromPointer(ev, root, selector) {
  if (!root || !ev) return null;
  const under = document.elementFromPoint(ev.clientX, ev.clientY);
  const el = under?.closest?.(selector);
  if (!el || !root.contains(el)) return null;
  return el;
}
let chromePointerLockUntil = 0;
let chromePointerLockKey = "";
function claimChromePointer(key) {
  const now = Date.now();
  const id = String(key || "");
  // A second event on the same control is the live-sync double fire. A different control is a new tap.
  if (id && id === chromePointerLockKey && now < chromePointerLockUntil) return false;
  chromePointerLockKey = id;
  chromePointerLockUntil = now + 350;
  return true;
}
function releaseChromePointer() {
  chromePointerLockUntil = 0;
  chromePointerLockKey = "";
}

function isLocalHost() {
  return location.hostname === "localhost" || location.hostname === "127.0.0.1";
}
function isTunnelHost() {
  const host = String(location.hostname || "");
  return (
    host.endsWith(".trycloudflare.com") ||
    host.endsWith(".ngrok-free.app") ||
    host.endsWith(".ngrok.io") ||
    host.endsWith(".loca.lt") ||
    host.endsWith(".cursorvm-manager.com") ||
    host.endsWith(".cursor.com")
  );
}
function isCursorAppHost() {
  const host = String(location.hostname || "");
  return host.endsWith(".apps.grok.bot") || host.endsWith(".grok.bot");
}
function bootFlags() {
  const pack = window.__LG;
  return pack && typeof pack === "object" ? pack : null;
}
function apiAlive() {
  return window.__lgStudioApi === true;
}
function isHoursPage() {
  return (
    document.documentElement.classList.contains("hours-host") ||
    /^\/(superplay|playtika|slotomania|hours)\/?$/.test(location.pathname)
  );
}
function phoneShellQuery() {
  // Real touch phone in portrait — never mouse/desktop zoom or a narrow desktop window.
  return window.matchMedia(
    "(hover: none) and (pointer: coarse) and (orientation: portrait) and (max-width: 900px)",
  );
}
function isPhone() {
  if (isHoursPage() || isClient()) return false;
  // Fine pointer + hover = desktop/laptop (even when the window is zoomed narrow).
  if (window.matchMedia("(hover: hover) and (pointer: fine)").matches) return false;
  return phoneShellQuery().matches;
}

/** Desktop studio rail: slim strip + hover flyout + optional pin. Phone / client door untouched. */
const RAIL_PIN_KEY = "lg-rail-pinned-v2";
const RAIL_PIN_SVG_OFF =
  '<svg class="rail-pin-glyph rail-pin-off" viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 4h6l-1 6 3 3H7l3-3-1-6zM12 13v7"/></svg>';
const RAIL_PIN_SVG_ON =
  '<svg class="rail-pin-glyph rail-pin-on" viewBox="0 0 24 24" width="16" height="16" aria-hidden="true"><path fill="currentColor" d="M9 4h6l-1 6 3 3H7l3-3-1-6z"/><path fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" d="M12 13v7"/></svg>';
let railLeaveTimer = 0;
let teamPopOpen = false;
function deskRailOn() {
  return (
    document.documentElement.classList.contains("in-app") &&
    !isPhone() &&
    !isHoursPage() &&
    !isClient()
  );
}
function railPinned() {
  // Claude desktop SoT: full open rail by default; unpin → slim 64px.
  const v = localStorage.getItem(RAIL_PIN_KEY);
  if (v == null) return true;
  return v === "1";
}
function setRailPinned(on) {
  localStorage.setItem(RAIL_PIN_KEY, on ? "1" : "0");
  clearTimeout(railLeaveTimer);
  syncRailChrome();
}
function setRailFlyout(on) {
  if (!deskRailOn()) {
    document.documentElement.classList.remove("rail-open");
    return;
  }
  if (railPinned()) {
    document.documentElement.classList.add("rail-open");
    return;
  }
  document.documentElement.classList.toggle("rail-open", Boolean(on));
}
function collapseRailFlyout() {
  if (!deskRailOn() || railPinned()) return;
  if (phoneSettingsOpen()) return;
  setRailFlyout(false);
}
function syncRailChrome() {
  const root = document.documentElement;
  const on = deskRailOn();
  const pinned = on && railPinned();
  root.classList.toggle("rail-slim", on);
  root.classList.toggle("rail-pinned", pinned);
  if (!on) {
    clearTimeout(railLeaveTimer);
    root.classList.remove("rail-open");
  } else if (pinned) {
    clearTimeout(railLeaveTimer);
    root.classList.add("rail-open");
  }
  const pin = $("railPin");
  if (pin) {
    pin.hidden = !on;
    const pressed = pinned;
    pin.setAttribute("aria-pressed", pressed ? "true" : "false");
    pin.setAttribute("data-tip", pressed ? "Unpin sidebar" : "Pin sidebar open");
    pin.setAttribute("aria-label", pressed ? "Unpin sidebar" : "Pin sidebar open");
    pin.classList.toggle("is-on", pressed);
    const wantOn = pressed ? "1" : "0";
    if (pin.dataset.pinGlyph !== wantOn) {
      pin.dataset.pinGlyph = wantOn;
      pin.innerHTML = pressed ? RAIL_PIN_SVG_ON : RAIL_PIN_SVG_OFF;
    }
  }
  const side = $("sidebar");
  if (side) {
    side.dataset.rail = on ? (pinned ? "pinned" : root.classList.contains("rail-open") ? "open" : "slim") : "off";
  }
}
function phoneBoardOn() {
  // Hard off on the client — live must keep the proven full-width phone-queue.
  // Server flag stays for canary experiments only; do not trust it to flip the list.
  return false;
}
function adoptVersionFeatures(pack) {
  if (!pack || typeof pack !== "object") return;
  const boot = bootFlags() || {};
  const canary = Boolean(pack.canary) || Boolean(boot.canary);
  const published = Boolean(pack.published) || Boolean(boot.published);
  // Local canary pinless OR published Cursor-open (no board PIN form).
  const pinless = Boolean(pack.pinless) || Boolean(boot.pinless);
  const cursorOpen = Boolean(pack.cursorOpen) || Boolean(boot.cursorOpen) || published;
  state.features = {
    ...state.features,
    phoneBoard: Boolean(pack.phoneBoard),
    pinless,
    canary,
    published,
    cursorOpen,
  };
}
function isPinlessLogin() {
  // UI: skip board PIN form for local pinless OR published Cursor-open.
  // The published phone host is already behind Grok Build sign-in.
  if (isCursorAppHost()) return true;
  const boot = bootFlags();
  if (boot?.pinless || boot?.cursorOpen) return true;
  if (state.features?.pinless || state.features?.cursorOpen) return true;
  // Local canary port only (not published hostnames).
  const port = String(location.port || "");
  return (port === "43161" || port === "43191") && !state.features?.published;
}
// Apply inlined canary boot immediately (before /api/version).
if (bootFlags()) adoptVersionFeatures(bootFlags());
function navOpen() {
  return document.documentElement.classList.contains("nav-open");
}
function setNavOpen(on) {
  document.documentElement.classList.toggle("nav-open", Boolean(on));
  const scrim = $("navScrim");
  if (scrim) {
    scrim.hidden = !on;
    scrim.classList.toggle("show", Boolean(on));
  }
  const btn = $("phoneMenu");
  if (btn) btn.setAttribute("aria-expanded", on ? "true" : "false");
  if (!on) setPhoneSettingsOpen(false);
}
function phoneSettingsOpen() {
  // P5 keeps Sound / Pings / Sign out on the boards sheet — no separate gear pop.
  return false;
}
function setPhoneSettingsOpen(on) {
  const pop = $("phoneSettingsPop");
  const btn = $("phoneSettingsBtn");
  if (!pop) return;
  if (!$("phoneSettingsBtn")) {
    pop.hidden = false;
    return;
  }
  pop.hidden = !on;
  if (btn) btn.setAttribute("aria-expanded", on ? "true" : "false");
}
let phoneSeatPickRole = "";
function phoneSeatSheetHtml() {
  if (!canDeskHop()) return "";
  const roles = previewSeatRoles();
  if (!roles.length) return "";
  const cur = state.session?.seatId || state.roleId || "";
  const curPerson = (state.db?.people || []).find((p) => p.id === cur);
  const curRole = curPerson && DESK_HOP_ROLES.includes(curPerson.role) ? curPerson.role : "";
  const rows = roles
    .map((row) => {
      const on = row.role === curRole;
      const multi = row.people.length > 1;
      const who = multi ? `${row.people.length} seats` : shortPersonName(row.people[0]?.name || "");
      const mono = multi ? seatMonoHtml(row.role) : personMonoHtml(row.people[0]);
      const people =
        multi && phoneSeatPickRole === row.role
          ? row.people
              .map((p) => {
                const picked = p.id === cur;
                return `<button type="button" class="phone-seat-row is-person${picked ? " is-on" : ""}" data-phone-seat-id="${escapeHtml(p.id)}">${personMonoHtml(p)}<span class="phone-seat-name">${escapeHtml(shortPersonName(p.name))}</span><span aria-hidden="true">${picked ? "✓" : ""}</span></button>`;
              })
              .join("")
          : "";
      return `<button type="button" class="phone-seat-row${on ? " is-on" : ""}" data-phone-seat-role="${escapeHtml(row.role)}">${mono}<span class="phone-seat-name">${escapeHtml(who)}</span><span aria-hidden="true">${on ? "✓" : multi ? "›" : ""}</span></button>${people}`;
    })
    .join("");
  return `<p class="phone-sheet-kicker">Seat · canary</p><div class="phone-sheet-card">${rows}</div>`;
}
function paintSideSettingsFoot() {
  const foot = $("sideFoot");
  if (!foot) return;
  if (!document.documentElement.classList.contains("in-app")) {
    foot.innerHTML = "";
    return;
  }
  // Calm · Brand S5: desktop Sound / Pings / Sign out live in the avatar menu —
  // sidebar gear stays phone-only (`#phoneSettingsBtn`).
  if (!isPhone()) {
    foot.innerHTML = "";
    return;
  }
  const p = me();
  const soundOn = soundPrefs.on && soundPrefs.volume > 0;
  const pingsOn = pushIsOn();
  const whoName = shortPersonName(whoLabel(p) || p?.name || "");
  foot.innerHTML = `
      <div class="phone-foot-bar">
        <div class="phone-sheet-grab" aria-hidden="true"></div>
        <div class="phone-who" data-desk-hide="1">${personMonoHtml(p, p?.role === "finance" ? "DL" : null)}<span>${escapeHtml(whoName)}</span></div>
        <strong class="phone-boards-title">Boards</strong>
      </div>
      ${phoneSeatSheetHtml()}
      <p class="phone-sheet-kicker">This phone</p>
      <div class="phone-sheet-card phone-settings-pop" id="phoneSettingsPop">
        <div class="phone-toggle" id="phonePingsRow">
          <div class="phone-toggle-copy"><strong>Pings</strong></div>
          <button type="button" class="ios-switch${pingsOn ? " is-on" : ""}" id="phonePings" role="switch" aria-checked="${pingsOn ? "true" : "false"}" aria-label="Pings"></button>
        </div>
        <div class="phone-toggle" id="phoneSoundRow">
          <div class="phone-toggle-copy"><strong>Sound</strong></div>
          <button type="button" class="ios-switch${soundOn ? " is-on" : ""}" id="phoneSound" role="switch" aria-checked="${soundOn ? "true" : "false"}" aria-label="Sound"></button>
        </div>
        ${
          pingsOn
            ? `<button type="button" class="phone-settings-link" id="phoneTestPing">Test ping</button>`
            : ""
        }
        <button type="button" class="phone-settings-link" id="phoneHowItWorks">How it works</button>
        <button type="button" class="nav-item phone-signout" id="phoneSignOut">Sign out</button>
      </div>`;
  const toggleSound = () => {
    soundPrefs.on = !soundPrefs.on;
    if (soundPrefs.on && soundPrefs.volume <= 0) soundPrefs.volume = 0.7;
    saveSoundPrefs();
    unlockNoticeSound();
    if (soundPrefs.on) playNoticeSound({ preview: true });
    paintSideSettingsFoot();
  };
  $("phoneSettingsPop")?.addEventListener("click", (e) => e.stopPropagation());
  foot.querySelectorAll("[data-phone-seat-role]").forEach((btn) => {
    btn.addEventListener("click", (e) => {
      e.stopPropagation();
      const role = btn.dataset.phoneSeatRole;
      const row = previewSeatRoles().find((r) => r.role === role);
      if (!row) return;
      if (row.people.length === 1) {
        switchPreviewSeat(row.people[0].id);
        setNavOpen(false);
      } else {
        phoneSeatPickRole = phoneSeatPickRole === role ? "" : role;
        paintSideSettingsFoot();
      }
    });
  });
  foot.querySelectorAll("[data-phone-seat-id]").forEach((btn) => {
    btn.addEventListener("click", (e) => {
      e.stopPropagation();
      switchPreviewSeat(btn.dataset.phoneSeatId);
      phoneSeatPickRole = "";
      setNavOpen(false);
    });
  });
  $("phoneSound")?.addEventListener("click", (e) => {
    e.stopPropagation();
    toggleSound();
  });
  $("phoneSoundRow")?.addEventListener("click", (e) => {
    if (e.target.closest("#phoneSound")) return;
    toggleSound();
  });
  $("phonePings")?.addEventListener("click", (e) => {
    e.stopPropagation();
    onPingsToggle();
  });
  $("phonePingsRow")?.addEventListener("click", (e) => {
    if (e.target.closest("#phonePings")) return;
    onPingsToggle();
  });
  $("phoneTestPing")?.addEventListener("click", () => {
    setNavOpen(false);
    setPhoneSettingsOpen(false);
    sendTestPing().then((result) => {
      if (result.sent) playNoticeSound({ preview: true });
      toast(testPingToast(result));
    });
  });
  $("phoneHowItWorks")?.addEventListener("click", () => {
    setNavOpen(false);
    state.view = "guide";
    render();
  });
  $("phoneSignOut")?.addEventListener("click", () => signOutNow($("phoneSignOut")));
  syncPhoneSheetOrder();
}
function syncPhoneSheetOrder() {
  if (!document.documentElement.classList.contains("in-app") || !isPhone()) return;
  const side = $("sidebar");
  if (!side) return;
  side.querySelectorAll(":scope > .phone-foot-bar").forEach((el) => el.remove());
}
function clientOf(t) {
  const raw = String(t?.clientId || "").toLowerCase();
  if (raw === "slotomania") return "slotomania";
  if (raw === "playtika" || raw === "playtica") return "playtika";
  if (raw === "superplay") return "superplay";
  // Durable hints when clientId was lost — never show SL / SGH cards on SuperPlay.
  const line = String(t?.line || "").trim().toUpperCase().replace(/-/g, "_");
  if (line === "SL") return "slotomania";
  if (line === "SGH" || line === "SGH_RD" || line === "SGHRD" || line.startsWith("SGH")) return "playtika";
  if (line === "JPT" || line.startsWith("JPT")) return "playtika";
  const name = String(t?.name || "").trim().toUpperCase();
  if (name.startsWith("SL-") || name.startsWith("SL_") || name.startsWith("SL ")) return "slotomania";
  if (name.startsWith("SGH") || name.startsWith("JPT")) return "playtika";
  return "superplay";
}
function isSlotomania(t) {
  return clientOf(t) === "slotomania";
}
function isPlaytika(t) {
  return clientOf(t) === "playtika";
}
function taskLine(t) {
  if (isSlotomania(t)) return t.line === "PL" ? "SL" : t.line || "SL";
  if (isPlaytika(t)) {
    const raw = String(t.line || "").trim().toUpperCase().replace(/-/g, "_");
    if (raw === "JPT" || raw.startsWith("JPT")) return "JPT";
    if (raw === "SGH" || raw === "SGH_RD" || raw === "SGHRD" || raw.startsWith("SGH")) return "SGH";
    // Monday ids / blank / leftover SuperPlay DD·DX → default SGH so the pill is never empty.
    if (!raw || ["DD", "DX", "DS", "DM"].includes(raw)) return "SGH";
    return raw;
  }
  return t.line;
}
function boardLines(tasks) {
  const rows = tasks || monthTasks();
  const cid = activeClientId();
  const lines =
    cid === "slotomania" ? ["SL"] : cid === "playtika" ? ["SGH", "JPT"] : ["DX", "DD"];
  for (const t of rows) {
    const line = taskLine(t);
    if (line && !lines.includes(line)) lines.push(line);
  }
  return lines;
}
function studioMonthTasks() {
  return (state.db.tasks || []).filter((t) => taskMonth(t) === state.month);
}
function dirNavLabel(key) {
  const id = String(key || "").toLowerCase();
  if (id === "playables") return "Playables";
  if (id === "mgx") return "MGX";
  return id ? id.toUpperCase() : "MGX";
}
function clientNavShape(row) {
  if (!row || !row.id) return null;
  const dirs = (row.directions || []).map((d) => {
    if (typeof d === "string") return { id: d, label: dirNavLabel(d) };
    const id = String(d?.id || "").toLowerCase();
    return { id, label: d?.label || dirNavLabel(id) };
  }).filter((d) => d.id);
  return {
    id: String(row.id),
    label: row.label || row.id,
    path: row.path || `/${row.id}`,
    directions: dirs.length ? dirs : [{ id: "mgx", label: "MGX" }],
    driveRoot: row.driveRoot || "",
    driveDocs: row.driveDocs || "",
    driveCalc: row.driveCalc || "",
    money: row.money || "",
    email: row.email || "",
    builtin: Boolean(row.builtin),
    archived: Boolean(row.archived),
    clientWaitLimitDays: row.clientWaitLimitDays == null || row.clientWaitLimitDays === "" ? "" : row.clientWaitLimitDays,
  };
}
function builtinClientLabel(id) {
  if (id === "playtika") return "Playtika";
  if (id === "slotomania") return "Slotomania";
  if (id === "superplay") return "SuperPlay";
  return id || "SuperPlay";
}
function builtinClientShape(id) {
  const cid = String(id || "superplay").toLowerCase();
  const directions =
    cid === "slotomania"
      ? [{ id: "playables", label: "Playables" }]
      : cid === "playtika"
        ? [{ id: "mgx", label: "MGX" }]
        : [
            { id: "mgx", label: "MGX" },
            { id: "playables", label: "Playables" },
          ];
  return {
    id: cid,
    label: builtinClientLabel(cid),
    path: `/${cid}`,
    directions,
    driveRoot: "",
    driveDocs: "",
    driveCalc: "",
    money: cid === "playtika" ? "prepaid_hours" : cid === "slotomania" ? "quote_po" : "month_end",
    email: "",
    builtin: true,
    archived: false,
    clientWaitLimitDays: "",
  };
}
function liveClients() {
  // Prefer SYSTEM registry (SPECS + cabinets). Fallback: local cabinet merge.
  const fromReg = (state.clientRegistry || [])
    .map(clientNavShape)
    .filter((c) => c && !c.archived);
  if (fromReg.length) return fromReg;
  const local = localCabinetList()
    .map(clientNavShape)
    .filter((c) => c && !c.archived);
  if (local.length) return local;
  // Client door has no studio registry — expose only their board.
  // Do NOT call isClient()/me()/pathClientId() here: login runs before state.db
  // exists, and pathClientId reads liveClients (recurse).
  const sessionRole = String(state.session?.role || "");
  if (sessionRole === "client" || isHoursPage()) {
    let id = String(state.session?.clientId || "").toLowerCase();
    if (!id) {
      if (/\/slotomania\/?$/.test(location.pathname)) id = "slotomania";
      else if (/\/playtika\/?$/.test(location.pathname)) id = "playtika";
      else if (/\/superplay\/?$/.test(location.pathname)) id = "superplay";
      else id = "superplay";
    }
    return [builtinClientShape(id)];
  }
  return local;
}
function clientMeta(id) {
  const want = String(id || "").toLowerCase();
  const hit = liveClients().find((c) => c.id === want);
  if (hit) return hit;
  const first = liveClients()[0];
  if (first && (!want || want === first.id)) return first;
  if (want === "superplay" || want === "playtika" || want === "slotomania") {
    return builtinClientShape(want);
  }
  return (
    first ||
    builtinClientShape(want || "superplay")
  );
}
function clientDirections(c) {
  return (c?.directions || []).map((d) =>
    typeof d === "string" ? { id: d, label: dirNavLabel(d) } : d
  );
}
async function refreshClientRegistry({ quiet } = {}) {
  if (state.previewMode || !apiAlive()) {
    state.clientRegistry = localCabinetList();
    return state.clientRegistry;
  }
  // Prefer session.role — isClient()/me() need state.db and break during login.
  if (String(state.session?.role || "") === "client" || isHoursPage()) {
    // Client door only needs their own board — registry is studio-scoped.
    let id = String(state.session?.clientId || "").toLowerCase();
    if (!id) {
      if (/\/slotomania\/?$/.test(location.pathname)) id = "slotomania";
      else if (/\/playtika\/?$/.test(location.pathname)) id = "playtika";
      else if (/\/superplay\/?$/.test(location.pathname)) id = "superplay";
      else id = "superplay";
    }
    if (!state.clientRegistry?.length) {
      state.clientRegistry = [builtinClientShape(id)];
    }
    return state.clientRegistry;
  }
  if (state.clientRegistryLoading) return state.clientRegistry || [];
  state.clientRegistryLoading = true;
  try {
    const ym = encodeURIComponent(state.month || "");
    const out = await api(`/api/system/registry?month=${ym}`);
    if (out?.error) {
      if (!quiet) toast(out.error);
      if (!state.clientRegistry?.length) state.clientRegistry = localCabinetList();
      return state.clientRegistry;
    }
    state.clientRegistry = out.clients || [];
    return state.clientRegistry;
  } catch (_) {
    if (!state.clientRegistry?.length) state.clientRegistry = localCabinetList();
    return state.clientRegistry;
  } finally {
    state.clientRegistryLoading = false;
  }
}
function canSeeClient(c) {
  if (isFinance()) return true;
  return clientDirections(c).some((d) => canSeeDirection(d.id));
}
function clientMark(id) {
  const key = String(id || "");
  if (key === "superplay") return "SP";
  if (key === "playtika") return "PT";
  if (key === "slotomania") return "SL";
  return String(clientMeta(key).label || key).slice(0, 2).toUpperCase();
}
function monthClientTaskCount(cid) {
  const mine = isPerformer() && !isFinance() && me().role !== "manager";
  // Count that client's month, not the board currently open. monthTasks() is scoped
  // to activeClientId(), so a performer on SuperPlay would otherwise see 0 for Slotomania
  // and the sidebar would hide a board they still work.
  return (state.db.tasks || []).filter((t) => {
    if (taskMonth(t) !== state.month || clientOf(t) !== cid) return false;
    if (!mine) return true;
    if (isDesigner() && t.assigneeId !== me().id && t.motionId !== me().id && !helpedOn(t, me().id)) return false;
    if ((isArtDirector() || isProgrammer()) && !onMyPlayable(t)) return false;
    if (isTeamLead() && !leadCanSeeTask(t)) return false;
    return true;
  }).length;
}
function monthClientOpenCount(cid) {
  const mine = isPerformer() && !isFinance() && me().role !== "manager";
  const client = liveClients().find((c) => c.id === cid) || clientMeta(cid);
  const dirs = new Set(clientDirections(client).filter((d) => isFinance() || canSeeDirection(d.id)).map((d) => d.id));
  return (state.db.tasks || []).filter((t) => {
    if (taskMonth(t) !== state.month || clientOf(t) !== cid) return false;
    if (t.studioStatus === "closed") return false;
    if (dirs.size && !dirs.has(directionOf(t))) return false;
    if (!mine) return true;
    if (isDesigner() && t.assigneeId !== me().id && t.motionId !== me().id && !helpedOn(t, me().id)) return false;
    if ((isArtDirector() || isProgrammer()) && !onMyPlayable(t)) return false;
    if (isTeamLead() && !leadCanSeeTask(t)) return false;
    return true;
  }).length;
}
function clientHasMyWork(cid) {
  return monthClientTaskCount(cid) > 0;
}
function taskInMyLane(t) {
  const mine = isPerformer() && !isFinance() && me().role !== "manager";
  if (!mine) return true;
  if (isDesigner() && t.assigneeId !== me().id && t.motionId !== me().id && !helpedOn(t, me().id)) return false;
  if ((isArtDirector() || isProgrammer()) && !onMyPlayable(t)) return false;
  if (isTeamLead() && !leadCanSeeTask(t)) return false;
  return true;
}
function directionOpenCount(cid, dirId) {
  const want = String(dirId || "").toLowerCase();
  return (state.db?.tasks || []).filter((t) => {
    if (taskMonth(t) !== state.month || clientOf(t) !== cid) return false;
    if (directionOf(t) !== want) return false;
    if (!isBoardActive(t)) return false;
    return taskInMyLane(t);
  }).length;
}
function busierDirection(cid, dirs) {
  const list = Array.isArray(dirs) ? dirs.filter((d) => d && d.id) : [];
  if (!list.length) return "";
  let saved = "";
  try {
    saved = localStorage.getItem(`lg-last-dir:${cid}`) || state.direction || "";
  } catch (e) {
    saved = state.direction || "";
  }
  let bestId = list[0].id;
  let bestN = -1;
  for (const d of list) {
    const n = directionOpenCount(cid, d.id);
    if (n > bestN) {
      bestN = n;
      bestId = d.id;
    } else if (n === bestN && n > 0 && d.id === saved) {
      bestId = d.id;
    }
  }
  return bestId;
}
function firstWorkBoard() {
  const clients = liveClients().filter(canSeeClient);
  for (const c of clients) {
    const dirs = clientDirections(c).filter((d) => isFinance() || canSeeDirection(d.id));
    if (!dirs.length) continue;
    const open = dirs.reduce((sum, d) => sum + directionOpenCount(c.id, d.id), 0);
    if (open > 0) return { clientId: c.id, direction: busierDirection(c.id, dirs) };
  }
  for (const c of clients) {
    const dirs = clientDirections(c).filter((d) => isFinance() || canSeeDirection(d.id));
    if (!dirs.length) continue;
    return { clientId: c.id, direction: busierDirection(c.id, dirs) || dirs[0].id };
  }
  return null;
}
/** After login /me: land on the first client+line with work this month, on the busier direction. */
function adoptWorkBoard() {
  try {
    const hit = firstWorkBoard();
    if (!hit) {
      syncBoardClient();
      return;
    }
    setBoardClient(hit.clientId);
    if (hit.direction) {
      state.direction = hit.direction;
      localStorage.setItem(DIR_KEY, hit.direction);
      rememberDir(hit.clientId, hit.direction);
    }
  } catch (err) {
    console.warn("adoptWorkBoard", err);
    try {
      syncBoardClient();
    } catch (_) {}
  }
}
function boardHeading() {
  const c = clientMeta(activeClientId());
  if (state.view === "team") return "Settings · Team";
  if (state.view === "crew") return "Settings · Crew";
  // Calm · Brand S2: Month / Payouts / Bank share the page title "Money".
  if (state.view === "payouts" || state.view === "ownerFinance" || state.view === "close" || state.view === "overview") {
    return "Money";
  }
  if (state.view === "cabinets") {
    return state.cabinetsScope === "all" ? "Settings · Clients" : `${c.label} · Settings`;
  }
  if (state.view === "report") return "Hours";
  if (state.view === "inbox") return "For you";
  const dir = state.direction === "playables" ? "Playables" : "MGX";
  // Phone hides the MGX/Playables pill — keep direction in the title there.
  // Desktop already has the pill, so the title is just the client name (avoids "Playabl…").
  if (isPhone()) return `${c.label} · ${dir}`;
  return c.label;
}
function pathClientId() {
  const path = String(location.pathname || "").replace(/\/$/, "") || "/";
  if (/\/hours\/?$/.test(location.pathname)) return "superplay";
  const fromReg = (state.clientRegistry || []).find((c) => {
    const p = String(c.path || `/${c.id}`).replace(/\/$/, "") || "/";
    return p === path;
  });
  if (fromReg) return fromReg.id;
  const fromLive = liveClients().find((c) => {
    const p = String(c.path || `/${c.id}`).replace(/\/$/, "") || "/";
    return p === path;
  });
  if (fromLive) return fromLive.id;
  // Legacy URL aliases before registry has loaded.
  if (/\/slotomania\/?$/.test(location.pathname)) return "slotomania";
  if (/\/playtika\/?$/.test(location.pathname)) return "playtika";
  if (/\/superplay\/?$/.test(location.pathname)) return "superplay";
  return "";
}
function sessionClientId() {
  const raw = String(state.session?.clientId || "").toLowerCase();
  if (raw) {
    if (liveClients().some((c) => c.id === raw)) return raw;
    if ((state.clientRegistry || []).some((c) => c.id === raw && !c.archived)) return raw;
    const cabinets = state.db?.meta?.clientCabinets || {};
    if (cabinets[raw] && !cabinets[raw].archived) return raw;
  }
  const email = String(state.session?.email || "").toLowerCase();
  const byEmail = (state.clientRegistry || []).find(
    (c) => String(c.email || "").toLowerCase() === email,
  );
  if (byEmail) return byEmail.id;
  if (email.includes("slotomania")) return "slotomania";
  if (email.includes("playtika") || email.includes("playtica")) return "playtika";
  if (email.includes("superplay")) return "superplay";
  return "";
}
function knownClientId(raw) {
  const id = String(raw || "").toLowerCase();
  if (!id) return liveClients()[0]?.id || "superplay";
  if (liveClients().some((c) => c.id === id)) return id;
  if ((state.clientRegistry || []).some((c) => c.id === id && !c.archived)) return id;
  const cabinets = state.db?.meta?.clientCabinets || {};
  if (cabinets[id] && !cabinets[id].archived) return id;
  // Client door often has an empty registry — still trust session/URL builtins.
  if (id === "superplay" || id === "playtika" || id === "slotomania") return id;
  return liveClients()[0]?.id || "superplay";
}
function activeClientId() {
  if (isClient() && !isFinance()) return knownClientId(sessionClientId() || pathClientId());
  if (state.view === "report") return knownClientId(state.hoursClient);
  return knownClientId(state.boardClient);
}
function setBoardClient(id) {
  if (deferCardLeave(() => setBoardClient(id))) return;
  const next = knownClientId(id);
  const switched = next !== state.boardClient;
  if (switched) {
    state.ptBankOpen = false;
    state.designerFilter = "";
    state.hoursDir = "";
    state.hoursDone = false;
    state.slPack = null;
  }
  state.boardClient = next;
  localStorage.setItem(CLIENT_KEY, next);
  const dirs = clientDirections(clientMeta(next));
  if (!dirs.some((d) => d.id === state.direction)) {
    state.direction = dirs[0]?.id || "playables";
    localStorage.setItem(DIR_KEY, state.direction);
  }
  if (switched) adoptPreferredMonth(next);
}
function syncBoardClient() {
  const cur = clientMeta(activeClientId());
  if (canSeeClient(cur) && clientDirections(cur).some((d) => canSeeDirection(d.id))) {
    if (!canSeeDirection(state.direction)) {
      const next = clientDirections(cur).find((d) => canSeeDirection(d.id));
      if (next) {
        state.direction = next.id;
        localStorage.setItem(DIR_KEY, next.id);
      }
    }
    return;
  }
  const first = liveClients().find(canSeeClient);
  if (!first) return;
  state.boardClient = first.id;
  localStorage.setItem(CLIENT_KEY, first.id);
  const next = clientDirections(first).find((d) => canSeeDirection(d.id));
  if (next) {
    state.direction = next.id;
    localStorage.setItem(DIR_KEY, next.id);
  }
}
function isHoursView() {
  return isClient() || isHoursPage() || (isFinance() && state.view === "report");
}
function clientLink(id) {
  const cid = id || activeClientId();
  return `${location.origin}${clientMeta(cid).path}`;
}
function studioAccounts() {
  return ACCOUNTS.filter((a) => a.lockRole !== "client");
}
function isStudioHost() {
  return (
    isLocalHost() ||
    isTunnelHost() ||
    document.documentElement.classList.contains("studio-host") ||
    window.__lgStudioApi === true
  );
}
function markStudioApi(pack) {
  document.documentElement.classList.add("studio-host");
  window.__lgStudioApi = true;
  if (pack && typeof pack === "object") adoptVersionFeatures(pack);
}
function probeStudioApi() {
  // Prefer /api/version (carries phoneBoard + mirror flags). /health is a short fallback.
  return fetch("/api/version", { cache: "no-store" })
    .then((r) => (r.ok ? r.json() : null))
    .then((j) => {
      if (j && j.ok) {
        markStudioApi(j);
        return true;
      }
      return false;
    })
    .catch(() => false)
    .then((ok) => {
      if (ok || window.__lgStudioApi) return;
      return fetch("/health", { cache: "no-store" })
        .then((r) => (r.ok ? r.json() : null))
        .then((j) => {
          if (j && j.ok) markStudioApi(j);
        })
        .catch(() => {});
    });
}
function readSession() {
  try {
    const raw = localStorage.getItem(SESSION_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}
function writeSession(session) {
  state.session = session;
  if (session) localStorage.setItem(SESSION_KEY, JSON.stringify(session));
  else localStorage.removeItem(SESSION_KEY);
}
function accountByEmail(email) {
  return ACCOUNTS.find((a) => a.email === email);
}
function seatPeople(account) {
  const people = state.db?.people || [];
  if (!account) return [];
  if (account.lockRole) return people.filter((p) => p.role === account.lockRole);
  return people.filter((p) => p.role === "teamlead" || p.role === "designer");
}
function applySession(session) {
  const seatId = session?.seatId || session?.personId;
  const people = state.db?.people || [];
  const seat = people.find((p) => p.id === seatId);
  if (!seat) {
    writeSession(null);
    return false;
  }
  if (session?.role && seat.role !== session.role) {
    writeSession(null);
    return false;
  }
  state.roleId = seat.id;
  const email = session.email || seat.email || "";
  const clientId =
    session.clientId ||
    (String(email).includes("slotomania")
      ? "slotomania"
      : String(email).includes("playtika") || String(email).includes("playtica")
        ? "playtika"
        : String(email).includes("superplay")
          ? "superplay"
          : "");
  state.session = {
    email,
    seatId: seat.id,
    role: seat.role,
    clientId,
  };
  if (session?.homeRole) state.session.homeRole = session.homeRole;
  if (session?.homeSeatId) state.session.homeSeatId = session.homeSeatId;
  if (session?.preview) state.session.preview = true;
  writeSession(state.session);
  return true;
}
function enterStudio() {
  document.documentElement.classList.add("in-app");
  $("loginGate").hidden = true;
  document.title = isHoursPage()
    ? `${clientMeta(activeClientId()).label} — Lisenbart Board`
    : state.previewMode
      ? "Lisenbart Board · Preview"
      : "Lisenbart Board";
  if (!state.previewMode) {
    startLiveSync();
    unlockNoticeSound();
    startPush();
  }
  syncRailChrome();
  paintDeskHop();
}
function canDeskHop() {
  if (state.previewMode) return true;
  // Local pinless / published canary: hop any studio role without sign-out.
  if (isPinlessLogin() && !isClient() && !isHoursPage()) return true;
  if (String(state.session?.homeRole || "") === "finance") return true;
  return isFinance();
}
const DESK_HOP_ROLES = ["finance", "manager", "teamlead", "designer", "art_director", "programmer"];
const deskHopMemory = Object.create(null);
/** "" | "roles" | role id when picking a person under that role */
let deskHopMenuRole = "";
let deskHopOutsideBound = false;
let deskHopOutsideTimer = 0;
const DESK_HOP_ROLES_MENU = "roles";
function shortPersonName(name) {
  const raw = String(name || "").trim();
  if (!raw) return "Seat";
  return raw.split(/\s+/)[0];
}
function previewSeatRoles() {
  const people = (state.db?.people || []).filter((p) => p && DESK_HOP_ROLES.includes(p.role));
  const out = [];
  for (const role of DESK_HOP_ROLES) {
    const rows = people.filter((p) => p.role === role);
    if (!rows.length) continue;
    const door = STUDIO_ROLES.find((r) => r.role === role);
    out.push({
      role,
      label: door?.label || JOB_BADGE[role]?.code || role,
      blurb: door?.blurb || ROLE_LABEL[role] || role,
      people: rows,
    });
  }
  return out;
}
/** @deprecated kept for older tests — first seat per role */
function previewSeatChoices() {
  return previewSeatRoles().map((row) => {
    const person = row.people[0];
    return {
      id: person.id,
      role: row.role,
      label: row.label,
      title: `${row.blurb}${person.name ? ` · ${person.name}` : ""}`,
      name: person.name || "",
    };
  });
}
function rememberDeskHopSeat(person) {
  if (!person?.id || !person.role) return;
  deskHopMemory[person.role] = person.id;
  try {
    sessionStorage.setItem(`lg-desk-hop:${person.role}`, person.id);
  } catch (_) {
    /* ignore */
  }
}
function forgetDeskHopSeat(role, personId) {
  if (role && deskHopMemory[role] === personId) delete deskHopMemory[role];
  if (!role) {
    for (const key of Object.keys(deskHopMemory)) {
      if (deskHopMemory[key] === personId) delete deskHopMemory[key];
    }
  }
  try {
    if (role) {
      if (sessionStorage.getItem(`lg-desk-hop:${role}`) === personId) {
        sessionStorage.removeItem(`lg-desk-hop:${role}`);
      }
    } else {
      for (const key of DESK_HOP_ROLES) {
        if (sessionStorage.getItem(`lg-desk-hop:${key}`) === personId) {
          sessionStorage.removeItem(`lg-desk-hop:${key}`);
        }
      }
    }
  } catch (_) {
    /* ignore */
  }
}
function pruneDeskHopMemory(people) {
  const live = new Set((people || []).map((p) => p.id));
  for (const role of Object.keys(deskHopMemory)) {
    if (!live.has(deskHopMemory[role])) delete deskHopMemory[role];
  }
  try {
    for (const role of DESK_HOP_ROLES) {
      const want = sessionStorage.getItem(`lg-desk-hop:${role}`) || "";
      if (want && !live.has(want)) sessionStorage.removeItem(`lg-desk-hop:${role}`);
    }
  } catch (_) {
    /* ignore */
  }
}
function recalledDeskHopSeat(role, people) {
  let want = deskHopMemory[role] || "";
  if (!want) {
    try {
      want = sessionStorage.getItem(`lg-desk-hop:${role}`) || "";
    } catch (_) {
      want = "";
    }
  }
  const hit = people.find((p) => p.id === want);
  if (hit) return hit;
  if (want) forgetDeskHopSeat(role, want);
  return people[0] || null;
}
function deskHopHomeSeat(people) {
  const list = people || state.db?.people || [];
  const homeId = state.session?.homeSeatId || "";
  const home =
    list.find((p) => p.id === homeId) ||
    list.find((p) => p.role === "finance") ||
    list.find((p) => DESK_HOP_ROLES.includes(p.role));
  return home || null;
}
let deskHopRepairing = false;
/** If the hopped seat/role vanished from people, fall back home (DL). */
async function repairDeskHopSeat() {
  if (deskHopRepairing || !canDeskHop()) return false;
  const people = state.db?.people || [];
  pruneDeskHopMemory(people);
  const curId = state.session?.seatId || state.roleId || "";
  if (!curId) return false;
  const cur = people.find((p) => p.id === curId);
  if (cur && DESK_HOP_ROLES.includes(cur.role)) return false;
  forgetDeskHopSeat(cur?.role || "", curId);
  if (deskHopMenuRole && !people.some((p) => p.role === deskHopMenuRole)) {
    closeDeskHopMenu();
  }
  const home = deskHopHomeSeat(people);
  if (!home?.id || home.id === curId) {
    closeDeskHopMenu();
    return false;
  }
  deskHopRepairing = true;
  try {
    await switchPreviewSeat(home.id);
  } finally {
    deskHopRepairing = false;
  }
  return true;
}
function deskHopMenuEl() {
  const hop = $("deskHop");
  if (!hop) return null;
  let menu = $("deskHopMenu");
  if (!menu) {
    menu = document.createElement("div");
    menu.id = "deskHopMenu";
    menu.className = "desk-hop-menu";
    menu.setAttribute("role", "menu");
    // pointerup + delegation survives live-sync re-fills of the menu items.
    menu.addEventListener("pointerup", onDeskHopMenuPointerUp);
    hop.appendChild(menu);
  }
  if (isPhone() && menu.parentElement !== document.body) document.body.appendChild(menu);
  else if (!isPhone() && menu.parentElement !== hop) hop.appendChild(menu);
  return menu;
}
function onDeskHopMenuPointerUp(ev) {
  if (ev.button != null && ev.button !== 0) return;
  const menu = $("deskHopMenu");
  if (!menu || menu.hidden || !menu.contains(ev.target)) return;
  // Calm · Brand S5 / FIX2 §1 — Sound / Pings / Sign out live in the avatar menu.
  const soundSw = ev.target.closest?.("#deskHopSound");
  if (soundSw) {
    ev.preventDefault();
    ev.stopPropagation();
    soundPrefs.on = !soundPrefs.on;
    if (soundPrefs.on && soundPrefs.volume <= 0) soundPrefs.volume = 0.7;
    saveSoundPrefs();
    unlockNoticeSound();
    if (soundPrefs.on) playNoticeSound({ preview: true });
    openDeskHopRolesMenu();
    return;
  }
  const pingsSw = ev.target.closest?.("#deskHopPings");
  if (pingsSw) {
    ev.preventDefault();
    ev.stopPropagation();
    if (pushIsOn()) {
      try {
        localStorage.setItem(PUSH_SKIP_KEY, "1");
        localStorage.removeItem(PUSH_OK_KEY);
      } catch (_) {}
      openDeskHopRolesMenu();
      paintSideSettingsFoot();
      return;
    }
    try {
      localStorage.removeItem(PUSH_SKIP_KEY);
    } catch (_) {}
    // Reuse the existing Allow notices flow (same as phone / push hint).
    closeDeskHopMenu();
    const hint = $("pushHint");
    if (hint) hint.hidden = false;
    $("pushAllow")?.click?.();
    return;
  }
  const sign = ev.target.closest?.("#deskHopSignOut");
  if (sign) {
    ev.preventDefault();
    ev.stopPropagation();
    closeDeskHopMenu();
    signOutNow(sign);
    return;
  }
  const item = ev.target.closest?.(".desk-hop-menu-item");
  if (!item) return;
  ev.preventDefault();
  ev.stopPropagation();
  if (item.dataset.deskHopBack) {
    openDeskHopRolesMenu();
    return;
  }
  if (item.dataset.role) {
    switchPreviewRole(item.dataset.role);
    return;
  }
  if (item.dataset.seat) {
    const seatId = item.dataset.seat;
    closeDeskHopMenu();
    if (seatId) switchPreviewSeat(seatId);
  }
}
function syncDeskHopTrigger() {
  const trigger = $("deskHopTrigger");
  if (!trigger) return;
  const open = Boolean(deskHopMenuRole);
  trigger.classList.toggle("is-open", open);
  trigger.setAttribute("aria-expanded", open ? "true" : "false");
}
function unbindDeskHopOutside() {
  if (deskHopOutsideTimer) {
    clearTimeout(deskHopOutsideTimer);
    deskHopOutsideTimer = 0;
  }
  if (!deskHopOutsideBound) return;
  document.removeEventListener("pointerdown", onDeskHopOutside, true);
  document.removeEventListener("keydown", onDeskHopKey, true);
  deskHopOutsideBound = false;
}
function closeDeskHopMenu(opts = {}) {
  const menu = $("deskHopMenu");
  const hide = () => {
    deskHopMenuRole = "";
    document.documentElement.classList.remove("phone-hop-open");
    if (menu) {
      menu.hidden = true;
      menu.innerHTML = "";
      menu.classList.remove("lg-sheet", "is-open", "is-anim");
      delete menu.dataset.deskHopFinger;
    }
    syncDeskHopTrigger();
    unbindDeskHopOutside();
  };
  if (!opts.fromSheet && isPhone() && menu?.classList.contains("is-open") && window.LG?.sheet) {
    LG.sheet.close(menu, hide);
    return;
  }
  hide();
}
function onDeskHopOutside(e) {
  const hop = $("deskHop");
  const menu = $("deskHopMenu");
  if (menu && menu.contains(e.target)) return;
  if ($("phoneUserBtn")?.contains(e.target)) return;
  if (hop && hop.contains(e.target)) return;
  closeDeskHopMenu();
}
function onDeskHopKey(e) {
  if (e.key !== "Escape") return;
  e.preventDefault();
  if (deskHopMenuRole && deskHopMenuRole !== DESK_HOP_ROLES_MENU) {
    openDeskHopRolesMenu();
    return;
  }
  closeDeskHopMenu();
}
function bindDeskHopOutside() {
  // Defer so the opening pointerdown/click cannot immediately count as "outside".
  if (deskHopOutsideBound || deskHopOutsideTimer) return;
  deskHopOutsideTimer = window.setTimeout(() => {
    deskHopOutsideTimer = 0;
    if (!deskHopMenuRole || deskHopOutsideBound) return;
    document.addEventListener("pointerdown", onDeskHopOutside, true);
    document.addEventListener("keydown", onDeskHopKey, true);
    deskHopOutsideBound = true;
  }, 0);
}
function onDeskHopRootClick(ev) {
  const trigger = ev.target.closest?.("#deskHopTrigger");
  if (!trigger || !$("deskHop")?.contains(trigger)) return;
  ev.preventDefault();
  ev.stopPropagation();
  if (deskHopMenuRole === DESK_HOP_ROLES_MENU) {
    closeDeskHopMenu();
    return;
  }
  openDeskHopRolesMenu();
}
function ensureDeskHopRootBound(hop) {
  if (!hop || hop.dataset.deskHopBound === "1") return;
  hop.dataset.deskHopBound = "1";
  hop.addEventListener("click", onDeskHopRootClick);
}
function placeDeskHopMenu() {
  const hop = $("deskHop");
  const menu = $("deskHopMenu");
  if (!menu || menu.hidden) return;
  document.documentElement.classList.toggle("phone-hop-open", isPhone());
  if (isPhone()) {
    menu.style.left = "";
    menu.style.right = "";
    return;
  }
  if (!hop) return;
  menu.style.left = "auto";
  menu.style.right = "0";
}
function fillDeskHopMenu(html) {
  const menu = deskHopMenuEl();
  if (!menu) return null;
  menu.hidden = false;
  if (isPhone()) {
    let body = menu.querySelector(".lg-sheet-body");
    if (!body) {
      menu.innerHTML = `<div class="lg-sheet-grab"><i class="lg-sheet-bar"></i></div><div class="lg-sheet-head"><b>Profile</b><span class="lg-sheet-hint">swipe down to close</span></div><div class="lg-sheet-body"></div>`;
      body = menu.querySelector(".lg-sheet-body");
    }
    body.innerHTML = html;
  } else {
    menu.innerHTML = html;
  }
  placeDeskHopMenu();
  if (isPhone() && window.LG?.sheet) {
    menu.classList.add("lg-sheet");
    const opts = {
      scroll: menu.querySelector(".lg-sheet-body"),
      onClose: () => closeDeskHopMenu({ fromSheet: true }),
    };
    if (menu.classList.contains("is-open")) LG.sheet.hold(menu, opts);
    else LG.sheet.open(menu, opts);
  }
  syncDeskHopTrigger();
  bindDeskHopOutside();
  return menu;
}
function deskHopAccountFooterHtml() {
  const p = me();
  const clientDoor = isClient() || isHoursPage();
  const cid = clientDoor ? activeClientId() : "";
  const name = clientDoor ? clientMeta(cid).label || "Client" : shortPersonName(displayName(p) || p?.name || "") || "You";
  const mono = clientDoor
    ? `<span class="seat-mono" aria-hidden="true">${escapeHtml(clientMark(cid))}</span>`
    : personMonoHtml(p, p?.role === "finance" ? "DL" : null);
  return `<div class="desk-hop-account">
    <div class="desk-hop-account-head">${mono}<strong>${escapeHtml(name)}</strong></div>
    ${canDeskHop() ? `<div class="desk-hop-section-label">Switch seat${isPinlessLogin() ? " · canary" : ""}</div>` : ""}
  </div>`;
}

function deskHopPrefsFooterHtml() {
  const soundOn = soundPrefs.on && soundPrefs.volume > 0;
  const pingsOn = pushIsOn();
  return `<div class="desk-hop-prefs">
    <div class="desk-hop-pref">
      <div class="desk-hop-pref-copy">
        <strong>Sound</strong>
        <span>${soundOn ? "Beep while the board is open" : "Off"}</span>
      </div>
      <button type="button" class="ios-switch${soundOn ? " is-on" : ""}" id="deskHopSound" role="switch" aria-checked="${soundOn ? "true" : "false"}" aria-label="Sound"></button>
    </div>
    <div class="desk-hop-pref">
      <div class="desk-hop-pref-copy">
        <strong>Pings</strong>
        <span>${pingsOn ? "Popup when the board is closed" : "Off until you allow notices"}</span>
      </div>
      <button type="button" class="ios-switch${pingsOn ? " is-on" : ""}" id="deskHopPings" role="switch" aria-checked="${pingsOn ? "true" : "false"}" aria-label="Pings"></button>
    </div>
    <button type="button" class="desk-hop-signout" id="deskHopSignOut" role="menuitem">Sign out</button>
  </div>`;
}

function openDeskHopRolesMenu() {
  const roles = canDeskHop() ? previewSeatRoles() : [];
  const cur = state.session?.seatId || state.roleId || "";
  const curPerson = (state.db?.people || []).find((p) => p.id === cur);
  const curRole = curPerson && DESK_HOP_ROLES.includes(curPerson.role) ? curPerson.role : "";
  deskHopMenuRole = DESK_HOP_ROLES_MENU;
  // Seat rows: round seat monogram + person name. Multi-seat roles show "N seats ›".
  const seats = roles
    .map((row) => {
      const on = row.role === curRole;
      const multi = row.people.length > 1;
      const who = multi ? `${row.people.length} seats` : shortPersonName(row.people[0]?.name || "");
      const mono = multi ? seatMonoHtml(row.role) : personMonoHtml(row.people[0]);
      return `<button type="button" class="desk-hop-menu-item${on ? " is-on" : ""}${multi ? " is-multi" : ""}" role="menuitemradio" aria-checked="${on ? "true" : "false"}" data-role="${escapeHtml(row.role)}">${mono}<span class="desk-hop-menu-copy"><strong>${escapeHtml(who)}</strong></span><span class="desk-hop-menu-check" aria-hidden="true">${on ? "✓" : multi ? "›" : ""}</span></button>`;
    })
    .join("");
  const html = `${deskHopAccountFooterHtml()}${seats}${deskHopPrefsFooterHtml()}`;
  const menu = deskHopMenuEl();
  const finger = `roles:${html}`;
  if (menu && menu.dataset.deskHopFinger === finger) {
    menu.hidden = false;
    placeDeskHopMenu();
    syncDeskHopTrigger();
    bindDeskHopOutside();
    return;
  }
  fillDeskHopMenu(html);
  if (menu) menu.dataset.deskHopFinger = finger;
}
function openDeskHopMenu(role) {
  const hop = $("deskHop");
  const row = previewSeatRoles().find((r) => r.role === role);
  if (!hop || !row || row.people.length < 2) {
    closeDeskHopMenu();
    return;
  }
  const cur = state.session?.seatId || state.roleId || "";
  const marked = row.people.some((p) => p.id === cur) ? cur : "";
  deskHopMenuRole = role;
  const back = `<button type="button" class="desk-hop-menu-item desk-hop-menu-back" role="menuitem" data-desk-hop-back="1"><span class="desk-hop-menu-check" aria-hidden="true">‹</span><span class="desk-hop-menu-copy"><strong>Back</strong></span></button>`;
  const seats = row.people
    .map((p) => {
      const on = p.id === marked;
      return `<button type="button" class="desk-hop-menu-item${on ? " is-on" : ""}" role="menuitemradio" aria-checked="${on ? "true" : "false"}" data-seat="${escapeHtml(p.id)}">${personMonoHtml(p)}<span class="desk-hop-menu-copy"><strong>${escapeHtml(shortPersonName(p.name))}</strong></span><span class="desk-hop-menu-check" aria-hidden="true">${on ? "✓" : ""}</span></button>`;
    })
    .join("");
  const html = back + seats;
  const menu = deskHopMenuEl();
  if (menu && menu.dataset.deskHopFinger === `seats:${role}:${html}`) {
    menu.hidden = false;
    placeDeskHopMenu();
    syncDeskHopTrigger();
    bindDeskHopOutside();
    return;
  }
  fillDeskHopMenu(html);
  if (menu) menu.dataset.deskHopFinger = `seats:${role}:${html}`;
}
async function switchPreviewSeat(personId) {
  if (!canDeskHop()) return;
  const person = (state.db?.people || []).find((p) => p.id === personId);
  if (!person?.id) return;
  if ((state.session?.seatId || state.roleId || "") === person.id) {
    closeDeskHopMenu();
    paintDeskHop();
    return;
  }
  if (state.previewMode || !apiAlive()) {
    const base = {
      email: state.session?.email || person.email || "preview@lg-board",
      seatId: person.id,
      personId: person.id,
      role: person.role || "",
      clientId: "",
      homeRole: "finance",
      homeSeatId: state.session?.homeSeatId || state.db?.people?.find((p) => p.role === "finance")?.id || "",
      preview: true,
    };
    if (!applySession(base)) return;
  } else {
    const out = await api("/api/seat", { seatId: person.id });
    if (!out || out.error) {
      toast(out?.error || "cannot switch seat");
      return;
    }
    if (out.state) applyState(out.state, { render: false });
    if (!applySession(out.session || { ...state.session, seatId: person.id, personId: person.id, role: person.role })) {
      toast("cannot switch seat");
      return;
    }
  }
  rememberDeskHopSeat(person);
  closeDeskHopMenu();
  landSeatOnDeskIfNeeded();
  closeStatusPop();
  paintDeskHop();
  render();
}
function seatCanKeepView(view) {
  if (view === "ownerFinance") return canOwnerFinance();
  if (view === "report") return isFinance() || isClient();
  if (
    view === "team" ||
    view === "crew" ||
    view === "payouts" ||
    view === "overview" ||
    view === "close" ||
    view === "cabinets"
  ) {
    return isFinance();
  }
  return true;
}
function landSeatOnDeskIfNeeded() {
  if (seatCanKeepView(state.view)) return;
  // Same path as clicking the client card: desk view on, then the board renders.
  if (state.view !== "board" && state.view !== "timeline" && state.view !== "excel" && state.view !== "guide") {
    state.view = "board";
  }
  const cid = knownClientId(state.boardClient);
  const client = liveClients().find((c) => c.id === cid) || clientMeta(cid);
  const dirs = clientDirections(client).filter((d) => isFinance() || canSeeDirection(d.id));
  setNavOpen(false);
  setBoardClient(cid);
  const next = lastDirFor(cid, dirs);
  if (next && canSeeDirection(next)) {
    state.direction = next;
    rememberDir(cid, next);
    localStorage.setItem(DIR_KEY, next);
  }
}
async function switchPreviewRole(role) {
  const row = previewSeatRoles().find((r) => r.role === role);
  if (!row?.people?.length) return;
  if (row.people.length > 1) {
    openDeskHopMenu(role);
    return;
  }
  closeDeskHopMenu();
  const pick = recalledDeskHopSeat(role, row.people);
  if (pick) await switchPreviewSeat(pick.id);
}
function paintDeskHop() {
  const hop = $("deskHop");
  const preview = $("whoPreview");
  if (preview) {
    preview.hidden = !state.previewMode;
  }
  if (!hop) return;
  // Avatar menu always available in-app (Sound / Pings / Sign out) — including
  // client doors (/superplay|/playtika|/slotomania). Seat hop stays studio-only.
  if (!document.documentElement.classList.contains("in-app")) {
    closeDeskHopMenu();
    hop.hidden = true;
    hop.replaceChildren();
    delete hop.dataset.deskHopBound;
    $("previewBanner")?.remove();
    return;
  }
  // Drop the old bolted-on yellow strip if a prior build left it.
  $("previewBanner")?.remove();
  pruneDeskHopMemory(state.db?.people || []);
  const roles = canDeskHop() ? previewSeatRoles() : [];
  if (deskHopMenuRole && deskHopMenuRole !== DESK_HOP_ROLES_MENU) {
    const openRow = roles.find((row) => row.role === deskHopMenuRole);
    if (!openRow || openRow.people.length < 2) closeDeskHopMenu();
  }
  const cur = state.session?.seatId || state.roleId || "";
  const curPerson = (state.db?.people || []).find((p) => p.id === cur);
  const curRole = curPerson && DESK_HOP_ROLES.includes(curPerson.role) ? curPerson.role : "";
  const curRow = canDeskHop() ? roles.find((row) => row.role === curRole) || roles[0] : null;
  const clientDoor = isClient() || isHoursPage();
  const myRole = me()?.role || "";
  const code = clientDoor
    ? clientMark(activeClientId())
    : myRole === "finance"
      ? "DL"
      : initials(displayName(me()) || me()?.name || "");
  const label = clientDoor
    ? clientMeta(activeClientId()).label || "Client"
    : shortPersonName(me()?.name || "") || "You";
  const title = "Account · Sound · Sign out";
  hop.hidden = false;
  ensureDeskHopRootBound(hop);
  // Never hop.innerHTML=… here — live sync re-renders often and was destroying the
  // button/menu between mousedown and mouseup (felt like 5–10 dead clicks).
  let trigger = hop.querySelector("#deskHopTrigger");
  if (!trigger) {
    trigger = document.createElement("button");
    trigger.type = "button";
    trigger.id = "deskHopTrigger";
    trigger.className = "desk-hop-trigger is-multi";
    trigger.setAttribute("aria-haspopup", "menu");
    trigger.setAttribute("aria-label", "Account menu");
    trigger.innerHTML = `<span class="desk-hop-avatar"></span><span class="desk-hop-trigger-label"></span><span class="desk-hop-trigger-role"></span>`;
    hop.insertBefore(trigger, hop.firstChild);
  }
  const lab = trigger.querySelector(".desk-hop-trigger-label");
  if (lab && lab.textContent !== label) lab.textContent = label;
  const av = trigger.querySelector(".desk-hop-avatar");
  if (av) {
    if (av.textContent !== code) av.textContent = code;
    av.classList.toggle("is-3", code.length > 2);
    const hopColor = clientDoor ? "" : personSwatch(me());
    av.style.setProperty("--seat", hopColor);
    av.classList.toggle("is-light", Boolean(hopColor) && personSwatchLight(hopColor));
  }
  const roleEl = trigger.querySelector(".desk-hop-trigger-role");
  if (roleEl && roleEl.textContent) roleEl.textContent = "";
  if (trigger.getAttribute("data-tip") !== title) trigger.setAttribute("data-tip", title);
  syncDeskHopTrigger();
  // Keep an open menu in sync, but fingerprints skip no-op innerHTML churn.
  if (deskHopMenuRole === DESK_HOP_ROLES_MENU) openDeskHopRolesMenu();
  else if (deskHopMenuRole && roles.some((row) => row.role === deskHopMenuRole && row.people.length > 1)) {
    openDeskHopMenu(deskHopMenuRole);
  }
}
function openLoginGate() {
  document.documentElement.classList.remove("in-app", "phone-ui", "phone", "phone-plain-top");
  $("loginGate").hidden = false;
  stopLiveSync();
  const out = $("signOut");
  setBusy(out, false);
  if (out) {
    out.hidden = true;
    delete out.dataset.signingOut;
  }
  closeDeskHopMenu();
  const hop = $("deskHop");
  if (hop) {
    hop.hidden = true;
    hop.innerHTML = "";
  }
  const preview = $("whoPreview");
  if (preview) preview.hidden = true;
  $("previewBanner")?.remove();
  // Phone bar sits outside .app — tear it down whenever the login shell owns the screen.
  const bar = $("phoneBar");
  if (bar) {
    bar.hidden = true;
    bar.innerHTML = "";
  }
  setNavOpen(false);
  setPhoneSettingsOpen(false);
}
function loginDoorsHtml(active) {
  const on = String(active || "");
  return `<div class="home-doors" id="homeDoors" role="tablist" aria-label="Door">
      <button type="button" class="home-door${on === "client" ? " is-on" : ""}" id="doorClient" role="tab" aria-selected="${on === "client" ? "true" : "false"}"><strong>Client</strong><span>login + PIN</span></button>
      <button type="button" class="home-door is-studio${on === "studio" || on === "mirror" ? " is-on" : ""}" id="doorStudio" role="tab" aria-selected="${on === "studio" || on === "mirror" ? "true" : "false"}"><strong>Studio</strong><span>pick your seat</span></button>
    </div>`;
}
function loginSeatPopHtml(inner) {
  return `<div class="login-seat-pop" id="loginSeatPop" role="dialog" aria-modal="true">
      <div class="login-seat-pop-card">${inner}</div>
    </div>`;
}
function loginStageHtml(active, popInner) {
  return `<div class="login-stage" id="loginStage">
      ${loginDoorsHtml(active)}
      ${popInner ? loginSeatPopHtml(popInner) : ""}
    </div>`;
}
function bindLoginDoors() {
  $("doorClient")?.addEventListener("click", () => showDoorForm("client"));
  $("doorStudio")?.addEventListener("click", () => showStudioRoster());
  $("doorMirror")?.addEventListener("click", () => showDoorForm("mirror"));
}
function paintMirrorDoorIfNeeded(pack) {
  // Live never offers Mirror. Only a real mirror process may add that door.
  const doors = $("homeDoors");
  if (!pack?.mirror || pack.canary || !doors || $("doorMirror")) return;
  const btn = document.createElement("button");
  btn.type = "button";
  btn.className = "home-door is-studio";
  btn.id = "doorMirror";
  btn.setAttribute("role", "tab");
  btn.innerHTML = "<strong>Mirror</strong>";
  btn.addEventListener("click", () => showDoorForm("mirror"));
  doors.appendChild(btn);
  doors.classList.add("has-3");
}
function showHome() {
  state.loginDoor = null;
  state.loginPin = "";
  openLoginGate();
  $("loginTitle").hidden = true;
  $("loginLead").hidden = true;
  $("loginLead").textContent = "";
  document.title = "Lisenbart Board";
  $("loginCard")?.classList.add("is-home");
  $("loginAccounts").innerHTML = loginStageHtml("");
  bindLoginDoors();
  fetch("/api/version", { cache: "no-store" })
    .then((res) => (res.ok ? res.json() : null))
    .then((pack) => {
      adoptVersionFeatures(pack);
      paintMirrorDoorIfNeeded(pack);
    })
    .catch(() => {});
}
function preferBusyPreviewBoard(pack) {
  // Call after applyState so clientOf/directionOf/taskMonth see state.db.
  const counts = {};
  for (const task of pack.tasks || state.db?.tasks || []) {
    if (String(task.status || "") === "cancelled") continue;
    const cid = clientOf(task) || "superplay";
    const dir = directionOf(task) || "mgx";
    const ym = taskMonth(task) || String(task.month || "").slice(0, 7);
    if (!/^\d{4}-\d{2}$/.test(ym)) continue;
    const key = `${cid}|${dir}|${ym}`;
    counts[key] = (counts[key] || 0) + 1;
  }
  let best = "";
  let n = 0;
  for (const [key, count] of Object.entries(counts)) {
    if (count > n) {
      n = count;
      best = key;
    }
  }
  if (!best) return;
  const [cid, dir, ym] = best.split("|");
  state.boardClient = cid;
  state.direction = dir;
  state.month = ym;
  try {
    localStorage.setItem(CLIENT_KEY, cid);
    localStorage.setItem(DIR_KEY, dir);
    localStorage.setItem(MONTH_KEY, ym);
  } catch (_) {}
}
async function openStaticPreview() {
  try {
    const res = await fetch("assets/preview-state.json?v=4", { cache: "no-store" });
    if (!res.ok) throw new Error("preview pack missing");
    const pack = await res.json();
    state.previewMode = true;
    document.documentElement.classList.add("preview-host");
    applyState(pack, { render: false });
    const people = pack.people || [];
    // Open as DL first — that's the seat Dmytro needs to check Finance / Hours.
    const person =
      people.find((p) => p.role === "finance") ||
      people.find((p) => p.role === "manager") ||
      people[0];
    if (!person?.id) throw new Error("no preview seat");
    preferBusyPreviewBoard(pack);
    if (!state.month) {
      state.month = calendarMonth();
      adoptPreferredMonth(knownClientId(state.boardClient));
    }
    if (
      !applySession({
        email: person.email || "preview@lg-board",
        seatId: person.id,
        personId: person.id,
        role: person.role || "manager",
        clientId: "",
        preview: true,
      })
    ) {
      throw new Error("preview session failed");
    }
    enterStudio();
    render();
    markBoardReady();
  } catch (err) {
    console.warn("static preview failed", err);
    showNeedServer();
  }
}
function loginBackHome() {
  if (isHoursPage()) {
    location.href = "/";
    return;
  }
  showHome();
}
function paintStudioSeats(roles, error) {
  const list = roles && roles.length ? roles : STUDIO_ROLES;
  const pinless = isPinlessLogin();
  $("loginTitle").hidden = true;
  $("loginLead").hidden = true;
  $("loginLead").textContent = "";
  const head = `<button type="button" class="login-back" id="loginBack">‹ Back</button>
    <div class="login-seat-head">
      <h2 class="login-seat-title">Studio</h2>
      <p class="login-seat-sub">Pick your seat</p>
    </div>`;
  const seats =
    head +
    (error ? `<p class="login-err">${escapeHtml(error)}</p>` : "") +
    `<div class="login-seat-list">` +
    list
      .map((r) => {
        const tag = seatCode(r.role);
        const title = r.blurb || ROLE_LABEL[r.role] || tag;
        const people = studioSeatPeople().filter((p) => p && p.role === r.role);
        const mono = people.length === 1 ? personMonoHtml(people[0]) : seatMonoHtml(r.role);
        return `<button type="button" class="login-seat" data-role="${escapeHtml(r.role)}">
            ${mono}
            <span class="login-seat-copy"><strong>${escapeHtml(title)}</strong></span>
            <span class="login-seat-chev" aria-hidden="true">›</span>
          </button>`;
      })
      .join("") +
    `</div>`;
  $("loginAccounts").innerHTML = loginStageHtml("studio", seats);
  bindLoginDoors();
  $("loginBack")?.addEventListener("click", () => showHome());
  fetch("/api/version", { cache: "no-store" })
    .then((res) => (res.ok ? res.json() : null))
    .then((pack) => {
      if (pack) adoptVersionFeatures(pack);
      paintMirrorDoorIfNeeded(pack);
    })
    .catch(() => {});
  $("loginAccounts").querySelectorAll(".login-seat").forEach((el) => {
    el.addEventListener("click", () => {
      const role = list.find((r) => r.role === el.dataset.role);
      if (!role) return;
      if (pinless || isPinlessLogin()) {
        state.loginRole = role;
        state.loginPin = "";
        submitDoorLogin();
        return;
      }
      showStudioPin(role);
    });
  });
}
function showStudioRoster(error) {
  state.loginDoor = "studio";
  state.loginRole = null;
  openLoginGate();
  $("loginCard")?.classList.remove("is-home");
  $("loginTitle").hidden = true;
  $("loginLead").hidden = true;
  $("loginLead").textContent = "";
  document.title = "Studio — Lisenbart Board";
  // Ensure /api/version pinless flag is warm before seat clicks.
  // Seat circles need person.color; people load only after sign-in, so the login list
  // reads the last studio roster (cache, then the public colour list).
  const paint = () => paintStudioSeats(STUDIO_ROLES, error);
  const ready = () => loadLoginSeatPeople().finally(paint);
  if (state.features?.pinless == null) {
    loadOwnerAuthMeta().finally(ready);
    return;
  }
  ready();
}
let ownerAuthMeta = { gate: false, password: false, google: false, minPasswordLen: 10 };

async function loadOwnerAuthMeta() {
  try {
    const v = await fetch("/api/version", { credentials: "same-origin" }).then((r) => r.json());
    adoptVersionFeatures(v);
    if (v?.ownerAuth && typeof v.ownerAuth === "object") ownerAuthMeta = v.ownerAuth;
  } catch (_) {
    /* offline / first paint */
  }
  return ownerAuthMeta;
}

function showStudioPin(role, error) {
  state.loginDoor = "studio";
  state.loginRole = role;
  // Pinless canary never shows the PIN card — errors stay on the seat list.
  if (isPinlessLogin()) {
    if (error) {
      showStudioRoster(error);
      return;
    }
    state.loginPin = "";
    submitDoorLogin();
    return;
  }
  openLoginGate();
  $("loginCard")?.classList.remove("is-home");
  $("loginTitle").hidden = true;
  $("loginLead").hidden = true;
  $("loginLead").textContent = "";
  const isDl = role.role === "finance";
  const paint = (meta) => {
    const gate = Boolean(isDl && meta?.gate);
    const wantPassword = Boolean(gate && meta?.password);
    const wantGoogle = Boolean(isDl && meta?.google);
    const passwordField = wantPassword
      ? `<label class="login-pin-lab" for="loginOwnerPassword">Password</label>
      <input id="loginOwnerPassword" class="login-pin" type="password" autocomplete="current-password" />`
      : "";
    const pinField = gate
      ? ""
      : `<label class="login-pin-lab" for="loginPin">PIN</label>
      <input id="loginPin" class="login-pin" type="password" inputmode="numeric" maxlength="8" autocomplete="current-password" />`;
    const googleBtn = wantGoogle
      ? `<a class="btn ghost login-google" id="loginGoogle" href="/api/owner/google/start">Continue with Google</a>`
      : "";
    $("loginAccounts").innerHTML = loginStageHtml(
      "studio",
      `<form id="loginForm" class="login-form">
      <button type="button" class="login-back" id="loginBack">‹ Back</button>
      <div class="login-seat-head">
        <h2 class="login-seat-title">${escapeHtml(role.label || ROLE_LABEL[role.role] || "Studio")}</h2>
        <p class="login-seat-sub">${wantPassword ? "DL password — not the desk PIN" : "Enter your PIN"}</p>
      </div>
      ${passwordField}
      ${pinField}
      ${error ? `<p class="login-err">${escapeHtml(error)}</p>` : ""}
      ${wantPassword || !gate ? `<button type="submit" class="btn primary login-go" id="loginGo" disabled>Open</button>` : ""}
      ${googleBtn}
    </form>`,
    );
    bindLoginDoors();
    $("loginBack")?.addEventListener("click", () => showStudioRoster());
    $("loginForm")?.addEventListener("submit", (e) => {
      e.preventDefault();
      submitDoorLogin();
    });
    bindLoginGo();
    (wantPassword ? $("loginOwnerPassword") : $("loginPin"))?.focus();
  };
  if (isDl) {
    $("loginAccounts").innerHTML = loginStageHtml(
      "studio",
      `<button type="button" class="btn ghost login-back" id="loginBack">Back</button>`,
    );
    bindLoginDoors();
    $("loginBack")?.addEventListener("click", () => showStudioRoster());
    loadOwnerAuthMeta().then(paint);
  } else {
    paint(ownerAuthMeta);
  }
}
function showSeatPicker(seats) {
  openLoginGate();
  $("loginTitle").hidden = true;
  $("loginLead").hidden = true;
  $("loginLead").textContent = "";
  $("loginAccounts").innerHTML = loginStageHtml(
    "studio",
      `<button type="button" class="login-back" id="loginBack">‹ Back</button>` +
      `<div class="login-seat-list">` +
      seats
        .map((p) => {
          return `<button type="button" class="login-seat" data-seat="${escapeHtml(p.id)}">
            ${personMonoHtml(p)}
            <span class="login-seat-copy"><strong>${escapeHtml(shortPersonName(p.name))}</strong></span>
            <span class="login-seat-chev" aria-hidden="true">›</span>
          </button>`;
        })
        .join("") +
      `</div>`,
  );
  bindLoginDoors();
  $("loginBack")?.addEventListener("click", () =>
    isPinlessLogin() ? showStudioRoster() : showStudioPin(state.loginRole)
  );
  $("loginAccounts").querySelectorAll(".login-seat").forEach((el) => {
    el.addEventListener("click", () => submitDoorLogin(el.dataset.seat));
  });
}
function paintPinlessClientSeats(error) {
  const pageClient = pathClientId();
  const seats = pageClient
    ? [{ id: pageClient, label: clientMeta(pageClient).label || pageClient }]
    : liveClients().length
      ? liveClients().map((c) => ({ id: c.id, label: c.label || c.id }))
      : ["superplay", "playtika", "slotomania"].map((id) => ({
          id,
          label: clientMeta(id).label || id,
        }));
  $("loginTitle").hidden = true;
  $("loginLead").hidden = true;
  $("loginLead").textContent = "";
  document.title = "Client — Lisenbart Board";
  $("loginAccounts").innerHTML = loginStageHtml(
    "client",
    `<button type="button" class="login-back" id="loginBack">‹ Back</button>
    <div class="login-seat-head">
      <h2 class="login-seat-title">Client</h2>
      <p class="login-seat-sub">Pick a client</p>
    </div>` +
      (error ? `<p class="login-err">${escapeHtml(error)}</p>` : "") +
      `<div class="login-seat-list">` +
      seats
        .map((c) => {
          const tag =
            c.id === "superplay"
              ? "SP"
              : c.id === "playtika"
                ? "PT"
                : c.id === "slotomania"
                  ? "SL"
                  : String(c.label || c.id).slice(0, 2).toUpperCase();
          return `<button type="button" class="login-seat" data-client="${escapeHtml(c.id)}">
            <span class="login-seat-tag">${escapeHtml(tag)}</span>
            <span class="login-seat-copy"><strong>${escapeHtml(c.label)}</strong></span>
            <span class="login-seat-chev" aria-hidden="true">›</span>
          </button>`;
        })
        .join("") +
      `</div>`,
  );
  bindLoginDoors();
  $("loginBack")?.addEventListener("click", loginBackHome);
  $("loginAccounts").querySelectorAll(".login-seat").forEach((el) => {
    el.addEventListener("click", () => {
      const cid = el.dataset.client;
      state.loginDoor = "client";
      state.loginEmail = clientMeta(cid).label || cid;
      state.loginPin = "";
      submitDoorLogin();
    });
  });
}
function showDoorForm(door, error) {
  state.loginDoor = door;
  if (door === "studio") {
    showStudioRoster(error);
    return;
  }
  openLoginGate();
  $("loginCard")?.classList.remove("is-home");
  $("loginTitle").hidden = true;
  $("loginLead").hidden = true;
  $("loginLead").textContent = "";
  if (door === "client" && isPinlessLogin()) {
    const pageClient = pathClientId();
    if (pageClient && !error) {
      state.loginEmail = clientMeta(pageClient).label || pageClient;
      state.loginPin = "";
      submitDoorLogin();
      return;
    }
    paintPinlessClientSeats(error);
    return;
  }
  if (door === "mirror") {
    if (isPinlessLogin()) {
      state.loginPin = "";
      submitDoorLogin();
      return;
    }
    document.title = "Mirror desk";
    $("loginTitle").hidden = true;
    $("loginLead").hidden = true;
    $("loginLead").textContent = "";
    $("loginAccounts").innerHTML = loginStageHtml(
      "mirror",
      `<form id="loginForm" class="login-form">
      <button type="button" class="btn ghost login-back" id="loginBack">Back</button>
      <label class="login-pin-lab" for="loginPin">PIN</label>
      <input id="loginPin" class="login-pin" type="password" inputmode="numeric" maxlength="8" autocomplete="current-password" />
      ${error ? `<p class="login-err">${escapeHtml(error)}</p>` : ""}
      <button type="submit" class="btn primary login-go" id="loginGo" disabled>Open</button>
    </form>`,
    );
    bindLoginDoors();
    $("loginBack")?.addEventListener("click", loginBackHome);
    $("loginForm")?.addEventListener("submit", (e) => {
      e.preventDefault();
      submitDoorLogin();
    });
    bindLoginGo();
    $("loginPin")?.focus();
    return;
  }
  const pageClient = pathClientId();
  document.title = "Sign in";
  const loginField = pageClient
    ? ""
    : `<label class="login-pin-lab" for="loginEmail">Login</label>
      <input id="loginEmail" class="login-pin login-email" type="text" autocomplete="off" spellcheck="false" />`;
  $("loginTitle").hidden = true;
  $("loginLead").hidden = true;
  $("loginLead").textContent = "";
  $("loginAccounts").innerHTML = loginStageHtml(
    "client",
    `<form id="loginForm" class="login-form">
      <button type="button" class="login-back" id="loginBack">‹ Back</button>
      <div class="login-seat-head">
        <h2 class="login-seat-title">Sign in</h2>
        <p class="login-seat-sub">${pageClient ? "Type the PIN you were given." : "Type the login and PIN you were given."}</p>
      </div>
      ${loginField}
      <label class="login-pin-lab" for="loginPin">PIN</label>
      <input id="loginPin" class="login-pin" type="password" maxlength="32" autocomplete="current-password" />
      ${error ? `<p class="login-err">${escapeHtml(error)}</p>` : ""}
      <button type="submit" class="btn primary login-go" id="loginGo" disabled>Open</button>
    </form>`,
  );
  bindLoginDoors();
  $("loginBack")?.addEventListener("click", loginBackHome);
  $("loginForm")?.addEventListener("submit", (e) => {
    e.preventDefault();
    submitDoorLogin();
  });
  bindLoginGo();
  (pageClient ? $("loginPin") : $("loginEmail"))?.focus();
}
async function submitDoorLogin(seatId) {
  const door = state.loginDoor || (isHoursPage() ? "client" : "studio");
  try {
    const pinless = isPinlessLogin();
    if (!seatId && !pinless && $("loginGo")?.disabled) return;
    const pin = pinless ? "" : $("loginPin") ? $("loginPin").value : state.loginPin || "";
    if (pin) state.loginPin = pin;
    if (pinless) state.loginPin = "";
    const ownerPassword = $("loginOwnerPassword")?.value || "";
    const pageClient = pathClientId();
    const email = $("loginEmail")
      ? $("loginEmail").value
      : pageClient
        ? clientMeta(pageClient).label
        : state.loginEmail || "";
    if (email) state.loginEmail = email;
    const role = state.loginRole?.role;
    const out = await api("/api/login", {
      door,
      email: state.loginEmail,
      pin: state.loginPin,
      password: ownerPassword || undefined,
      role,
      seatId: seatId || undefined,
    });
    if (out.error) {
      if (door === "studio" && state.loginRole) {
        showStudioPin(state.loginRole, out.error);
        return;
      }
      showDoorForm(door, out.error);
      return;
    }
    if (out.needSeat) {
      showSeatPicker(out.seats || []);
      return;
    }
    const sess = out.session || {};
    applyState(out.state, { render: false });
    state.month = calendarMonth();
    await refreshClientRegistry({ quiet: true });
    adoptPreferredMonth(knownClientId(sess.clientId || state.boardClient));
    if (!applySession(sess)) {
      if (door === "studio" && state.loginRole) {
        showStudioPin(state.loginRole, "Could not open this seat");
        return;
      }
      showDoorForm(door, "Could not open this seat");
      return;
    }
    adoptWorkBoard();
    adoptPreferredMonth(knownClientId(activeClientId()));
    if (sess.role === "client" || door === "client") {
      const want = clientLink(sess.clientId || sessionClientId() || "superplay");
      const here = `${location.origin}${location.pathname.replace(/\/$/, "") || "/"}`;
      const dest = want.replace(/\/$/, "");
      if (here !== dest) {
        location.replace(want);
        return;
      }
    }
    enterStudio();
    render();
    markBoardReady();
    maybeOfferOwnerPassword();
  } catch (err) {
    const msg = err?.message || "Could not open this seat";
    if (door === "studio" && state.loginRole) {
      showStudioPin(state.loginRole, msg);
      return;
    }
    showDoorForm(door, msg);
  }
}
function showLogin() {
  if (isHoursPage()) {
    showDoorForm("client");
    return;
  }
  const door = new URLSearchParams(location.search).get("door");
  if (door === "studio") {
    showStudioRoster();
    return;
  }
  if (door === "client") {
    showDoorForm("client");
    return;
  }
  showHome();
}
function showNeedServer() {
  openLoginGate();
  $("loginTitle").hidden = false;
  $("loginTitle").textContent = "Studio desk";
  $("loginLead").hidden = false;
  $("loginLead").textContent = "This board runs on the studio server. Open https://board.lisenbart.games";
  $("loginCard")?.classList.remove("is-home");
  $("loginAccounts").innerHTML = "";
}
function whoLabel(p) {
  if (!p) return "";
  return displayName(p) || p.name || "";
}

function emptyStateHtml(title, hint) {
  const line = escapeHtml(title);
  const sub = hint ? `<span>${escapeHtml(hint)}</span>` : "";
  return `<div class="rd-empty"><i aria-hidden="true"></i><b>${line}</b>${sub}</div>`;
}

function escapeHtml(s) {
  return String(s ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function hrefOf(url) {
  const raw = String(url || "").trim();
  if (!raw) return "";
  if (/^(javascript|data|vbscript|file):/i.test(raw)) return "";
  let href = raw;
  if (!/^[a-z][a-z0-9+.-]*:/i.test(href)) {
    if (href.startsWith("//")) href = "https:" + href;
    else if (/^(www\.)?[\w.-]+\.[a-z]{2,}([/:?#].*)?$/i.test(href)) href = "https://" + href;
    else return "";
  }
  try {
    const parsed = new URL(href);
    if (parsed.protocol !== "http:" && parsed.protocol !== "https:") return "";
    return parsed.href;
  } catch {
    return "";
  }
}

/** Bare Drive folder id or full folder URL → https Drive folders link. */
function driveFolderHref(raw) {
  const text = String(raw || "").trim();
  if (!text) return "";
  const fromUrl = normalizeDriveFolder(text) || hrefOf(text);
  if (fromUrl) return fromUrl;
  if (/^[a-zA-Z0-9_-]{10,}$/.test(text)) {
    return `https://drive.google.com/drive/folders/${text}`;
  }
  return "";
}

function pcDriveFolderFieldHtml(id, label, value) {
  const raw = String(value || "").trim();
  const href = driveFolderHref(raw);
  const off = href ? "" : "disabled";
  const openOff = href ? "" : `aria-disabled="true" tabindex="-1"`;
  return `<label class="span-2 pc-drive-field">${escapeHtml(label)}
    <div class="link-row" data-link-row="${escapeHtml(id)}" data-drive-folder="1">
      <input id="${escapeHtml(id)}" class="link-row-input" value="${escapeHtml(raw)}" spellcheck="false" autocomplete="off" />
      <div class="link-row-actions">
        <button type="button" class="btn link-copy" data-link-for="${escapeHtml(id)}" ${off} data-tip="Copy Drive link">Copy</button>
        <a class="btn pack-brief link-open" data-link-for="${escapeHtml(id)}" href="${escapeHtml(href || "#")}" target="_blank" rel="noreferrer" ${openOff} data-tip="Open Drive folder">Open</a>
      </div>
    </div>
  </label>`;
}

function firstUrl(text) {
  const raw = String(text || "");
  const found = raw.match(/https?:\/\/[^\s<>"'`]+/i);
  if (found) return found[0].replace(/[).,;]+$/, "");
  const trimmed = raw.trim().split(/\s+/)[0] || "";
  return hrefOf(trimmed) ? trimmed : "";
}

function linkHostLabel(url) {
  let host = "";
  try {
    const href = hrefOf(url);
    if (href) host = new URL(href).hostname.replace(/^www\./, "");
  } catch {
    host = "";
  }
  if (!host) return "";
  if (host === "miro.com" || host.endsWith(".miro.com")) return "Miro";
  if (host === "figma.com" || host.endsWith(".figma.com")) return "Figma";
  if (host === "drive.google.com" || host === "docs.google.com") return "Google Drive";
  if (host.endsWith(".google.com")) return "Google";
  return host;
}

function linkUpdatedHint(at) {
  const when = commentWhen(at);
  return when ? `<small class="io-hint link-updated">Updated ${escapeHtml(when)}</small>` : "";
}
function linkRowHtml({ id, value, placeholder, canPaste, emptyText, updatedAt }) {
  const raw = String(value || "").trim();
  const href = hrefOf(raw);
  const host = linkHostLabel(raw);
  const off = href ? "" : "disabled";
  const openOff = href ? "" : `aria-disabled="true" tabindex="-1"`;
  const field = canPaste
    ? `<input id="${escapeHtml(id)}" class="link-row-input" value="${escapeHtml(raw)}" placeholder="${escapeHtml(placeholder || "")}" inputmode="url" autocomplete="off" spellcheck="false" />`
    : raw
      ? `<input class="link-row-input is-ro" value="${escapeHtml(raw)}" readonly tabindex="0" aria-label="Link" />`
      : "";
  const clear = canPaste
    ? `<button type="button" class="link-clear" data-link-clear="${escapeHtml(id)}" aria-label="Clear link"${raw ? "" : " hidden"}>${isPhone() ? "Clear" : "×"}</button>`
    : "";
  const pasteBtn = canPaste
    ? `<button type="button" class="link-paste" data-link-paste="${escapeHtml(id)}">Paste</button>`
    : "";
  if (!canPaste && !raw) return `<p class="io-empty">${emptyText || ""}</p>`;
  return `<div class="link-row" data-link-row="${escapeHtml(id)}">
      <div class="link-row-field">${field}${clear}${pasteBtn}</div>
      <div class="link-row-actions">
        <button type="button" class="btn link-copy" data-link-for="${escapeHtml(id)}" ${off} data-tip="Copy link">Copy</button>
        <a class="btn pack-brief link-open" data-link-for="${escapeHtml(id)}" href="${escapeHtml(href || "#")}" target="_blank" rel="noreferrer" ${openOff} data-tip="Open in a new tab">Open</a>
      </div>
      <small class="link-host"${host ? "" : " hidden"}>${escapeHtml(host)}</small>
      ${raw ? linkUpdatedHint(updatedAt) : ""}
    </div>`;
}

function syncLinkRow(row) {
  if (!row) return "";
  const raw = String(row.querySelector("input")?.value || "").trim();
  const href = row.hasAttribute("data-drive-folder") ? driveFolderHref(raw) : hrefOf(raw);
  const host = row.hasAttribute("data-drive-folder")
    ? href
      ? "Google Drive"
      : ""
    : linkHostLabel(raw);
  const copy = row.querySelector(".link-copy");
  const open = row.querySelector(".link-open");
  const clear = row.querySelector(".link-clear");
  const chip = row.querySelector(".link-host");
  if (clear) clear.hidden = !raw;
  if (copy) copy.disabled = !href;
  if (open) {
    if (href) {
      open.href = href;
      open.removeAttribute("aria-disabled");
      open.removeAttribute("tabindex");
    } else {
      open.href = "#";
      open.setAttribute("aria-disabled", "true");
      open.tabIndex = -1;
    }
  }
  if (chip) {
    chip.textContent = host;
    chip.hidden = !host;
  }
  if (isPhone()) paintPhoneCardLinks(row.closest("#drawer") || row.parentElement);
  return raw;
}
function phoneLinkAddress(raw) {
  const href = hrefOf(raw);
  if (!href) return String(raw || "").replace(/^https?:\/\//, "");
  try {
    const url = new URL(href);
    const path = `${url.pathname || ""}${url.search || ""}`.replace(/\/$/, "");
    return `${url.hostname.replace(/^www\./, "")}${path}`;
  } catch {
    return String(raw || "").replace(/^https?:\/\//, "");
  }
}
function paintPhoneCardLinks(root) {
  if (!isPhone() || !root) return;
  root.querySelectorAll(".d3-it").forEach((it) => {
    const row = it.querySelector(".link-row");
    if (!row) return;
    it.classList.add("phone-link-item");
    let addr = it.querySelector(":scope > .phone-link-addr");
    if (!addr) {
      addr = document.createElement("small");
      addr.className = "phone-link-addr";
      const head = it.querySelector(".d3-it-head");
      if (head) head.after(addr);
      else it.insertBefore(addr, row);
    }
    const input = row.querySelector("input");
    const raw = String(input?.value || "").trim();
    const hint = input?.getAttribute("placeholder") || "Paste link";
    addr.textContent = raw ? phoneLinkAddress(raw) || raw : hint;
    addr.classList.toggle("is-empty", !raw);
  });
}

function applyPastedLink(input, text, onChange) {
  const clipped = firstUrl(text) || String(text || "").trim();
  if (!input || input.readOnly || !clipped) return false;
  input.value = clipped;
  onChange?.();
  input.dispatchEvent(new Event("input", { bubbles: true }));
  input.dispatchEvent(new Event("change", { bubbles: true }));
  return true;
}
function liveLinkInput(row, fallback) {
  const id = row?.getAttribute("data-link-row") || "";
  const live = id ? document.getElementById(id) : null;
  return live || fallback;
}
function pasteTextFromCommand(input) {
  if (!input || input.readOnly) return "";
  let text = "";
  const grab = (e) => {
    text = e.clipboardData?.getData("text/plain") || "";
  };
  input.addEventListener("paste", grab, true);
  input.focus();
  let ok = false;
  try {
    ok = document.execCommand("paste");
  } catch {
    ok = false;
  }
  input.removeEventListener("paste", grab, true);
  return ok ? text : "";
}
function bindLinkRows(root, onMainInput) {
  (root || document).querySelectorAll(".link-row").forEach((row) => {
    const input = row.querySelector("input");
    const copy = row.querySelector(".link-copy");
    const open = row.querySelector(".link-open");
    const rowId = row.getAttribute("data-link-row") || "";
    // Sequence also gates Send to DEV — must refresh the handoff button on paste.
    const isMain = rowId === "stResult" || rowId === "stHtml" || rowId === "stSequence";
    const onChange = () => {
      syncLinkRow(row);
      if (isMain && onMainInput) onMainInput();
    };
    input?.addEventListener("input", onChange);
    input?.addEventListener("change", onChange);
    row.querySelector(".link-clear")?.addEventListener("click", () => {
      if (!input || input.readOnly) return;
      input.value = "";
      onChange();
      input.dispatchEvent(new Event("input", { bubbles: true }));
      input.dispatchEvent(new Event("change", { bubbles: true }));
      input.focus();
    });
    row.querySelector(".link-paste")?.addEventListener("click", async () => {
      if (!input || input.readOnly) return;
      input.focus();
      // A script clipboard read makes Safari and Firefox open a second Paste menu.
      // A native paste command inserts on this same click when the browser allows it.
      const commanded = pasteTextFromCommand(input);
      if (commanded && applyPastedLink(liveLinkInput(row, input), commanded, onChange)) return;
      let text = "";
      try {
        text = await navigator.clipboard.readText();
      } catch {
        text = "";
      }
      const target = liveLinkInput(row, input);
      if (!applyPastedLink(target, text, onChange)) target?.focus();
    });
    input?.addEventListener("paste", (e) => {
      const clipped = firstUrl(e.clipboardData?.getData("text/plain") || "");
      if (!clipped || !input) return;
      e.preventDefault();
      input.value = clipped;
      onChange();
      input.dispatchEvent(new Event("input", { bubbles: true }));
      input.dispatchEvent(new Event("change", { bubbles: true }));
    });
    if (input?.readOnly) {
      input.addEventListener("focus", () => input.select());
    }
    copy?.addEventListener("click", async () => {
      const raw = syncLinkRow(row);
      const href = row.hasAttribute("data-drive-folder") ? driveFolderHref(raw) : hrefOf(raw);
      const ok = await copyText(href || raw);
      toast(ok ? "Copied" : "Could not copy");
      if (ok) {
        copy.textContent = "Copied";
        setTimeout(() => {
          if (copy.textContent === "Copied") copy.textContent = "Copy";
        }, 1200);
      }
    });
    open?.addEventListener("click", (e) => {
      const raw = syncLinkRow(row);
      const href = row.hasAttribute("data-drive-folder") ? driveFolderHref(raw) : hrefOf(raw);
      if (!href) {
        e.preventDefault();
        toast(row.hasAttribute("data-drive-folder") ? "Paste a Drive folder id first" : "Paste a link first");
      }
    });
  });
}

async function copyText(text) {
  const value = String(text || "");
  try {
    if (navigator.clipboard?.writeText) {
      await Promise.race([
        navigator.clipboard.writeText(value),
        new Promise((_, reject) => setTimeout(() => reject(new Error("clipboard timeout")), 1200)),
      ]);
      return true;
    }
  } catch {
    /* fall through to execCommand */
  }
  try {
    const area = document.createElement("textarea");
    area.value = value;
    area.setAttribute("readonly", "");
    area.style.position = "fixed";
    area.style.left = "-9999px";
    document.body.appendChild(area);
    area.select();
    const ok = document.execCommand("copy");
    area.remove();
    return ok;
  } catch {
    return false;
  }
}

function showPaste(title, intro, text) {
  $("pasteTitle").textContent = title;
  $("pasteIntro").textContent = intro;
  $("pasteText").value = text;
  $("pasteModal").classList.add("show");
}

function mondayReply(task) {
  const link = taskLinkUrl(task);
  return link ? `check it please\n${link}` : "check it please";
}

function person(id) {
  return (state.db?.people || []).find((p) => p.id === id);
}
function me() {
  const mine = person(state.roleId);
  if (mine) return mine;
  // Before db/session apply (login gate), fall back to session role when present.
  const role = String(state.session?.role || "");
  return { id: state.roleId || state.session?.seatId || "", role, name: "" };
}
function isFinance() {
  if (isHoursPage()) return false;
  return me().role === "finance";
}
function isClient() {
  return me()?.role === "client" || state.session?.role === "client" || isHoursPage();
}
function isClientDoor() {
  // /hours is DL Hours. isClient() is also true there, so the client page skin must not follow it.
  if (/^\/hours\/?$/.test(location.pathname)) return false;
  return me()?.role === "client" || state.session?.role === "client";
}
function isDesigner() {
  return me().role === "designer";
}
function isArtDirector() {
  return me().role === "art_director";
}
function isProgrammer() {
  return me().role === "programmer";
}
function isPerformer() {
  return isDesigner() || isArtDirector() || isProgrammer();
}
function isTeamLead() {
  return me().role === "teamlead";
}
function canOps() {
  return me().role === "manager" || me().role === "finance";
}
function canMarkUrgent() {
  return canOps() || isTeamLead();
}
function playableNameCode(name) {
  return /^(DD|DX|DS|DM)-P-/i.test(String(name || "").trim());
}
function directionOf(t) {
  const raw = String(t?.department || t?.direction || "MGX").toLowerCase();
  if (raw.startsWith("play")) return "playables";
  // Excel MGX pull used to stamp LINE-P- cards as MGX — name wins so DEV can paste/Send.
  if (playableNameCode(t?.name)) return "playables";
  return "mgx";
}
function isPlayables(t) {
  return directionOf(t) === "playables";
}
function taskLinkUrl(t) {
  if (!t) return "";
  if (isPlayables(t)) return hrefOf(t.resultUrl || t.htmlUrl || t.storyboardUrl || "");
  return hrefOf(t.resultUrl || "");
}
function personDirections(p) {
  const raw = p?.directions;
  if (Array.isArray(raw) && raw.length) return raw.map((d) => String(d).toLowerCase());
  if (p?.role === "art_director" || p?.role === "programmer") return ["playables"];
  if (p?.role === "finance" || p?.role === "manager" || p?.role === "client") return ["playables", "mgx"];
  return ["mgx"];
}
function canSeeDirection(dir) {
  const p = me();
  if (!p) return dir === "playables" || dir === "mgx";
  if (p.role === "finance" || p.role === "client") return true;
  if (p.role === "teamlead") {
    const scopes = Array.isArray(p.leadScopes) ? p.leadScopes : [];
    if (crewOn() || scopes.length) {
      return scopes.some((s) => String(s.direction || s.dir || "") === dir);
    }
  }
  return personDirections(p).includes(dir);
}

function crewOn() {
  return Boolean(state.db?.meta?.crewOn);
}
function crewRows() {
  return Array.isArray(state.db?.meta?.crews) ? state.db.meta.crews : [];
}
function crewMembersForTask(t) {
  if (!crewOn()) return null;
  const cid = clientOf(t);
  const dir = isPlayables(t) ? "playables" : "mgx";
  const row = crewRows().find((r) => r.clientId === cid && r.direction === dir);
  if (!row) return null;
  const members = (row.members || []).map(String).filter(Boolean);
  return members.length ? new Set(members) : null;
}
function assignEntries(list, t, keepIds) {
  const allowed = crewMembersForTask(t);
  const keep = [...new Set([].concat(keepIds || []).flat().map(String).filter(Boolean))];
  if (!allowed) return (list || []).map((p) => ({ person: p, locked: false }));
  const out = [];
  const seen = new Set();
  for (const p of list || []) {
    if (!p?.id || seen.has(p.id)) continue;
    if (allowed.has(p.id)) {
      out.push({ person: p, locked: false });
      seen.add(p.id);
    }
  }
  for (const id of keep) {
    if (seen.has(id) || allowed.has(id)) continue;
    const p = person(id);
    if (!p) continue;
    out.push({ person: p, locked: true });
    seen.add(id);
  }
  return out;
}
function personMonthHours(personId) {
  const id = String(personId || "");
  if (!id) return 0;
  return monthTasks().reduce((sum, t) => sum + (Number(hoursForPerson(t, id)) || 0), 0);
}
function assignOptionsHtml(entries, selectedId, emptyLabel) {
  const opts = (entries || [])
    .map(({ person: p, locked }) => {
      const sel = String(p.id) === String(selectedId || "") ? " selected" : "";
      const dis = locked ? " disabled" : "";
      const mark = locked ? " · not in crew" : "";
      const load = isPhone() ? ` data-sub="${escapeHtml(fmtHour(personMonthHours(p.id)))} h this month"` : "";
      return `<option value="${escapeHtml(p.id)}"${sel}${dis}${personOptionAttrs(p)}${load}>${escapeHtml(p.name || p.id)} · ${escapeHtml(jobMeta(p).code)}${mark}</option>`;
    })
    .join("");
  if (emptyLabel == null) return opts;
  return `<option value="" data-sep="before">${emptyLabel}</option>${opts}`;
}
function activeAssignPeople(list, t) {
  return assignEntries(list, t, [])
    .filter((row) => !row.locked)
    .map((row) => row.person);
}
function leadCanSeeTask(t) {
  const p = me();
  if (crewOn()) {
    const cid = clientOf(t);
    const dir = isPlayables(t) ? "playables" : "mgx";
    const row = crewRows().find(
      (r) => String(r.leadId || "") === String(p?.id || "") && r.clientId === cid && r.direction === dir
    );
    if (!row) return false;
    const members = (row.members || []).map(String);
    if (!members.length) return true;
    const ids = whoIds(t);
    if (!ids.length) return true;
    return ids.some((id) => members.includes(String(id)));
  }
  const team = Array.isArray(p?.leadTeam) ? p.leadTeam.map(String) : [];
  const scopes = Array.isArray(p?.leadScopes) ? p.leadScopes : [];
  if (!team.length && !scopes.length) return true;
  const cid = clientOf(t);
  const dir = isPlayables(t) ? "playables" : "mgx";
  if (
    scopes.length &&
    !scopes.some((s) => String(s.clientId || s.client || "") === cid && String(s.direction || s.dir || "") === dir)
  ) {
    return false;
  }
  if (!team.length) return true;
  const ids = whoIds(t);
  if (!ids.length) return true;
  return ids.some((id) => team.includes(String(id)));
}
function lastDirFor(cid, dirs) {
  let saved = "";
  try {
    saved = localStorage.getItem(`lg-last-dir:${cid}`) || "";
  } catch (e) {}
  return (dirs.find((d) => d.id === saved) || dirs[0] || {}).id;
}
function rememberDir(cid, dir) {
  try {
    if (cid && dir) localStorage.setItem(`lg-last-dir:${cid}`, dir);
  } catch (e) {}
}
function setDirection(dir) {
  if (deferCardLeave(() => setDirection(dir))) return;
  const next = dir === "playables" ? "playables" : "mgx";
  if (!canSeeDirection(next)) return;
  state.direction = next;
  rememberDir(activeClientId(), next);
  localStorage.setItem(DIR_KEY, next);
  state.selected.clear();
  state.designerFilter = null;
  render();
}
function syncDirection() {
  const p = me();
  if (p?.role === "finance") return;
  // Client door: clamp to this board's directions (Playtika=MGX, Slotomania=Playables).
  if (isClient() || p?.role === "client") {
    const dirs = clientDirections(clientMeta(activeClientId()))
      .map((d) => d.id)
      .filter(Boolean);
    if (dirs.length && !dirs.includes(state.direction)) {
      state.direction = dirs[0];
      localStorage.setItem(DIR_KEY, state.direction);
    }
    return;
  }
  const dirs = personDirections(p);
  if (!dirs.includes(state.direction)) {
    state.direction = dirs.includes("playables") ? "playables" : dirs[0] || "playables";
    localStorage.setItem(DIR_KEY, state.direction);
  }
}
function isDeletableTask(t) {
  return Boolean(t && t.id);
}
function isClientCopyable(t) {
  return Boolean(t && t.studioStatus !== "closed" && taskLinkUrl(t));
}
function canWriteNotes() {
  return canOps() || isTeamLead();
}
function canSeeNotes(t) {
  if (canWriteNotes()) return true;
  if (!t) return false;
  if (isPlayables(t)) return onMyPlayable(t);
  return t.assigneeId === me().id || helpedOn(t, me().id);
}
function clientComments(t) {
  return Array.isArray(t?.comments) ? t.comments : [];
}
function latestClientNote(t) {
  // @ pings stay in the thread but do not drive the queue "Note" cue.
  const rows = clientComments(t).filter((row) => row?.source !== "ping");
  return rows.length ? rows[rows.length - 1] : null;
}
function playablePingSeats(t) {
  if (!isPlayables(t)) return [];
  const seats = [];
  const push = (id, seat) => {
    const pid = String(id || "").trim();
    if (!pid || seats.some((row) => row.id === pid)) return;
    seats.push({ id: pid, seat, name: person(pid)?.name || pid });
  };
  push(playableAdId(t), "AD");
  push(t.programmerId, "DEV");
  push(t.motionId, "MD");
  return seats;
}
function canPingSeats(t) {
  if (isClient() || isHoursPage() || !isPlayables(t)) return false;
  if (!canSeeNotes(t)) return false;
  return playablePingSeats(t).some((row) => row.id !== me().id);
}
function clientCue(t) {
  const note = latestClientNote(t);
  if (!note) return "";
  const loop = commentLoopLabel(commentLoopKey(note, t));
  let text = "";
  if (note.body) text = String(note.body).replace(/\s+/g, " ").trim().slice(0, 90);
  else {
    const files = (note.attachments || []).filter((a) => a?.url || a?.name);
    if (files.length === 1) text = files[0].name || "1 file";
    else if (files.length > 1) text = `${files.length} files`;
  }
  if (!text) return "";
  return loop ? `${loop}: ${text}` : text;
}
function commentsFolder(t) {
  return String(t?.commentsFolderUrl || "").trim();
}
function commentIndexLabel(row) {
  const n = Number(row?.driveIndex || 0);
  return n > 0 ? String(n).padStart(2, "0") : "";
}
function commentLoopKey(row, t) {
  const raw = String(row?.loop || "").trim().toLowerCase();
  if (raw === "both" || raw === "art/html" || raw === "art+html") return "both";
  if (raw === "html" || raw === "art") return raw;
  return "";
}
function commentLoopLabel(loop) {
  if (loop === "both") return "Art/HTML";
  if (loop === "html") return "HTML";
  if (loop === "art") return "Art";
  return "";
}
function defaultNoteLoop(t) {
  if (!isPlayables(t)) return "";
  if (playableBothFix(t)) return "both";
  return playableInHtml(t) ? "html" : "art";
}
function playableBothFix(t) {
  if (!isPlayables(t) || !t?.playableBothFix) return false;
  const st = playableStatusKey(t);
  return ["revision", "wip", "check"].includes(st);
}
function showPlayableSequence(t) {
  if (!isPlayables(t)) return false;
  return Boolean(String(t?.motionId || "").trim() || String(t?.sequenceUrl || "").trim() || playableInHtml(t));
}
function sequenceRowHtml(t, { canPaste = false } = {}) {
  if (!showPlayableSequence(t)) return "";
  const seqVal = String(t.sequenceUrl || "").trim();
  const paste = Boolean(canPaste && canPasteSequence(t));
  const waitingMd = `Waiting for ${escapeHtml(person(t.motionId)?.name || "MD")}`;
  return `<div class="link-sub">
      <h4>Sequence · MD</h4>
      ${linkRowHtml({
        id: paste ? "stSequence" : "stSequenceView",
        value: seqVal,
        placeholder: paste ? "Paste sequence link" : "",
        canPaste: paste,
        emptyText: paste ? "" : seqVal ? "" : waitingMd,
        updatedAt: t.sequenceUpdatedAt,
      })}
    </div>`;
}
function canEditTime() {
  return canOps();
}
function shiftHours() {
  return Number(state.db?.meta?.shiftHours) || 9;
}
function hoursFromShifts(shifts) {
  return Math.round(Number(shifts) * shiftHours() * 10) / 10;
}
function parseShifts(raw) {
  const n = Number(String(raw ?? "").trim().replace(/,/g, "."));
  if (!Number.isFinite(n) || n < 0) return null;
  return Math.round(n * 1000) / 1000;
}
function fmtDeskNum(n) {
  if (n === null || n === undefined || n === "") return "";
  const x = Number(String(n).replace(",", "."));
  if (!Number.isFinite(x)) return "";
  return fmtHour(x);
}
function deskNumInput(cls, id, value, title) {
  return `<span class="num-step">
      <input class="${cls}" data-id="${escapeHtml(id)}" type="text" inputmode="decimal" maxlength="6" value="${escapeHtml(fmtDeskNum(value))}" data-tip="${escapeHtml(title)}" />
      <span class="num-step-btns">
        <button type="button" class="num-step-up" tabindex="-1" aria-label="Up"></button>
        <button type="button" class="num-step-down" tabindex="-1" aria-label="Down"></button>
      </span>
    </span>`;
}
function stepDeskNum(el, dir, step) {
  const size = Number(step) > 0 ? Number(step) : 1;
  const n = parseShifts(el.value) ?? 0;
  const next = Math.max(0, Math.round((n + dir * size) * 10) / 10);
  el.value = fmtDeskNum(next);
}
function parseLengthSec(raw) {
  let text = String(raw || "")
    .trim()
    .toLowerCase()
    .replace(",", ".");
  if (!text) return null;
  text = text.replace(/seconds?|secs?/g, "").replace(/s$/i, "").trim();
  const n = Number(text);
  if (!Number.isFinite(n) || n <= 0 || n > 3600) return null;
  return Math.round(n);
}
function normalizeLengthRows(raw) {
  const out = [];
  const seen = new Set();
  for (const row of raw || []) {
    const sec = parseLengthSec(row?.sec != null ? row.sec : row?.length);
    const hours = roundHours(row?.hours);
    if (sec == null || hours <= 0 || seen.has(sec)) continue;
    seen.add(sec);
    out.push({ sec, hours });
  }
  out.sort((a, b) => b.sec - a.sec || a.hours - b.hours);
  return out;
}
function lengthRowsTotal(rows) {
  return roundHours(normalizeLengthRows(rows).reduce((s, row) => s + row.hours, 0));
}
function personHoursFromLengths(hoursValue, lengthRows) {
  const lengths = normalizeLengthRows(lengthRows);
  if (lengths.length) return lengthRowsTotal(lengths);
  return roundHours(hoursValue);
}
function lengthHoursEntries(t) {
  // Client report: merge chronometry across all MDs on the card.
  const bySec = new Map();
  const add = (rows) => {
    for (const row of normalizeLengthRows(rows)) {
      bySec.set(row.sec, roundHours((bySec.get(row.sec) || 0) + row.hours));
    }
  };
  add(t?.lengthHours);
  for (const row of t?.help || []) add(row?.lengthHours);
  return [...bySec.entries()]
    .map(([sec, hours]) => ({ sec, hours }))
    .filter((row) => row.hours > 0)
    .sort((a, b) => b.sec - a.sec || a.hours - b.hours);
}
function lengthHoursTotal(t) {
  return roundHours(lengthHoursEntries(t).reduce((s, row) => s + row.hours, 0));
}
function lengthHoursHint(t) {
  const rows = lengthHoursEntries(t);
  if (!rows.length) return "";
  return rows.map((row) => `${row.sec}s ${row.hours}h`).join(" · ");
}
function playtikaPeopleHours(t) {
  if (!t || !isPlaytika(t) || isPlayables(t)) return 0;
  // Studio card has assigneeId; client desk strips who but keeps hours + length breakdown.
  if (t.assigneeId) {
    const lead = personHoursFromLengths(t.assigneeHours, t.lengthHours);
    const help = helpEntries(t).reduce(
      (s, row) => s + personHoursFromLengths(row.hours, row.lengthHours),
      0,
    );
    return roundHours(lead + help);
  }
  const fromLengths = lengthRowsTotal(t.lengthHours);
  if (fromLengths > 0) return fromLengths;
  return roundHours(t.hours);
}
function hoursOf(t) {
  // Playtika: billed = Who · hours (each MD may break their hours into lengths).
  // Match excel_io.client_hours: explicit people / assigneeHours win over stale task.hours,
  // including intentional 0h — never prefer a leftover billed total after a wipe.
  if (isPlaytika(t) && !isPlayables(t)) {
    const people = playtikaPeopleHours(t);
    if (
      people > 0 ||
      (t.assigneeHours != null && t.assigneeHours !== "") ||
      normalizeLengthRows(t.lengthHours).length ||
      lengthHoursEntries(t).length
    ) {
      return people;
    }
    const stored = Number(t.hours) || 0;
    if (stored > 0) return roundHours(stored);
  }
  return Number(t.hours) || hoursFromShifts(t.shifts || 0) || 0;
}
function roundHours(n) {
  const x = Number(String(n ?? "").trim().replace(",", "."));
  if (!Number.isFinite(x) || x <= 0) return 0;
  return Math.round(x * 10) / 10;
}
function hoursFieldValue(n) {
  if (n === "" || n == null) return "";
  const x = Number(String(n).replace(",", "."));
  if (!Number.isFinite(x) || x === 0) return "";
  return fmtHour(x);
}
function showHoursWithDot(el) {
  if (!el || el.dataset.unit !== "h") return;
  const raw = String(el.value || "").trim();
  if (!raw) return;
  const x = Number(raw.replace(",", "."));
  if (!Number.isFinite(x)) return;
  el.value = fmtHour(x);
}
document.addEventListener("blur", (e) => showHoursWithDot(e.target), true);
document.addEventListener("change", (e) => showHoursWithDot(e.target), true);
function closeStamp(t) {
  const raw = String(t?.statusAt || t?.closedAt || "");
  const ms = Date.parse(raw);
  return Number.isFinite(ms) ? ms : 0;
}
function sortClosedNewest(rows) {
  return rows.slice().sort((a, b) => closeStamp(b) - closeStamp(a) || String(a.name || "").localeCompare(String(b.name || "")));
}
function isClosedTask(t) {
  const st = String(t?.studioStatus || "");
  return st === "closed" || st === "cancelled";
}
function helpEntries(t) {
  const who = String(t?.assigneeId || "");
  const seen = new Set();
  const rows = [];
  for (const row of t?.help || []) {
    const id = String(row?.id || "").trim();
    const lengths = normalizeLengthRows(row?.lengthHours);
    const hours = personHoursFromLengths(row?.hours, lengths);
    if (!id || id === who || hours <= 0 || seen.has(id)) continue;
    seen.add(id);
    const item = { id, hours };
    if (lengths.length) item.lengthHours = lengths;
    rows.push(item);
  }
  return rows;
}
function helpHoursTotal(t) {
  return roundHours(helpEntries(t).reduce((s, row) => s + row.hours, 0));
}
function playableAdSplits(t) {
  return helpEntries(t).filter((row) => {
    const role = person(row.id)?.role;
    return !role || role === "art_director";
  });
}
function playableDevSplits(t) {
  const who = String(t?.programmerId || "");
  const seen = new Set();
  const rows = [];
  for (const row of t?.programmerHelp || []) {
    const id = String(row?.id || "").trim();
    const hours = roundHours(row?.hours);
    if (!id || id === who || hours <= 0 || seen.has(id)) continue;
    seen.add(id);
    rows.push({ id, hours });
  }
  for (const row of helpEntries(t)) {
    if (person(row.id)?.role === "programmer" && row.id !== who && !seen.has(row.id)) {
      seen.add(row.id);
      rows.push(row);
    }
  }
  return rows;
}
function hoursOwned(t) {
  if (isPlayables(t)) return roundHours(t?.assigneeHours);
  // Playtika stores lead hours explicitly (like Playables AD), else MGX remainder.
  if (isPlaytika(t) && t?.assigneeHours != null && t.assigneeHours !== "") {
    return personHoursFromLengths(t.assigneeHours, t.lengthHours);
  }
  return Math.max(0, Math.round((hoursOf(t) - helpHoursTotal(t)) * 10) / 10);
}
function playableAdId(t) {
  const id = String(t?.assigneeId || "");
  if (!id) return "";
  if (id === String(t?.programmerId || "")) return "";
  const role = person(id)?.role;
  if (role && role !== "art_director") return "";
  return id;
}
function playableSfxWork(t) {
  const st = playableStatusKey(t);
  return st === "sfx" || (st === "wip" && playableStatusFrom(t) === "sfx");
}
/** Lead AD or AD help — Anna often sits as help for the sound pass. */
function playableSfxActor(t, personId) {
  const id = String(personId || me().id || "");
  if (!id) return false;
  if (String(playableAdId(t) || "") === id) return true;
  return playableAdSplits(t).some((row) => String(row.id || "") === id);
}
function playableAdMaySetStatus(t) {
  if (playableSfxWork(t)) return playableSfxActor(t);
  return String(playableAdId(t) || "") === String(me().id || "");
}
function hoursForPerson(t, personId) {
  const id = String(personId || "");
  if (!id) return 0;
  if (isPlayables(t)) {
    const p = person(id);
    if (p?.role === "manager") {
      const ph = roundHours(t?.producerHours);
      if (ph) return ph;
      return playableCrewTotal(t);
    }
    if (id === String(t?.programmerId || "")) return roundHours(t?.programmerHours);
    if (id === String(t?.motionId || "")) return roundHours(t?.motionHours);
    if (id === playableAdId(t)) return hoursOwned(t);
    const split =
      playableDevSplits(t).find((row) => row.id === id) ||
      playableAdSplits(t).find((row) => row.id === id) ||
      helpEntries(t).find((row) => row.id === id);
    return split?.hours || 0;
  }
  if (id === String(t?.assigneeId || "")) return hoursOwned(t);
  return helpEntries(t).find((row) => row.id === id)?.hours || 0;
}
function helpedOn(t, personId) {
  const id = String(personId || "");
  if (!id) return false;
  if (helpEntries(t).some((row) => row.id === id)) return true;
  return isPlayables(t) && playableDevSplits(t).some((row) => row.id === id);
}
/** True if this person is seated on the task (lead / help / playable seats) — hours may still be 0. */
function assignedOnTask(t, personId) {
  const id = String(personId || "");
  if (!id || !t) return false;
  if (isPlayables(t)) {
    if (String(playableAdId(t) || "") === id) return true;
    if (String(t.programmerId || "") === id) return true;
    if (String(t.motionId || "") === id) return true;
    if (playableAdSplits(t).some((row) => row.id === id)) return true;
    return helpedOn(t, id);
  }
  return String(t.assigneeId || "") === id || helpedOn(t, id);
}
function canEditHelp() {
  return canAssign() || canOps();
}
function canEditPlayableCrew() {
  return canOps();
}
function playableCrewTotal(t) {
  const artH = roundHours(t?.assigneeHours);
  const adH = playableAdSplits(t).reduce((s, row) => s + row.hours, 0);
  const progH = roundHours(t?.programmerHours);
  const devH = playableDevSplits(t).reduce((s, row) => s + row.hours, 0);
  const motionH = roundHours(t?.motionHours);
  return roundHours(artH + adH + progH + devH + motionH);
}
function playableStudioBuffer(t) {
  if (t?.studioBuffer != null && t.studioBuffer !== "") return roundHours(t.studioBuffer);
  return Math.max(0, roundHours(hoursOf(t) - playableCrewTotal(t)));
}
function playableDeskTotal(t) {
  return roundHours(playableCrewTotal(t) + playableStudioBuffer(t));
}
function deskHours(t) {
  if (isPlayables(t)) {
    if (isPerformer()) return hoursForPerson(t, me().id);
    if (isFinance()) return playableDeskTotal(t);
    const crew = playableCrewTotal(t);
    if (crew) return crew;
  }
  return hoursOf(t);
}
function playableCardMeta(t) {
  const crew = playableCrewTotal(t);
  const billed = playableDeskTotal(t);
  const mineH = hoursForPerson(t, me().id);
  if (isFinance()) return `${billed || 0} h billed · ${crew || 0} h crew`;
  if (canOps()) return crew ? `${crew} h crew` : "";
  if (mineH) return `${mineH} h yours`;
  return "";
}
function usd(n) {
  return `$${(Number(n) || 0).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}
function uah(n) {
  return `${(Number(n) || 0).toLocaleString("uk-UA", { minimumFractionDigits: 2, maximumFractionDigits: 2 })} ₴`;
}
function nbuRate() {
  // Live Monobank (or NBU fallback) from /api/nbu — not the old manual meta field.
  const live = Number(state.nbu?.rate);
  if (Number.isFinite(live) && live > 0) return live;
  const snap = Number(state.finApi?.nbu?.rate);
  if (Number.isFinite(snap) && snap > 0) return snap;
  const manual = Number(state.db?.meta?.nbuRate);
  if (Number.isFinite(manual) && manual > 0) return manual;
  return 41.2;
}
function taxPct() {
  const n = Number(state.db?.meta?.taxPct);
  return Number.isFinite(n) && n >= 0 ? n : 0.06;
}
function taxPercent(tax) {
  const n = Number(tax);
  if (!Number.isFinite(n) || n < 0) return 6;
  return Math.round(n * 10000) / 100;
}
function formatCard(raw) {
  const digits = String(raw || "").replace(/\D/g, "");
  return digits.replace(/(\d{4})(?=\d)/g, "$1 ").trim();
}
function normalizeCard(raw) {
  return String(raw || "").replace(/\D/g, "");
}
function normalizeIban(raw) {
  return String(raw || "").replace(/\s+/g, "").toUpperCase();
}
function hoursLabel(n) {
  return `${(Number(n) || 0).toFixed(1)} h`;
}
function clientRate() {
  const n = Number(state.db?.meta?.clientRateUsd);
  return Number.isFinite(n) && n >= 0 ? n : 35;
}
function rolePayRate(p) {
  if (p?.role === "manager") {
    const n = Number(state.db?.meta?.managerRateUsd);
    return Number.isFinite(n) && n >= 0 ? n : 5;
  }
  const n = Number(state.db?.meta?.designerRateUsd);
  return Number.isFinite(n) && n >= 0 ? n : 15;
}
function personPayRate(p) {
  if (p && p.rateUsd !== undefined && p.rateUsd !== null && p.rateUsd !== "") {
    const n = Number(p.rateUsd);
    if (Number.isFinite(n) && n >= 0) return n;
  }
  return rolePayRate(p);
}
function parseRate(raw) {
  const s = String(raw ?? "").trim();
  if (!s) return null;
  const n = Number(s.replace(",", "."));
  if (!Number.isFinite(n) || n < 0) return false;
  return n;
}
function financeSnapshot() {
  const viewCid = activeClientId();
  const tasks =
    state.view === "close" || state.view === "payouts"
      ? studioMonthTasks().filter((t) => clientOf(t) === viewCid)
      : monthTasks({ all: true });
  const fx = nbuRate();
  const tax = taxPct();
  const rate = clientRate();
  const playRate = Number(state.db?.meta?.playableClientRateUsd) || 40;
  const totalHours = tasks.reduce((s, t) => s + hoursOf(t), 0);
  const totalShifts = tasks.reduce((s, t) => s + (Number(t.shifts) || 0), 0);
  const groups = {
    superplay: { id: "superplay", label: "SuperPlay", money: "month_end", byLineMap: {}, hours: 0, shifts: 0, clientIn: 0, projects: 0 },
    playtika: { id: "playtika", label: "Playtika", money: "prepaid_hours", byLineMap: {}, hours: 0, shifts: 0, clientIn: 0, projects: 0 },
    slotomania: { id: "slotomania", label: "Slotomania", money: "quote_po", byLineMap: {}, hours: 0, shifts: 0, clientIn: 0, quotedHours: 0, quotedIn: 0, projects: 0 },
  };
  for (const t of tasks) {
    const cid = clientOf(t);
    const group = groups[cid] || groups.superplay;
    const dir = directionOf(t);
    const line = isPlaytika(t) || isSlotomania(t) ? taskLine(t) : LINES.includes(t.line) ? t.line : t.line || "DD";
    const key = `${dir}:${line}`;
    const rowRate = dir === "playables" ? playRate : rate;
    if (!group.byLineMap[key]) {
      group.byLineMap[key] = {
        direction: dir,
        label: `${dir === "playables" ? "Playable" : "MGX"} ${line}`,
        line,
        projects: 0,
        shifts: 0,
        hours: 0,
        bill: 0,
        quotedHours: 0,
        quotedBill: 0,
        rate: rowRate,
      };
    }
    const h = hoursOf(t);
    const row = group.byLineMap[key];
    row.projects += 1;
    row.shifts += Number(t.shifts) || 0;
    row.hours += h;
    row.bill += h * rowRate;
    group.projects += 1;
    group.shifts += Number(t.shifts) || 0;
    group.hours += h;
    group.clientIn += h * rowRate;
    if (cid === "slotomania") {
      const qh = Number(t.quoteHours) || 0;
      const qa = Number(t.quoteAmount) || qh * playRate;
      row.quotedHours += qh;
      row.quotedBill += qa;
      group.quotedHours += qh;
      group.quotedIn += qa;
    }
  }
  const byClient = Object.values(groups)
    .filter((g) => g.projects > 0)
    .map((g) => ({
      ...g,
      byLine: Object.values(g.byLineMap),
    }));
  const byLine = groups.superplay.byLineMap ? Object.values(groups.superplay.byLineMap) : [];
  const payMap = {};
  for (const p of crew()) {
    payMap[p.id] = { person: p, projects: 0, shifts: 0, hours: 0, hoursMgx: 0, hoursPlay: 0, hoursSl: 0, tasks: [] };
  }
  let unassignedHours = 0;
  let unassignedShifts = 0;
  let unassignedProjects = 0;
  for (const t of tasks) {
    const h = hoursOf(t);
    let allocated = 0;
    for (const p of crew()) {
      if (p.role === "manager" || !payMap[p.id]) continue;
      const share = hoursForPerson(t, p.id);
      if (share <= 0) continue;
      payMap[p.id].projects += 1;
      payMap[p.id].shifts += share / shiftHours();
      payMap[p.id].hours += share;
      payMap[p.id].tasks.push(t);
      if (clientOf(t) === "slotomania") payMap[p.id].hoursSl += share;
      else if (directionOf(t) === "playables") payMap[p.id].hoursPlay += share;
      else payMap[p.id].hoursMgx += share;
      allocated += share;
    }
    const leftover = Math.max(0, roundHours(h - allocated));
    if (leftover > 0.05) {
      unassignedHours += leftover;
      unassignedShifts += leftover / shiftHours();
      unassignedProjects += 1;
    }
  }
  const payroll = Object.values(payMap)
    .map((row) => {
      const allHours = row.person.role === "manager";
      const rateMgx = personPayRate(row.person);
      const ratePlay = Number(row.person?.rates?.playables) || (row.person.role === "manager" ? 7 : personPayRate(row.person));
      let hoursMgx = row.hoursMgx;
      let hoursPlay = row.hoursPlay;
      let hoursSl = row.hoursSl;
      if (allHours) {
        hoursMgx = tasks.filter((t) => clientOf(t) !== "slotomania" && directionOf(t) !== "playables").reduce((s, t) => s + hoursOf(t), 0);
        hoursPlay = tasks.filter((t) => clientOf(t) !== "slotomania" && directionOf(t) === "playables").reduce((s, t) => s + hoursOf(t), 0);
        hoursSl = tasks.filter((t) => clientOf(t) === "slotomania").reduce((s, t) => s + hoursOf(t), 0);
      }
      const payUsdMgx = hoursMgx * rateMgx;
      const payUsdPlay = hoursPlay * ratePlay;
      const payUsdSl = hoursSl * ratePlay;
      const hours = hoursMgx + hoursPlay + hoursSl;
      const payUsd = payUsdMgx + payUsdPlay + payUsdSl;
      return {
        ...row,
        hours,
        hoursMgx,
        hoursPlay,
        hoursSl,
        shifts: allHours ? totalShifts : row.shifts,
        projects: allHours ? tasks.length : row.projects,
        allHours,
        rate: rateMgx,
        rateMgx,
        ratePlay,
        payUsd,
        payUsdMgx,
        payUsdPlay,
        payUsdSl,
        payUah: payUsd * fx,
      };
    })
    .sort(
      (a, b) =>
        (a.person.payOrder || 99) - (b.person.payOrder || 99) ||
        String(a.person.name).localeCompare(String(b.person.name))
    );
  const clientIn = byClient.reduce((s, g) => s + (g.clientIn || 0), 0);
  const afterTax = clientIn - clientIn * tax;
  const empl = payroll.reduce((s, r) => s + r.payUsd, 0);
  const studio = afterTax - empl;
  for (const g of byClient) {
    const crewPay =
      g.id === "slotomania"
        ? payroll.reduce((s, r) => s + (Number(r.payUsdSl) || 0), 0)
        : payroll.reduce((s, r) => s + (Number(r.payUsdMgx) || 0) + (Number(r.payUsdPlay) || 0), 0);
    g.empl = crewPay;
    g.afterTax = (g.clientIn || 0) - (g.clientIn || 0) * tax;
    g.studio = g.afterTax - g.empl;
  }
  return {
    month: monthLabel(state.month),
    ym: state.month,
    board: state.db?.meta?.board || "SUPERPLAY MGX",
    client: state.db?.meta?.client || "SuperPlay Ltd",
    tasks,
    totalHours,
    totalShifts,
    byLine,
    payroll,
    unassignedHours,
    unassignedShifts,
    unassignedProjects,
    clientIn,
    afterTax,
    empl,
    studio,
    clientInUah: clientIn * fx,
    afterTaxUah: afterTax * fx,
    emplUah: empl * fx,
    studioUah: studio * fx,
    fx,
    tax,
    clientRate: rate,
    playableClientRate: playRate,
    byClient,
    nbu: state.nbu || { rate: fx, source: state.db?.meta?.nbuRate ? "manual" : "fallback" },
    spPlayableFixed: superplayFixedFromTasks(tasks, fx, tax, payroll),
    ...slotomaniaPayFromTasks(tasks, payroll, fx),
  };
}

const SP_FIXED_FROM = "2026-11-15";
const SP_FIXED_CLIENT = 1100;
const SP_FIXED_LP = 100;
const SP_FIXED_AD = 120;
const SP_FIXED_DEV = 160;
const SP_FIXED_SOUND = 15;
const SP_SOUND_ID = "artdir1";
const SP_MD_RATE = 15;
const SP_FOP_PCT = 0.06;
const SP_FOP_IDS = new Set(["programmer1", "artdir2", "manager"]);
const SP_FIXED_LINES = new Set(["DM"]);

function personIsFop(p) {
  if (p?.fop && typeof p.fop === "object") return Boolean(p.fop.enabled);
  return SP_FOP_IDS.has(String(p?.id || ""));
}

function fopActStatusLabel(status) {
  const key = String(status || "");
  if (key === "draft") return "Draft";
  if (key === "pending_sign") return "To sign";
  if (key === "pending_payment") return "Awaiting pay";
  if (key === "paid") return "Paid";
  return key || "—";
}

/** Human pack label from Drive-style names like DM-P-024-001_ColorRows. */
function fopPackDisplay(name) {
  const raw = String(name || "").trim();
  const m = raw.match(/^([A-Za-z]{1,4}-P-\d{2,4}-\d{2,4})_(.+)$/);
  let title = m ? m[2] : raw;
  const code = m ? m[1].toUpperCase() : "";
  title = title
    .replace(/[_-]+/g, " ")
    .replace(/([a-z])([A-Z])/g, "$1 $2")
    .replace(/\s+/g, " ")
    .trim();
  if (title) title = title.replace(/\b\w/g, (ch) => ch.toUpperCase());
  return { title: title || raw || "Pack", code };
}

function playableBillingMode(t) {
  const flag = String(t?.playableBilling || t?.billing || "")
    .trim()
    .toLowerCase();
  if (flag === "hourly" || flag === "hour" || flag === "h") return "hourly";
  if (!isPlayables(t) || clientOf(t) !== "superplay") return "hourly";
  // Client rule: only DM is fixed-price; DS/DD/DX stay hourly.
  if (!SP_FIXED_LINES.has(String(taskLine(t) || "").toUpperCase())) return "hourly";
  if (flag === "fixed" || flag === "fix" || flag === "f" || flag === "pack") return "fixed";
  const ym = String(t.month || "");
  if (ym && ym < "2026-11") return "hourly";
  if (ym && ym > "2026-11") return "fixed";
  const raw = t.createdAt || t.openedAt || t.created || t.deadline || t.due || t.dueDate || "";
  const day = String(raw).slice(0, 10);
  if (!/^\d{4}-\d{2}-\d{2}$/.test(day)) return !ym || ym >= "2026-11" ? "fixed" : "hourly";
  return day >= SP_FIXED_FROM ? "fixed" : "hourly";
}

function superplayFixedSeats(t, fx) {
  const seats = [];
  const push = (pid, seat, payUsd, hours = 0, rate = null) => {
    if (!pid) return;
    const p = person(pid) || { id: pid, name: pid };
    seats.push({
      id: pid,
      name: p.name || pid,
      role: p.role || "",
      seat,
      hours,
      rate,
      payUsd: roundMoney(payUsd),
      payUah: roundMoney(payUsd * fx),
      payOrder: p.payOrder || 99,
      bankCard: p.bankCard || "",
      iban: p.iban || "",
      legalName: p.legalName || "",
      jobTitle: p.jobTitle || "",
      fop: personIsFop(p || { id: pid }),
    });
  };
  push(String(t.producerId || "manager").trim() || "manager", "LP", SP_FIXED_LP);
  const ad = String(t.assigneeId || "").trim();
  if (ad && ad !== String(t.programmerId || "").trim()) push(ad, "AD", SP_FIXED_AD);
  const dev = String(t.programmerId || "").trim();
  if (dev) push(dev, "DEV", SP_FIXED_DEV);
  push(SP_SOUND_ID, "Sound", SP_FIXED_SOUND, 1, SP_MD_RATE);
  const motionId = String(t.motionId || "").trim();
  const motionH = roundHours(t.motionHours);
  if (motionId && motionH > 0) push(motionId, "MD", motionH * SP_MD_RATE, motionH, SP_MD_RATE);
  return seats;
}

function roundMoney(n) {
  return Math.round((Number(n) || 0) * 100) / 100;
}

const DM_PREPAID_SEATS = [
  ["manager", "LP", SP_FIXED_LP],
  ["artdir2", "AD", SP_FIXED_AD],
  ["programmer1", "DEV", SP_FIXED_DEV],
  ["artdir1", "Sound", SP_FIXED_SOUND],
];

function dmTaskOrderKey(t) {
  const created = (t?.activity || []).find((row) => String(row?.text || "").startsWith("Created"));
  const stamp = String(created?.at || t?.createdAt || t?.statusAt || "");
  return `${stamp}\t${t?.id || ""}`;
}

function dmPrepaidFromDb(fx) {
  const raw = state.db?.meta?.dmPrepaid;
  const inactive = {
    active: false,
    packsTotal: 0,
    packsLeft: 0,
    packsUsed: 0,
    consumedTaskIds: [],
    coveredSeats: {},
    clientReceivedUsd: 0,
    clientLeftUsd: 0,
    peoplePaidUsd: 0,
    peopleLeftUsd: 0,
    people: [],
  };
  if (!raw || !Array.isArray(raw.baselineTaskIds)) return inactive;
  const total = Number(raw.packsTotal) || 5;
  if (total <= 0) return inactive;
  const baseline = new Set(raw.baselineTaskIds.map((id) => String(id)));
  const newcomers = (state.db?.tasks || [])
    .filter((t) => playableBillingMode(t) === "fixed" && t?.id && !baseline.has(String(t.id)))
    .sort((a, b) => dmTaskOrderKey(a).localeCompare(dmTaskOrderKey(b)));
  const consumed = newcomers.slice(0, total);
  const pools = {};
  for (const [pid, seat, rate] of DM_PREPAID_SEATS) {
    const p = person(pid) || { id: pid, name: pid };
    const fop = personIsFop(p);
    const unit = roundMoney(fop ? rate * (1 + SP_FOP_PCT) : rate);
    pools[pid] = {
      id: pid,
      name: p.name || pid,
      seat,
      rateUsd: rate,
      fop,
      unitUsd: unit,
      packsTotal: total,
      packsUsed: 0,
      packsLeft: total,
    };
  }
  const coveredSeats = {};
  const consumedTaskIds = [];
  for (const task of consumed) {
    const tid = String(task.id);
    consumedTaskIds.push(tid);
    const hit = [];
    for (const seat of superplayFixedSeats(task, fx)) {
      const pool = pools[seat.id];
      if (!pool || seat.seat !== pool.seat || pool.packsLeft <= 0) continue;
      pool.packsLeft -= 1;
      pool.packsUsed += 1;
      hit.push({ id: seat.id, seat: seat.seat });
    }
    coveredSeats[tid] = hit;
  }
  const peopleRows = [];
  let peoplePaid = 0;
  let peopleLeft = 0;
  for (const [pid] of DM_PREPAID_SEATS) {
    const pool = pools[pid];
    const paid = roundMoney(pool.unitUsd * total);
    const left = roundMoney(pool.unitUsd * pool.packsLeft);
    peoplePaid = roundMoney(peoplePaid + paid);
    peopleLeft = roundMoney(peopleLeft + left);
    peopleRows.push({
      ...pool,
      paidUsd: paid,
      leftUsd: left,
      leftUah: roundMoney(left * fx),
    });
  }
  const packsLeft = Math.max(0, total - consumedTaskIds.length);
  return {
    active: true,
    packsTotal: total,
    packsLeft,
    packsUsed: consumedTaskIds.length,
    baselineCount: baseline.size,
    consumedTaskIds,
    coveredSeats,
    clientPerPack: SP_FIXED_CLIENT,
    clientReceivedUsd: roundMoney(total * SP_FIXED_CLIENT),
    clientLeftUsd: roundMoney(packsLeft * SP_FIXED_CLIENT),
    clientLeftUah: roundMoney(packsLeft * SP_FIXED_CLIENT * fx),
    peoplePaidUsd: peoplePaid,
    peopleLeftUsd: peopleLeft,
    peopleLeftUah: roundMoney(peopleLeft * fx),
    people: peopleRows,
  };
}

function superplayFixedFromTasks(tasks, fx, tax, payroll) {
  const playRate = Number(state.db?.meta?.playableClientRateUsd) || 40;
  const packs = [];
  let hourlyOnly = 0;
  let hourlyHours = 0;
  let hourlyClientIn = 0;
  let hourlyEmpl = 0;
  let hourlyMgrH = 0;
  const payAcc = new Map();
  const prepaid = dmPrepaidFromDb(fx);
  const coveredIds = new Set(prepaid.consumedTaskIds || []);
  const coveredSeats = prepaid.coveredSeats || {};
  for (const t of tasks || []) {
    if (clientOf(t) !== "superplay" || !isPlayables(t)) continue;
    if (playableBillingMode(t) !== "fixed") {
      hourlyOnly += 1;
      const h = hoursOf(t);
      hourlyHours = roundHours(hourlyHours + h);
      hourlyClientIn = roundMoney(hourlyClientIn + h * playRate);
      const ph = roundHours(t?.producerHours);
      hourlyMgrH = roundHours(hourlyMgrH + (ph || playableCrewTotal(t)));
      for (const p of crew()) {
        if (p.role === "manager") continue;
        const ph = hoursForPerson(t, p.id);
        if (ph <= 0) continue;
        const rate = Number(p?.rates?.playables) || (p.role === "manager" ? 7 : personPayRate(p));
        hourlyEmpl = roundMoney(hourlyEmpl + ph * rate);
      }
      continue;
    }
    const seats = superplayFixedSeats(t, fx);
    const empl = roundMoney(seats.reduce((s, row) => s + row.payUsd, 0));
    const hours = hoursOf(t);
    const hourlyClient = roundMoney(hours * playRate);
    const covered = coveredIds.has(String(t.id));
    const coveredHere = new Set((coveredSeats[String(t.id)] || []).map((row) => `${row.id}:${row.seat}`));
    let packDue = 0;
    for (const seat of seats) {
      const seatCovered = covered && coveredHere.has(`${seat.id}:${seat.seat}`);
      seat.prepaid = seatCovered;
      seat.payDueUsd = seatCovered ? 0 : roundMoney(seat.payUsd);
      packDue = roundMoney(packDue + seat.payDueUsd);
    }
    const clientPack = covered ? 0 : SP_FIXED_CLIENT;
    packs.push({
      id: t.id,
      name: t.name || t.game || t.id,
      game: t.game || "",
      line: taskLine(t),
      hours,
      billing: "fixed",
      prepaid: covered,
      clientIn: clientPack,
      hourlyClientIn: hourlyClient,
      deltaClientIn: roundMoney(clientPack - hourlyClient),
      emplUsd: empl,
      emplDueUsd: packDue,
      emplUah: roundMoney(empl * fx),
      people: seats,
    });
    for (const seat of seats) {
      const cur = payAcc.get(seat.id) || {
        id: seat.id,
        name: seat.name,
        role: seat.role,
        payOrder: seat.payOrder,
        bankCard: seat.bankCard,
        iban: seat.iban,
        legalName: seat.legalName,
        jobTitle: seat.jobTitle,
        packs: 0,
        packsCovered: 0,
        hours: 0,
        payUsd: 0,
        payDueUsd: 0,
        seats: [],
        fop: personIsFop(person(seat.id) || { id: seat.id }),
      };
      cur.packs += 1;
      if (seat.prepaid) cur.packsCovered += 1;
      cur.hours = roundHours(cur.hours + (seat.hours || 0));
      cur.payUsd = roundMoney(cur.payUsd + seat.payUsd);
      cur.payDueUsd = roundMoney(cur.payDueUsd + (seat.payDueUsd || 0));
      cur.seats.push(seat.seat);
      payAcc.set(seat.id, cur);
    }
  }
  const mgr = crew().find((p) => p.role === "manager");
  if (hourlyMgrH > 0 && mgr) {
    const mgrRate = Number(mgr?.rates?.playables) || 7;
    hourlyEmpl = roundMoney(hourlyEmpl + hourlyMgrH * mgrRate);
  }
  const hourlyPlay = {
    hours: roundHours(hourlyHours),
    projects: hourlyOnly,
    clientIn: roundMoney(hourlyClientIn),
    empl: roundMoney(hourlyEmpl),
    rate: playRate,
  };
  const fixedPayroll = [...payAcc.values()]
    .map((row) => {
      const base = roundMoney(row.payUsd);
      const fop = row.fop ? roundMoney(base * SP_FOP_PCT) : 0;
      const due = roundMoney(row.payDueUsd);
      const dueFop = row.fop ? roundMoney(due * SP_FOP_PCT) : 0;
      return {
        ...row,
        payUsd: base,
        fopUsd: fop,
        payWithFopUsd: roundMoney(base + fop),
        payUah: roundMoney(base * fx),
        fopUah: roundMoney(fop * fx),
        payWithFopUah: roundMoney((base + fop) * fx),
        payDueUsd: due,
        fopDueUsd: dueFop,
        payDueWithFopUsd: roundMoney(due + dueFop),
        payDueWithFopUah: roundMoney((due + dueFop) * fx),
        seats: [...new Set(row.seats.filter(Boolean))],
      };
    })
    .sort((a, b) => (a.payOrder || 99) - (b.payOrder || 99) || String(a.name).localeCompare(String(b.name)));
  const coveredCount = packs.filter((p) => p.prepaid).length;
  const clientIn = roundMoney(packs.reduce((s, p) => s + (Number(p.clientIn) || 0), 0));
  const emplBase = roundMoney(fixedPayroll.reduce((s, r) => s + r.payUsd, 0));
  const emplFop = roundMoney(fixedPayroll.reduce((s, r) => s + r.fopUsd, 0));
  const empl = roundMoney(emplBase + emplFop);
  const emplDueBase = roundMoney(fixedPayroll.reduce((s, r) => s + (r.payDueUsd || 0), 0));
  const emplDueFop = roundMoney(fixedPayroll.reduce((s, r) => s + (r.fopDueUsd || 0), 0));
  const emplDue = roundMoney(emplDueBase + emplDueFop);
  const hourlyClient = roundMoney(packs.reduce((s, p) => s + p.hourlyClientIn, 0));
  const mgxRows = (payroll || []).filter(Boolean);
  const mgxEmpl = roundMoney(mgxRows.reduce((s, r) => s + (Number(r.payUsdMgx) || 0), 0));
  const mgxTasks = (tasks || []).filter((t) => clientOf(t) === "superplay" && !isPlayables(t));
  const mgxHours = mgxTasks.reduce((s, t) => s + hoursOf(t), 0);
  const mgxIn = roundMoney(mgxHours * (Number(state.db?.meta?.clientRateUsd) || 35));
  const booksIn = roundMoney(mgxIn + clientIn + hourlyPlay.clientIn);
  const booksEmpl = roundMoney(mgxEmpl + empl + hourlyPlay.empl);
  const booksAfter = roundMoney(booksIn - booksIn * (Number(tax) || 0));
  const booksStudio = roundMoney(booksAfter - booksEmpl);
  return {
    from: SP_FIXED_FROM,
    clientPerPack: SP_FIXED_CLIENT,
    seats: { LP: SP_FIXED_LP, AD: SP_FIXED_AD, DEV: SP_FIXED_DEV, Sound: SP_FIXED_SOUND, MD: SP_MD_RATE },
    fopPct: SP_FOP_PCT,
    fopPersonIds: [...SP_FOP_IDS],
    packs,
    payroll: fixedPayroll,
    packCount: packs.length,
    billablePackCount: packs.length - coveredCount,
    coveredPackCount: coveredCount,
    hourlyOnlyCount: hourlyOnly,
    hourlyPlay,
    clientIn,
    hourlyClientIn: hourlyClient,
    deltaClientIn: roundMoney(clientIn - hourlyClient),
    emplBase,
    emplFop,
    empl,
    emplDueBase,
    emplDueFop,
    emplDue,
    emplUah: roundMoney(empl * fx),
    emplDueUah: roundMoney(emplDue * fx),
    clientInUah: roundMoney(clientIn * fx),
    prepaid,
    mgx: {
      hours: roundHours(mgxHours),
      shifts: mgxTasks.reduce((s, t) => s + (Number(t.shifts) || 0), 0),
      projects: mgxTasks.length,
      clientIn: mgxIn,
      empl: mgxEmpl,
    },
    books: {
      clientIn: booksIn,
      afterTax: booksAfter,
      empl: booksEmpl,
      studio: booksStudio,
      hours: roundHours(mgxHours + hourlyPlay.hours + packs.reduce((s, p) => s + (p.hours || 0), 0)),
      projects: mgxTasks.length + hourlyPlay.projects + packs.length,
      clientInUah: roundMoney(booksIn * fx),
      afterTaxUah: roundMoney(booksAfter * fx),
      emplUah: roundMoney(booksEmpl * fx),
      studioUah: roundMoney(booksStudio * fx),
    },
  };
}

function isSpInvoiceBooks() {
  // SuperPlay Finance is one picture: MGX hourly + Playables hourly + DM fixed — no mode toggle.
  return activeClientId() === "superplay";
}

function spFixed(fin) {
  return fin?.spPlayableFixed || null;
}

function spHourlyPlayPayroll(fin) {
  /** Employeers rows for Playables billed hourly (everything except fixed DM packs). */
  const tasks = studioMonthTasks().filter(
    (t) => clientOf(t) === "superplay" && isPlayables(t) && playableBillingMode(t) !== "fixed"
  );
  return (fin.payroll || [])
    .map((row) => {
      const p = row.person || {};
      let hours = 0;
      if (p.role === "manager") {
        hours = tasks.reduce((s, t) => s + (roundHours(t?.producerHours) || playableCrewTotal(t)), 0);
      } else {
        hours = tasks.reduce((s, t) => s + hoursForPerson(t, p.id), 0);
      }
      hours = roundHours(hours);
      return { ...row, hoursPlay: hours };
    })
    .filter((row) => (Number(row.hoursPlay) || 0) > 0);
}

function crewPaidPeopleMap(t) {
  const raw = t?.crewPaidPeople;
  if (raw && typeof raw === "object" && !Array.isArray(raw)) {
    const out = {};
    Object.keys(raw).forEach((id) => {
      const key = String(id || "").trim();
      if (key) out[key] = String(raw[id] || "").trim() || "1";
    });
    return out;
  }
  if (Array.isArray(raw)) {
    const out = {};
    raw.forEach((id) => {
      const key = String(id || "").trim();
      if (key) out[key] = "1";
    });
    return out;
  }
  return {};
}

function slotomaniaPayFromTasks(tasks, payroll, fx) {
  const rateOf = (row) => Number(row.ratePlay) || (row.person?.role === "manager" ? 7 : personPayRate(row.person));
  const playables = (tasks || [])
    .filter((t) => clientOf(t) === "slotomania")
    .map((t) => {
      const paidMap = crewPaidPeopleMap(t);
      const packPaid = Boolean(t.crewPaid);
      const people = (payroll || [])
        .map((row) => {
          const hours = hoursForPerson(t, row.person.id);
          if (hours <= 0) return null;
          const rate = rateOf(row);
          const payUsd = hours * rate;
          const pid = row.person.id;
          return {
            id: pid,
            name: row.person.name,
            role: row.person.role,
            hours,
            rate,
            payUsd,
            payUah: payUsd * fx,
            payOrder: row.person.payOrder || 99,
            bankCard: row.person.bankCard || "",
            iban: row.person.iban || "",
            legalName: row.person.legalName || "",
            jobTitle: row.person.jobTitle || "",
            paid: Boolean(paidMap[pid] || packPaid),
            paidAt: paidMap[pid] || (packPaid ? t.crewPaidAt || "" : ""),
          };
        })
        .filter(Boolean)
        .sort((a, b) => (a.payOrder || 99) - (b.payOrder || 99) || String(a.name).localeCompare(String(b.name)));
      const emplUsd = people.reduce((s, r) => s + (Number(r.payUsd) || 0), 0);
      const status = crewPayStatus(t);
      return {
        id: t.id,
        name: t.name || t.game || t.id,
        game: t.game || "",
        hours: hoursOf(t),
        quoteHours: Number(t.quoteHours) || 0,
        quoteAmount: Number(t.quoteAmount) || 0,
        crewStatus: status,
        crewPaid: packPaid,
        crewPaidAt: t.crewPaidAt || "",
        moneyStatus: moneyStatusOf(t),
        moneyLabel: moneyLabelOf(t),
        people,
        emplUsd,
        emplUah: emplUsd * fx,
      };
    });
  const slPay = { dueUsd: 0, paidUsd: 0, waitingUsd: 0, dueCount: 0, paidCount: 0, waitingCount: 0, dueHours: 0, paidHours: 0, waitingHours: 0 };
  for (const pack of playables) {
    const key = pack.crewStatus;
    if (!slPay[`${key}Usd`] && slPay[`${key}Usd`] !== 0) continue;
    slPay[`${key}Usd`] += pack.emplUsd;
    slPay[`${key}Count`] += 1;
    slPay[`${key}Hours`] += pack.hours || 0;
  }
  return { slPlayables: playables, slPay };
}

function hoursApprovedOf(t) {
  const raw = t?.hoursApproved;
  return raw === true || raw === 1 || raw === "1" || raw === "true" || raw === "yes";
}
function crewPayStatus(t) {
  if (!isSlotomania(t)) return "";
  if (t.crewPaid) return "paid";
  if (!hoursApprovedOf(t)) return "waiting";
  return "due";
}

function normEmployeePayMode(mode) {
  const raw = String(mode || "").trim().toLowerCase();
  if (raw === "fixed" || raw === "fix" || raw === "f" || raw === "pack" || raw === "dm") return "fixed";
  return "hourly";
}
function employeePaidKey(personId, dir, mode) {
  const pid = String(personId || "").trim();
  const direction = String(dir || "").trim().toLowerCase();
  const payMode = normEmployeePayMode(mode);
  if (direction === "mgx" || direction === "playables" || direction === "slotomania") {
    return `${payMode}:${direction}:${pid}`;
  }
  return payMode === "fixed" ? `fixed:${pid}` : pid;
}
function employeePaidLookup(fin, personId, dir, mode) {
  const cid = activeClientId();
  const fromSnap = fin?.employeePaid?.[cid];
  const fromMeta = (state.db?.meta?.employeePaid || {})[cid]?.[state.month];
  const map = fromSnap && typeof fromSnap === "object" ? fromSnap : fromMeta || {};
  const pid = String(personId || "").trim();
  const direction = String(dir || "").trim().toLowerCase();
  const payMode = normEmployeePayMode(mode);
  if (map[employeePaidKey(pid, direction, payMode)]) return true;
  // Legacy dir:person / bare person only count as hourly — never as fixed DM.
  if (payMode !== "hourly") return false;
  if (direction && map[`${direction}:${pid}`]) return true;
  return Boolean(map[pid]);
}
function canAssign() {
  // Playtika has no TL seat — only LP/DL assign there.
  if (activeClientId() === "playtika") return canOps();
  return me().role === "teamlead" || me().role === "manager" || me().role === "finance";
}
function canAssignPlayable() {
  return canOps();
}
function statusText(key, t) {
  if (t && isPlayables(t)) {
    const playKey = playableStatusKey({ studioStatus: key, department: t.department, direction: t.direction });
    if (playKey === "new") return "Ready to Start";
    if (playKey === "approve") return "HTML · Client";
    if (playKey === "done") return "Send · HTML";
    if (playKey === "wip") {
      if (playableMdPending(t)) return "WIP · MD";
      // After Add SFX, AD works sound — not DEV HTML build.
      if (playableStatusFrom(t) === "sfx") return "WIP · SFX";
      return playableInHtml(t) ? "WIP · DEV" : "WIP · Art";
    }
    if (playKey === "check") {
      if (playableInHtml(t)) {
        // Legacy Add SFX → Check: chip is HTML · LP again (not WIP · DEV).
        if (playableStatusFrom(t) === "sfx") return "HTML · LP";
        // MD→DEV (or DEV not handed yet): ball is with DEV, not LP.
        if (String(t.programmerId || "").trim() && !playableDevDelivered(t)) return "WIP · DEV";
        return "HTML · LP";
      }
      if (playableAdId(t) && !playableAdDelivered(t)) return "WIP · Art";
      return "Art · LP";
    }
    if (playKey === "revision") {
      if (playableBothFix(t)) return "Need Fixing · Art/HTML";
      return playableInHtml(t) ? "Need Fixing · HTML" : "Need Fixing · Art";
    }
    if (playKey === "clientart") return "Art · Client";
    if (playKey === "artready") return "to DEV";
    if (playKey === "sfx") return "Add SFX";
    if (playKey === "sfxin") return "SFX in";
    return STATUS[playKey]?.label || STATUS[key]?.label || key;
  }
  if (key === "new" || key === "quote") return "Ready to Start";
  if (key === "wip") return "WIP · MD";
  if (key === "approve") return "Client";
  if (key === "preview") return "Preview · Client";
  if (key === "finalize") return "Finalize · MD";
  if (key === "tlcheck") return "TL Check";
  // One chip = one action. Never bare "Done":
  // Playtika → Sent to LP (MD handed). SuperPlay MGX → Ready to send (TL accepted).
  if (key === "done") {
    if (t && isPlaytika(t) && !isPlayables(t)) return "Sent to LP";
    return "Ready to send";
  }
  return STATUS[key]?.label || key;
}
function isExecView() {
  return isDesigner() || isTeamLead() || isArtDirector() || isProgrammer();
}
function isSendable(t) {
  if (!t) return false;
  if (isPlayables(t)) {
    const st = playableStatusKey(t);
    if (st === "check") {
      if (playableInHtml(t)) {
        // After Add SFX, AD Send to LP is HTML · LP again — LP may Send to client.
        if (playableStatusFrom(t) === "sfx") return Boolean(hrefOf(playableHtmlUrl(t)));
        // MD→DEV Check waits on DEV — LP must not Send to client yet.
        if (playableMdPending(t)) return false;
        if (String(t.programmerId || "").trim() && !playableDevDelivered(t)) return false;
        return Boolean(hrefOf(playableHtmlUrl(t)));
      }
      return Boolean(hrefOf(t.resultUrl || t.storyboardUrl || ""));
    }
    return st === "done" && Boolean(hrefOf(playableHtmlUrl(t)));
  }
  // Playtika Sent to LP and SuperPlay MGX Done — same key, same send gate.
  return t.studioStatus === "done" && Boolean(String(t.resultUrl || "").trim());
}
function canPasteResult(t) {
  if (canOps()) return true;
  if (!t) return false;
  if (isPlayables(t)) {
    if (isProgrammer() && String(t.programmerId || "") === String(me().id) && playableInHtml(t)) return true;
    if (isArtDirector() && playableAdId(t) === me().id) {
      // Sounds live in Drive · Sounds — AD does not paste an HTML link on Add SFX.
      if (!playableInHtml(t)) return true;
    }
    return false;
  }
  return t.assigneeId === me().id && (isDesigner() || isTeamLead());
}
function canPasteHtmlDraft(t) {
  if (!isPlayables(t) || playableInHtml(t)) return false;
  return isProgrammer() && String(t.programmerId || "") === String(me().id);
}
function canPasteSequence(t) {
  if (!isPlayables(t) || !playableInHtml(t)) return false;
  if (canOps()) return true;
  return isDesigner() && String(t.motionId || "") === String(me().id) && playableMdPending(t);
}
function handoffStatus(t) {
  if (!t) return "";
  if (isPlayables(t)) {
    const role = me().role;
    if (role === "art_director" && !playableAdMaySetStatus(t)) return "";
    if (role === "programmer" && String(t.programmerId || "") !== String(me().id)) return "";
    if (role === "designer" && String(t.motionId || "") !== String(me().id)) return "";
    return playableHandoffStatus(role, t);
  }
  if ((isDesigner() || isTeamLead()) && String(t.assigneeId || "") === String(me().id)) {
    const st = t.studioStatus || "new";
    if (["new", "wip", "revision"].includes(st)) {
      // Playtika has no TL — designer Done goes straight to Anastasia (LP).
      return isPlaytika(t) ? "done" : "tlcheck";
    }
  }
  return "";
}
function handoffLabel(t) {
  const st = handoffStatus(t);
  if (st === "sfxin") return "SFX in";
  if (st === "check" && isDesigner() && isPlayables(t) && playableMdPending(t)) return "Send to DEV";
  if (st === "check" || st === "notify") return "Send to LP";
  if (st === "done" && isPlaytika(t) && !isPlayables(t)) return "Send to LP";
  // TL seated as MD: the chip is TL Check on their own work, not "Send to TL".
  if (st === "tlcheck") return isTeamLead() ? "TL Check" : "Send to TL";
  return "";
}
function hidePerformerSave(t) {
  if (canOps()) return false;
  return Boolean(handoffStatus(t) || canPasteResult(t) || canPasteHtmlDraft(t) || canPasteSequence(t));
}
function sortPeople(list) {
  return list.slice().sort(
    (a, b) =>
      (Number(a.payOrder) || 99) - (Number(b.payOrder) || 99) ||
      String(a.name).localeCompare(String(b.name))
  );
}
function designers() {
  return sortPeople((state.db.people || []).filter((p) => p.role === "teamlead" || p.role === "designer"));
}
function motionDesigners() {
  return sortPeople(
    (state.db.people || []).filter(
      (p) => p.role === "designer" && personDirections(p).includes("playables")
    )
  );
}
function playableCrew() {
  return sortPeople(
    (state.db.people || []).filter(
      (p) =>
        (p.role === "art_director" || p.role === "programmer" || p.role === "designer") &&
        personDirections(p).includes("playables")
    )
  );
}
function boardPeople() {
  return state.direction === "playables" ? playableCrew() : designers();
}
function excelPeople() {
  if (state.direction !== "playables") return designers();
  const lp = (state.db.people || []).find((p) => p.role === "manager");
  const crew = playableCrew().filter((p) => {
    if (p.id === lp?.id) return false;
    if (activeClientId() === "slotomania") return true;
    return p.role !== "designer";
  });
  return lp ? [lp, ...crew] : crew;
}
function excelSeatLabel(p, used) {
  if (p.role === "manager") {
    used.lp = (used.lp || 0) + 1;
    return `LP ${used.lp}`;
  }
  if (p.role === "teamlead") {
    used.tl = (used.tl || 0) + 1;
    return `TL ${used.tl}`;
  }
  if (p.role === "programmer") {
    used.dev = (used.dev || 0) + 1;
    return `DEV ${used.dev}`;
  }
  if (p.role === "art_director") {
    used.art = (used.art || 0) + 1;
    return `ARTD ${used.art}`;
  }
  if (state.direction === "playables") return "MOTION";
  used.md = (used.md || 0) + 1;
  return `MD ${used.md}`;
}
function artDirectors() {
  return sortPeople(
    (state.db.people || []).filter((p) => p.role === "art_director" && personDirections(p).includes("playables"))
  );
}
function programmers() {
  return sortPeople(
    (state.db.people || []).filter((p) => p.role === "programmer" && personDirections(p).includes("playables"))
  );
}
function crew() {
  return (state.db.people || []).filter(
    (p) =>
      p.role === "manager" ||
      p.role === "teamlead" ||
      p.role === "designer" ||
      p.role === "art_director" ||
      p.role === "programmer"
  );
}

let cardLeaveBypass = false;
let cardUndoTimer = 0;
function toastSaved(undo) {
  const el = $("toast");
  if (!el) return;
  el.innerHTML = `<span class="toast-msg">Saved</span>${undo ? `<button type="button" class="toast-undo">Undo</button>` : ""}<button type="button" class="toast-x" aria-label="Close">×</button>`;
  el.classList.remove("is-err");
  if (window.Feel) {
    Feel.notify("ok");
    Feel.open(el, false);
  } else {
    el.classList.add("show");
  }
  const hide = () => {
    if (window.Feel) Feel.close(el, false);
    else el.classList.remove("show");
  };
  el.querySelector(".toast-x")?.addEventListener("click", (e) => {
    e.stopPropagation();
    hide();
  });
  el.querySelector(".toast-undo")?.addEventListener("click", async (e) => {
    e.stopPropagation();
    hide();
    try {
      await undo?.();
    } catch (err) {
      toast(err?.message || "Could not undo", 5000);
    }
  });
  clearTimeout(el._hide);
  clearTimeout(cardUndoTimer);
  el._hide = setTimeout(hide, 5000);
  cardUndoTimer = el._hide;
}
function toastStatusSaved(label, undo) {
  const el = $("toast");
  if (!el) return;
  el.classList.add("toast-status");
  el.innerHTML = `<span class="toast-msg">Saved · ${escapeHtml(label || "")}</span>${undo ? `<button type="button" class="toast-undo">Undo</button>` : ""}`;
  el.classList.remove("is-err");
  el.classList.add("show");
  const hide = () => el.classList.remove("show");
  el.querySelector(".toast-undo")?.addEventListener("click", async (e) => {
    e.stopPropagation();
    hide();
    try {
      await undo?.();
    } catch (err) {
      toast(err?.message || "Could not undo", 5000);
    }
  });
  clearTimeout(el._hide);
  clearTimeout(cardUndoTimer);
  el._hide = setTimeout(hide, 5000);
  cardUndoTimer = el._hide;
}
async function undoLinkPatch(id, prev, patch) {
  const back = { role: me().role };
  if (patch.htmlUrl != null) back.htmlUrl = prev.htmlUrl || "";
  if (patch.resultUrl != null) back.resultUrl = prev.resultUrl || "";
  if (patch.sequenceUrl != null) back.sequenceUrl = prev.sequenceUrl || "";
  const ok = await updateTask(id, back, { quiet: true, stay: true, toast: "" });
  if (ok === false) return;
  const row = state.db?.tasks?.find((item) => item.id === id);
  if (row && state.openCard?.id === id) Object.assign(state.openCard, row);
  if (state.openId === id) {
    if ($("stHtml") && back.htmlUrl != null) $("stHtml").value = back.htmlUrl;
    if ($("stResult") && back.resultUrl != null) $("stResult").value = back.resultUrl;
    if ($("stSequence") && back.sequenceUrl != null) $("stSequence").value = back.sequenceUrl;
    $("drawer")?.querySelectorAll(".link-row").forEach((linkRow) => syncLinkRow(linkRow));
    if (isPhone()) paintPhoneCardLinks($("drawer"));
  }
  toast("Undone");
}
function cardChangedByName(task) {
  const rows = [...(task?.statusLog || [])].filter((row) => row && (row.actorName || row.byName));
  const last = rows[rows.length - 1];
  return String(last?.actorName || last?.byName || task?.updatedByName || "").trim();
}
function cardOverwriteSummary(task) {
  if (!task) return "";
  const bits = [];
  const live = state.db?.tasks?.find((row) => row.id === task.id) || task;
  if ($("stDeadline") && String($("stDeadline").value || "") !== String(parseDeadlineIso(live.deadline) || "")) bits.push("deadline");
  if ($("stBrief") && String($("stBrief").value || "") !== String(live.brief || "")) bits.push("brief");
  if ($("stName") && String($("stName").value || "").trim() !== String(live.name || "").trim()) bits.push("name");
  if ($("stPerson") && String($("stPerson").value || "") !== String(live.assigneeId || "")) bits.push("who");
  if ($("stProgrammer") && String($("stProgrammer").value || "") !== String(live.programmerId || "")) bits.push("DEV");
  if ($("stMotion") && String($("stMotion").value || "") !== String(live.motionId || "")) bits.push("MD");
  const hourPairs = [
    ["stAssigneeHours", live.assigneeHours],
    ["stProgrammerHours", live.programmerHours],
    ["stMotionHours", live.motionHours],
    ["stHours", live.hours],
    ["stQuoteHours", live.quoteHours],
  ];
  const sameHours = (a, b) => String(Number(a) || 0) === String(Number(b) || 0);
  const hoursDiffer = hourPairs.some(([id, value]) => $(id) && !sameHours($(id).value, value))
    || [...($("drawer")?.querySelectorAll(".play-split-row") || [])].some((row) => {
      const pid = row.querySelector(".play-split-person")?.value || "";
      const hours = row.querySelector(".play-split-hours")?.value || "";
      const kind = row.dataset.kind === "dev" ? live.programmerHelp : live.help;
      const match = (kind || []).find((item) => item && item.id === pid);
      return !match || !sameHours(match.hours, hours);
    });
  if (hoursDiffer) bits.push("hours");
  if ($("stPoNumber") && String($("stPoNumber").value || "").trim() !== String(live.poNumber || "").trim()) bits.push("PO");
  return bits.length ? bits.join(", ") : "the fields you edited";
}
function deferCardLeave(run) {
  if (cardLeaveBypass || !$("drawerBg")?.classList.contains("show")) return false;
  closeDrawer().then((ok) => {
    if (!ok) return;
    cardLeaveBypass = true;
    try { run(); } finally { cardLeaveBypass = false; }
  });
  return true;
}

function toast(msg, msOrOpts) {
  const el = $("toast");
  if (!el) return;
  const opts =
    msOrOpts && typeof msOrOpts === "object" && !Array.isArray(msOrOpts)
      ? msOrOpts
      : { ms: msOrOpts };
  const feelKind =
    opts.feel ||
    (/could not|cannot|failed|fail\b|error|must |needs |paste |only /i.test(String(msg || ""))
      ? "err"
      : "ok");
  el.innerHTML = `<span class="toast-msg">${escapeHtml(msg)}</span><button type="button" class="toast-x" aria-label="Close">×</button>`;
  el.classList.toggle("is-err", feelKind === "err");
  if (window.Feel) {
    Feel.notify(feelKind);
    Feel.open(el, false);
  } else {
    el.classList.add("show");
  }
  const hide = () => {
    if (window.Feel) Feel.close(el, false);
    else el.classList.remove("show");
  };
  el.querySelector(".toast-x")?.addEventListener("click", (e) => {
    e.stopPropagation();
    hide();
  });
  clearTimeout(el._hide);
  el._hide = setTimeout(hide, opts.ms || (isPhone() ? 5200 : 3200));
}

function setBusy(el, on, label) {
  if (!el) return;
  if (on) {
    if (el.dataset.idleLabel == null) el.dataset.idleLabel = el.textContent;
    el.dataset.idleDisabled = el.disabled ? "1" : "0";
    el.disabled = true;
    el.classList.add("is-busy");
    el.setAttribute("aria-busy", "true");
    if (label) el.textContent = label;
  } else {
    el.classList.remove("is-busy");
    el.removeAttribute("aria-busy");
    el.disabled = el.dataset.idleDisabled === "1";
    delete el.dataset.idleDisabled;
    if (el.dataset.idleLabel != null) {
      el.textContent = el.dataset.idleLabel;
      delete el.dataset.idleLabel;
    }
  }
}

function setIdleEnabled(el, on) {
  if (!el || el.classList.contains("is-busy")) return;
  el.disabled = !on;
}

function pinLooksReady(pin, door) {
  if (isPinlessLogin()) return true;
  const got = String(pin || "").trim();
  if (door === "client") return got.length >= 4;
  if (door === "mirror" || door === "studio") return /^\d{4,8}$/.test(got);
  return /^\d{4,8}$/.test(got);
}

function ownerPasswordLooksReady(password) {
  const got = String(password || "");
  const min = Number(ownerAuthMeta.minPasswordLen) || 10;
  return got.length >= min;
}

function clearLoginErr() {
  $("loginAccounts")?.querySelector(".login-err")?.remove();
}

function bindLoginGo() {
  const pin = $("loginPin");
  const ownerPassword = $("loginOwnerPassword");
  const email = $("loginEmail");
  const go = $("loginGo");
  const sync = () => {
    if (!go) return;
    if (ownerPassword) {
      setIdleEnabled(go, ownerPasswordLooksReady(ownerPassword.value));
      return;
    }
    const pinOk = pinLooksReady(pin?.value, state.loginDoor);
    const emailOk =
      state.loginDoor !== "client" || Boolean(pathClientId()) || String(email?.value || "").trim();
    setIdleEnabled(go, pinOk && emailOk);
  };
  const onEdit = () => {
    clearLoginErr();
    sync();
  };
  pin?.addEventListener("input", onEdit);
  pin?.addEventListener("change", onEdit);
  ownerPassword?.addEventListener("input", onEdit);
  ownerPassword?.addEventListener("change", onEdit);
  email?.addEventListener("input", onEdit);
  email?.addEventListener("change", onEdit);
  sync();
  setTimeout(sync, 80);
}

async function maybeOfferOwnerPassword() {
  // DL password is set on login (password field / Google), not on Client cabinets.
  if (!canDeskHop() && String(state.session?.role || "") !== "finance") return;
  if (String(state.session?.homeRole || state.session?.role || "") !== "finance") return;
  await loadOwnerAuthMeta();
}

async function submitOwnerPasswordSet() {
  const password = String($("ownerPasswordNew")?.value || "");
  const again = String($("ownerPasswordAgain")?.value || "");
  if (password !== again) {
    toast("Passwords do not match", { feel: "err" });
    return;
  }
  const out = await api("/api/owner/password", { password });
  if (out.error) {
    toast(out.error, { feel: "err" });
    return;
  }
  ownerAuthMeta = out.ownerAuth || { ...ownerAuthMeta, password: true, gate: true };
  if ($("ownerPasswordNew")) $("ownerPasswordNew").value = "";
  if ($("ownerPasswordAgain")) $("ownerPasswordAgain").value = "";
  toast("DL password saved — PIN alone no longer opens DL");
  render();
}

function refreshCreateGo() {
  const name = String($("createTaskName")?.value || "").replace(/\s+/g, " ").trim();
  setIdleEnabled($("createTaskGo"), Boolean(name));
}

function refreshEmailGo() {
  setIdleEnabled($("emailApply"), Boolean(String($("emailText")?.value || "").trim()));
}

async function api(path, payload, opts = {}) {
  if (state.previewMode) {
    if (payload) return { error: "preview only — open the live desk to save" };
    if (path === "/api/me") {
      return { session: state.session, state: state.db };
    }
    return { error: "preview only" };
  }
  const ctrl = new AbortController();
  const ms = opts.timeout || (payload ? 12000 : 8000);
  const timer = setTimeout(() => ctrl.abort(), ms);
  try {
    const res = await fetch(path, {
      method: payload ? "POST" : "GET",
      headers: { "Content-Type": "application/json" },
      credentials: "same-origin",
      body: payload ? JSON.stringify(payload) : undefined,
      signal: ctrl.signal,
    });
    const type = res.headers.get("content-type") || "";
    if (!type.includes("json")) return { error: "desk did not answer" };
    const body = await res.json();
    if (res.status === 401 && path !== "/api/me" && path !== "/api/login" && path !== "/api/logout") {
      writeSession(null);
      showLogin();
    }
    return body;
  } catch (err) {
    if (err && err.name === "AbortError") return { error: "desk timed out" };
    return { error: "desk did not answer" };
  } finally {
    clearTimeout(timer);
  }
}

function xhrSend(path, { json, body, timeout, onProgress } = {}) {
  return new Promise((resolve) => {
    const xhr = new XMLHttpRequest();
    xhr.open("POST", path);
    xhr.timeout = timeout || 600000;
    xhr.withCredentials = true;
    xhr.responseType = "text";
    if (onProgress && xhr.upload) {
      const known = body && typeof body.size === "number" ? body.size : 0;
      xhr.upload.onloadstart = () => onProgress(0, known);
      xhr.upload.onprogress = (e) => {
        onProgress(e.loaded, e.lengthComputable ? e.total : known);
      };
    }
    xhr.onload = () => {
      let data = {};
      try {
        data = JSON.parse(xhr.responseText || "{}");
      } catch {
        data = { error: "desk did not answer" };
      }
      if (xhr.status >= 400 && !data.error) data.error = `HTTP ${xhr.status}`;
      resolve(data);
    };
    xhr.onerror = () => resolve({ error: "desk did not answer" });
    xhr.ontimeout = () => resolve({ error: "desk timed out" });
    if (json !== undefined) {
      xhr.setRequestHeader("Content-Type", "application/json");
      xhr.send(JSON.stringify(json));
    } else {
      xhr.send(body);
    }
  });
}

function calendarMonth() {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}`;
}
function shiftMonth(ym, delta) {
  const [y, m] = ym.split("-").map(Number);
  const d = new Date(y, m - 1 + delta, 1);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}`;
}
function monthLabel(ym) {
  const [y, m] = ym.split("-").map(Number);
  return new Date(y, m - 1, 1).toLocaleString("en-US", { month: "long", year: "numeric" });
}
function driveMonthFolder(ym) {
  const [y, m] = ym.split("-").map(Number);
  const name = new Date(y, m - 1, 1).toLocaleString("en-US", { month: "long" });
  return `${String(m).padStart(2, "0")}_${name}`;
}
function liveMonthDriveUrl() {
  // Prefer current-month Drive folder URL when present; never sticky October.
  const meta = state.db?.meta || {};
  const ym = state.month || meta.month || "";
  const byMonth = meta.driveMonthFolders || meta.driveMonths || {};
  if (ym && byMonth[ym]) return byMonth[ym];
  return meta.driveLiveDD || meta.driveLiveMonth || "";
}
function taskMonth(t) {
  return t.month || (t.deadline && String(t.deadline).slice(0, 7)) || state.db?.meta?.month || state.month;
}
function monthTasks(opts) {
  const cid = activeClientId();
  const all = (state.db.tasks || []).filter((t) => taskMonth(t) === state.month && clientOf(t) === cid);
  if (opts?.all) return all;
  if (cid === "slotomania") return all.filter((t) => directionOf(t) === "playables");
  return all.filter((t) => directionOf(t) === state.direction);
}
function searchQuery() {
  return String(state.search || "").trim().toLowerCase();
}
function searchHtml() {
  const on = Boolean(String(state.search || "").trim());
  return `<label class="search-wrap${on ? " is-filled" : ""}">
    <input class="search" placeholder="Search project" />
    <button type="button" class="search-clear" ${on ? "" : "hidden"} aria-label="Clear search">×</button>
  </label>`;
}
function bindSearch() {
  const box = $("toolbar")?.querySelector(".search");
  const clear = $("toolbar")?.querySelector(".search-clear");
  if (!box) return;
  box.value = state.search || "";
  box.closest(".search-wrap")?.addEventListener("click", () => {
    box.focus();
  });
  box.addEventListener("input", () => {
    state.search = box.value;
    state.searchFocus = true;
    state.searchCaret = box.selectionStart;
    render();
  });
  clear?.addEventListener("click", () => {
    state.search = "";
    state.searchFocus = false;
    state.searchCaret = 0;
    render();
  });
  if (state.searchFocus) {
    const pos = typeof state.searchCaret === "number" ? state.searchCaret : box.value.length;
    box.focus();
    try {
      box.setSelectionRange(pos, pos);
    } catch {
      /* ignore */
    }
    state.searchFocus = false;
  }
}
function onMyPlayable(t) {
  const id = me().id;
  return (
    t.assigneeId === id ||
    t.programmerId === id ||
    t.motionId === id ||
    helpedOn(t, id)
  );
}
function doneKpiKey(t) {
  return isPlayables(t) ? playableStatusKey(t) : t.studioStatus || "new";
}
/**
 * Done KPI = Closed only (client accepted, finished).
 * Not Client/approve, and not status key "done"
 * (Sent to LP / Ready to send / Send · HTML → To Client).
 */
function isDoneKpiStatus(t) {
  return doneKpiKey(t) === "closed";
}
/**
 * To Client KPI = studio accepted, waiting for LP send.
 * Status key "done" + result/HTML link only:
 *   Playtika → Sent to LP · MGX → Ready to send · Playables → Send · HTML.
 * Not Art · LP / HTML · LP (LP inbox — still sendable via green button, not this filter).
 */
function isReadySendStatus(t) {
  if (!t) return false;
  if (isPlayables(t)) {
    return playableStatusKey(t) === "done" && Boolean(hrefOf(playableHtmlUrl(t)));
  }
  return t.studioStatus === "done" && Boolean(String(t.resultUrl || "").trim());
}
function isBoardMetaFilter(id) {
  return (
    id === "done" ||
    id === "readySend" ||
    id === "unassigned" ||
    id === "open" ||
    id === "late" ||
    id === "lpCheck" ||
    id === "backClient" ||
    id === "withClient" ||
    id === "who"
  );
}

function visibleTasks() {
  const q = searchQuery();
  return monthTasks().filter((t) => {
    if (q && !`${t.name} ${t.brief}`.toLowerCase().includes(q)) return false;
    if (isDesigner() && t.assigneeId !== me().id && t.motionId !== me().id && !helpedOn(t, me().id)) return false;
    if ((isArtDirector() || isProgrammer()) && !onMyPlayable(t)) return false;
    if (isTeamLead() && !leadCanSeeTask(t)) return false;
    if (!isPerformer() && state.designerFilter) {
      const f = state.designerFilter;
      if (f === "open") {
        if (!isBoardActive(t)) return false;
      } else if (f === "late") {
        if (pipelineDueBucket(t) !== "late") return false;
      } else if (f === "lpCheck") {
        if (!["tlcheck", "check"].includes(t.studioStatus)) return false;
      } else if (f === "backClient") {
        if (!["revision"].includes(t.studioStatus)) return false;
      } else if (f === "withClient") {
        if (!isClientWaitStatus(t.studioStatus)) return false;
      } else if (f === "done") {
        if (!isDoneKpiStatus(t)) return false;
      } else if (f === "readySend") {
        if (!isReadySendStatus(t)) return false;
      } else if (f === "unassigned") {
        if (isPlayables(t) ? playableAdId(t) || t.programmerId : t.assigneeId) return false;
      } else if (
        t.assigneeId !== f &&
        t.programmerId !== f &&
        t.motionId !== f &&
        !helpedOn(t, f)
      ) {
        return false;
      }
    }
    return true;
  });
}

function renderWho() {
  const p = me();
  const mail = $("whoMail");
  const sel = $("who");
  const out = $("signOut");
  const hint = $("roleHint");
  const ident = mail?.closest(".who-id");
  const badge = jobMeta(p);
  const client = isClient();
  if (ident) ident.hidden = client;
  mail.hidden = client;
  mail.textContent = client ? "" : whoLabel(p);
  // Desk Sign out lives in the avatar menu. Client doors have no sidebar, so the top bar keeps Sign out.
  const door = isClient() || isHoursPage();
  if (out) {
    out.hidden = !door;
    if (document.documentElement.classList.contains("client-page")) {
      out.setAttribute("aria-label", "Sign out");
      out.innerHTML = `<span class="sign-out-text">Sign out</span><svg class="sign-out-icon" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M10 7V5.5A1.5 1.5 0 0 1 11.5 4H19v16h-7.5A1.5 1.5 0 0 1 10 18.5V17"/><path d="M14 12H4"/><path d="M7 9l-3 3 3 3"/></svg>`;
    } else {
      out.removeAttribute("aria-label");
      out.textContent = "Sign out";
    }
  }
  const tools = out?.closest(".who-tools") || sel?.closest(".who-tools");
  if (tools) tools.hidden = !door;
  sel.hidden = true;
  sel.innerHTML = "";
  if (hint) {
    hint.hidden = client || !p;
    hint.textContent = client ? "" : badge.title || "";
    hint.className = `who-role who-role-${(badge.code || "").toLowerCase()}`;
  }
  paintDeskHop();
  // People/roles can change under a hopped seat (team edit, refresh).
  if (canDeskHop()) repairDeskHopSeat();
}

function renderMonth() {
  const here = state.month === calendarMonth();
  const short = isPhone()
    ? new Date(`${state.month || "2026-12"}-01T12:00:00`).toLocaleString("en-US", { month: "short" })
    : monthLabel(state.month);
  if (document.documentElement.classList.contains("client-page")) {
    $("monthLabel").innerHTML = `<span class="month-long">${escapeHtml(monthLabel(state.month))}</span><span class="month-short">${escapeHtml(monthLabelShort(state.month))}</span>`;
  } else {
    $("monthLabel").textContent = short;
  }
  if ($("monthMeta")) $("monthMeta").textContent = "";
  $("monthLabel").parentElement.classList.toggle("this-month", here);
}

function nearbyMonths() {
  const now = calendarMonth();
  const [y, m] = String(now || "2026-11").split("-").map(Number);
  const out = new Set();
  for (let i = -2; i <= 1; i += 1) {
    const d = new Date(y, m - 1 + i, 1);
    out.add(`${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}`);
  }
  (state.db?.tasks || []).forEach((row) => {
    const ym = taskMonth(row);
    if (ym) out.add(ym);
  });
  if (state.month) out.add(state.month);
  return [...out].sort();
}
function monthsWithClientTasks(cid = activeClientId()) {
  const out = new Set();
  (state.db?.tasks || []).forEach((t) => {
    if (clientOf(t) !== cid) return;
    const ym = taskMonth(t);
    if (ym) out.add(ym);
  });
  return [...out].sort();
}
function preferredBoardMonth(cid = activeClientId()) {
  const now = calendarMonth();
  const months = monthsWithClientTasks(cid);
  if (!months.length) return now;
  if (months.includes(now)) return now;
  // Empty calendar month (e.g. Dec 1) while work still sits in November —
  // open the latest month that actually has this client's tasks.
  return months[months.length - 1];
}
function adoptPreferredMonth(cid = activeClientId()) {
  const pick = preferredBoardMonth(cid);
  if (!pick || pick === state.month) return false;
  state.month = pick;
  localStorage.setItem(MONTH_KEY, pick);
  return true;
}
function fillMonthSelect(sel, picked) {
  if (!sel) return picked;
  const value = picked || preferredBoardMonth();
  sel.innerHTML = nearbyMonths()
    .map(
      (ym) =>
        `<option value="${escapeHtml(ym)}"${ym === value ? " selected" : ""}${ym < calendarMonth() ? ' data-sub="past"' : ""}>${escapeHtml(monthLabel(ym))}</option>`,
    )
    .join("");
  if (value && ![...sel.options].some((opt) => opt.value === value)) {
    sel.insertAdjacentHTML(
      "afterbegin",
      `<option value="${escapeHtml(value)}" selected>${escapeHtml(monthLabel(value))}</option>`,
    );
  }
  sel.value = value;
  return value;
}
function setMonth(ym) {
  if (deferCardLeave(() => setMonth(ym))) return;
  state.month = ym;
  state.selected.clear();
  state.designerFilter = null;
  state.hoursDir = null;
  state.hoursDone = false;
  state.ownerFinanceSnap = null;
  localStorage.setItem(MONTH_KEY, ym);
  // On Money, topbar month is the quick single-month jump — keep the period pop in sync.
  if (state.view === "close" || state.view === "overview") {
    const cur = calendarMonth();
    state.moneyPeriodFrom = ym;
    state.moneyPeriodTo = ym;
    state.moneyPeriodPreset =
      ym === cur ? "month" : ym === shiftMonth(cur, -1) ? "last" : "range";
    state.moneyPeriodPopOpen = false;
    state.moneyPeriodAnchor = "";
    state.finSnapCache = {};
    state.overviewLoading = false;
  }
  render();
}

function cabinetViewOn() {
  return ["report", "close", "overview", "payouts", "ownerFinance", "cabinets", "team", "crew"].includes(state.view);
}
function sideMode() {
  if (!isFinance() || isPhone()) return "pipeline";
  if (state._sideView !== state.view) {
    state._sideView = state.view;
    sessionStorage.setItem("lg-side-mode", cabinetViewOn() ? "cabinet" : "pipeline");
  }
  return sessionStorage.getItem("lg-side-mode") === "cabinet" ? "cabinet" : "pipeline";
}
function syncSideSwitch() {
  const sw = $("sideSwitch");
  const mode = sideMode();
  document.documentElement.classList.toggle("side-cabinet", mode === "cabinet");
  document.documentElement.classList.toggle("side-pipeline", mode !== "cabinet");
  if (!sw) return;
  const show = isFinance() && !isPhone() && !isClient() && !isHoursPage();
  sw.hidden = !show;
  sw.querySelectorAll("[data-side-mode]").forEach((btn) => {
    btn.classList.toggle("is-on", btn.dataset.sideMode === mode);
  });
}
function pipeScopeTasks() {
  return monthTasks().filter((t) => {
    if (isDesigner() && t.assigneeId !== me().id && t.motionId !== me().id && !helpedOn(t, me().id)) return false;
    if ((isArtDirector() || isProgrammer()) && !onMyPlayable(t)) return false;
    if (isTeamLead() && !leadCanSeeTask(t)) return false;
    return true;
  });
}
function pipeTaskParts(t) {
  let name = String(t?.name || "");
  if (/^Reskin_/i.test(name)) name = name.replace(/^Reskin_/i, "");
  const cut = name.indexOf("_");
  if (cut > 0) {
    const head = name.slice(0, cut);
    const code = head.replace(/^[A-Za-z]+-P-/, "").replace(/^[A-Za-z]+-/, "");
    const title = name.slice(cut + 1) || name;
    if (/\d/.test(code)) return { code, title };
    return { code: "", title: name };
  }
  const bare = name.replace(/^[A-Za-z]+-P-/, "");
  return { code: "", title: bare || name };
}
function pipeResultIcon() {
  return `<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M10 13a5 5 0 0 0 7.07 0l1.41-1.41a5 5 0 0 0-7.07-7.07L10 5.93"/><path d="M14 11a5 5 0 0 0-7.07 0L5.5 12.43a5 5 0 0 0 7.07 7.07L14 18.07"/></svg>`;
}
function pipeResultHtml(t) {
  const href = taskLinkUrl(t);
  const icon = pipeResultIcon();
  if (href) {
    return `<a class="pipe-result is-on" href="${escapeHtml(href)}" target="_blank" rel="noreferrer" data-tip="Open result" aria-label="Open result">${icon}</a>`;
  }
  return `<span class="pipe-result is-off" data-tip="No result link" aria-hidden="true">${icon}</span>`;
}
function statusBarColor(t) {
  const cls = statusPillClass(t);
  if (/sent|approve|preview|client/.test(cls)) return "var(--st-client)";
  if (/revision|fix/.test(cls)) return "var(--st-fix)";
  if (/check|tlcheck|done|ready/.test(cls) && !/status-new|status-closed/.test(cls)) return "var(--st-check)";
  if (/closed/.test(cls)) return "var(--st-done)";
  if (/paused|cancelled/.test(cls)) return "var(--st-paused)";
  if (/wip|todev|sfx|html|md/.test(cls)) return "var(--st-work)";
  return "var(--st-start)";
}

function renderBoardsNav() {
  const root = $("boardsNav");
  const studio = $("studioNav");
  if (!root) return;
  if (isClient() || isHoursPage()) {
    if (root.innerHTML) {
      root.innerHTML = "";
      delete root.dataset.htmlFinger;
    }
    if (studio) studio.hidden = true;
    return;
  }
  // Phone sheet still uses client groups and direction rows.
  if (isPhone()) {
    renderBoardsNavPhone();
    return;
  }
  syncBoardClient();
  const cid = activeClientId();
  const onBoard =
    state.view !== "overview" &&
    state.view !== "close" &&
    state.view !== "team" &&
    state.view !== "crew" &&
    state.view !== "payouts" &&
    state.view !== "report" &&
    state.view !== "cabinets" &&
    !cabinetViewOn();
  const performer = isPerformer() && !isFinance() && me().role !== "manager";
  const html = liveClients()
    .filter(canSeeClient)
    .filter((c) => !performer || clientHasMyWork(c.id) || c.id === cid)
    .map((c) => {
      const dirs = clientDirections(c).filter((d) => isFinance() || canSeeDirection(d.id));
      const count = monthClientOpenCount(c.id);
      const active = onBoard && c.id === cid;
      return `<button type="button" class="client-card${active ? " active" : ""}" data-nav="client" data-client="${escapeHtml(c.id)}"${active ? ' aria-current="page"' : ""}>
        <span class="client-sq${clientDotClass(c.id)}" aria-hidden="true">${escapeHtml(clientMark(c.id))}</span>
        <span class="client-copy"><span class="client-name">${escapeHtml(c.label)}</span><span class="client-dirs">${dirs.map((d) => escapeHtml(d.label)).join(" · ")}</span></span>
        <span class="client-cnt${count > 0 ? "" : " is-zero"}">${count}</span>
      </button>`;
    })
    .join("");
  setHtmlIfChanged(root, html);
  syncSideSwitch();
  if (studio) {
    // Cabinet is DL-only and always visible as its own block at the bottom.
    const dl = isFinance();
    studio.hidden = !dl;
    if ($("navCabHours")) $("navCabHours").hidden = !dl;
    if ($("navCabMoney")) $("navCabMoney").hidden = !dl;
    if ($("navCabSettings")) $("navCabSettings").hidden = !dl;
    if ($("navCabOwnerFinance")) $("navCabOwnerFinance").hidden = true;
    const sec = cabinetSection();
    $("navCabHours")?.classList.toggle("active", sec === "hours");
    $("navCabMoney")?.classList.toggle("active", sec === "money");
    $("navCabSettings")?.classList.toggle("active", sec === "settings");
  }
  syncPhoneSheetOrder();
}

function renderBoardsNavPhone() {
  const root = $("boardsNav");
  const studio = $("studioNav");
  if (!root) return;
  syncBoardClient();
  const cid = activeClientId();
  if (!state.railOpenClients || typeof state.railOpenClients !== "object") {
    state.railOpenClients = { [cid]: true };
  }
  if (state.railOpenClients[cid] == null) state.railOpenClients[cid] = true;
  const onBoard =
    state.view !== "overview" &&
    state.view !== "close" &&
    state.view !== "team" &&
    state.view !== "crew" &&
    state.view !== "payouts" &&
    state.view !== "report" &&
    state.view !== "cabinets";
  const performer = isPerformer() && !isFinance() && me().role !== "manager";
  const html = liveClients()
    .filter(canSeeClient)
    .filter((c) => !performer || clientHasMyWork(c.id) || c.id === cid)
    .map((c) => {
      const dirs = clientDirections(c).filter((d) => isFinance() || canSeeDirection(d.id));
      const open = c.id === cid;
      const count = monthClientTaskCount(c.id);
      const current = c.id === cid;
      const dirBtns = dirs
        .map((d) => {
          const active = onBoard && cid === c.id && state.direction === d.id;
          const short =
            d.id === "playables"
              ? "PLAY"
              : String(d.id).toLowerCase() === "mgx"
                ? "MGX"
                : String(d.label || d.id).slice(0, 4).toUpperCase();
          return `<button type="button" class="nav-item nav-child${active ? " active" : ""}" data-nav="board" data-client="${escapeHtml(c.id)}" data-dir="${escapeHtml(d.id)}"${active ? ' aria-current="page"' : ""}><span class="pip" aria-hidden="true"></span><span class="dir-full">${escapeHtml(d.label)}</span><span class="dir-short">${escapeHtml(short)}</span></button>`;
        })
        .join("");
      const chev = `<span class="nav-chev" aria-hidden="true"></span>`;
      const mark = clientMark(c.id);
      const cnt = count > 0 ? `<span class="rail-cnt">${count}</span>` : "";
      const head = `<button type="button" class="nav-group-h${current ? " is-current" : ""}" data-nav="expand" data-client="${escapeHtml(c.id)}" aria-expanded="${open ? "true" : "false"}"${current ? ' aria-current="true"' : ""}><span class="client-sq${clientDotClass(c.id)}" aria-hidden="true">${escapeHtml(mark)}</span><span class="client-dot${clientDotClass(c.id)}" aria-hidden="true"></span><span class="name">${escapeHtml(c.label)}</span><span class="count">${count}</span>${cnt}${chev}</button>`;
      return `<div class="nav-group${open ? " is-open" : " is-collapsed"}${current ? " is-current" : ""}" data-client="${escapeHtml(c.id)}">
        ${head}
        ${open || current ? dirBtns : ""}
      </div>`;
    })
    .join("");
  setHtmlIfChanged(root, html);
  syncSideSwitch();
  if (studio) {
    const dl = isFinance();
    studio.hidden = !dl;
    if ($("navCabHours")) $("navCabHours").hidden = !dl;
    if ($("navCabMoney")) $("navCabMoney").hidden = !dl;
    if ($("navCabSettings")) $("navCabSettings").hidden = !dl;
    if ($("navCabOwnerFinance")) $("navCabOwnerFinance").hidden = true;
    const sec = cabinetSection();
    $("navCabHours")?.classList.toggle("active", sec === "hours");
    $("navCabMoney")?.classList.toggle("active", sec === "money");
    $("navCabSettings")?.classList.toggle("active", sec === "settings");
    $("navCabOwnerFinance")?.classList.remove("active");
  }
  if (studio && sideMode() === "pipeline") studio.hidden = true;
  syncPhoneSheetOrder();
}

function openClientNav(btn) {
  if (!btn || isClient()) return;
  const cid = btn.dataset.client;
  const nav = btn.dataset.nav;
  const dir = btn.dataset.dir;
  if (nav === "client") {
    const client = liveClients().find((c) => c.id === cid) || clientMeta(cid);
    const dirs = clientDirections(client).filter((d) => isFinance() || canSeeDirection(d.id));
    if (state.view !== "board" && state.view !== "timeline" && state.view !== "excel" && state.view !== "guide") state.view = "board";
    setNavOpen(false);
    setBoardClient(cid);
    const next = lastDirFor(cid, dirs);
    if (next) setDirection(next);
    else render();
    collapseRailFlyout();
    return;
  }
  if (nav === "expand") {
    // S2 rail: click active+open client to collapse; otherwise open + focus that client.
    if (!state.railOpenClients || typeof state.railOpenClients !== "object") state.railOpenClients = {};
    if (isPhone()) {
      state.railOpenClients = { [cid]: true };
    } else if (cid === activeClientId() && state.railOpenClients[cid]) {
      state.railOpenClients[cid] = false;
      renderBoardsNav();
      return;
    } else {
      state.railOpenClients[cid] = true;
    }
    const client = liveClients().find((c) => c.id === cid) || clientMeta(cid);
    const dirs = clientDirections(client).filter((d) => isFinance() || canSeeDirection(d.id));
    if (
      state.view === "overview" ||
      state.view === "close" ||
      state.view === "team" ||
      state.view === "crew" ||
      state.view === "payouts" ||
      state.view === "cabinets" ||
      state.view === "report" ||
      state.view === "inbox"
    ) {
      state.view = "board";
    }
    setBoardClient(cid);
    if (dirs.length) setDirection(dirs[0].id);
    else render();
    return;
  }
  if (nav === "board") {
    if (
      state.view === "overview" ||
      state.view === "close" ||
      state.view === "team" ||
      state.view === "crew" ||
      state.view === "payouts" ||
      state.view === "cabinets" ||
      state.view === "report"
    ) {
      state.view = "board";
    }
    setNavOpen(false);
    setBoardClient(cid);
    setDirection(dir);
    collapseRailFlyout();
  }
}

function pinchPhoneView() {
  if (!isPhone()) {
    if (state.view === "inbox") state.view = "board";
  } else if (state.view === "excel") {
    state.view = "board";
  }
}

function phoneDirSwitchHtml() {
  const dirs = clientDirections(clientMeta(activeClientId())).filter((d) => canSeeDirection(d.id));
  if (dirs.length < 2) return "";
  return `<div class="phone-dirs">${dirs
    .map(
      (d) =>
        `<button type="button" data-dir="${escapeHtml(d.id)}" class="${state.direction === d.id ? "active" : ""}">${escapeHtml(d.label)}</button>`
    )
    .join("")}</div>`;
}

function whoIds(t) {
  const ids = [];
  const add = (id) => {
    const pid = String(id || "").trim();
    if (!pid || ids.includes(pid)) return;
    ids.push(pid);
  };
  if (isPlayables(t)) {
    add(playableAdId(t));
    playableAdSplits(t).forEach((row) => add(row.id));
    add(t.programmerId);
    playableDevSplits(t).forEach((row) => add(row.id));
    add(t.motionId);
  } else {
    add(t.assigneeId);
    helpEntries(t).forEach((row) => add(row.id));
  }
  return ids;
}
function phoneHoursLine(t) {
  if (isPerformer()) {
    const h = hoursForPerson(t, me().id);
    return h ? `${fmtHour(h)} h` : "";
  }
  if (isPlayables(t)) {
    const crew = playableCrewTotal(t);
    return crew ? `${fmtHour(crew)} h` : "";
  }
  const h = hoursOf(t);
  return h ? `${fmtHour(h)} h` : "";
}

function phoneWhoCell(t) {
  const ids = whoIds(t);
  if (!ids.length) return `<span class="phone-card-who is-empty">—</span>`;
  return `<span class="phone-card-who">${whoCell(t)}</span>`;
}

function phoneCardHtml(t) {
  const spec = statusMark(t);
  const flag = urgentMark(t);
  const cue = clientCue(t);
  const pillCls = statusPillClass(t);
  // Status chip only opens the status pop — never a dead span that opens the card.
  const chip = `<span class="pill ${pillCls} phone-status">${escapeHtml(spec.label)}<i class="phone-status-caret" aria-hidden="true">▾</i></span>`;
  const closedCls = isClosedTask(t) ? " is-closed" : "";
  return `<div class="phone-card tone-${escapeHtml(isPlayables(t) ? playableStatusKey(t) : t.studioStatus || "new")}${isUrgent(t) ? " is-urgent" : ""}${turnClass(t)}${cue ? " has-note" : ""}${closedCls}" data-id="${escapeHtml(t.id)}" role="button" tabindex="0">
    <button type="button" class="phone-card-status" data-id="${escapeHtml(t.id)}" data-status-pop="1" aria-label="${escapeHtml(spec.title)}">${chip}</button>
    <span class="phone-card-copy">
      <span class="phone-card-name" data-tip="${escapeHtml(t.name)}">${flag}${phoneListNameHtml(t)}</span>
      <span class="phone-card-go" aria-hidden="true">›</span>
    </span>
  </div>`;
}

function phoneBoardCardHtml(t) {
  // First-class phone desk card (canary/mirror). Not a squeezed sheet row.
  const spec = statusMark(t);
  const due = deadlineMark(t);
  const hours = phoneHoursLine(t);
  const flag = urgentMark(t);
  const cue = clientCue(t);
  const line = taskLine(t) || t.line || "";
  const job = cardJob(t);
  const next = job?.title ? String(job.title) : "";
  const pillCls = statusPillClass(t);
  const chip = `<button type="button" class="pill ${pillCls} status-pop-btn phone-status" data-id="${escapeHtml(t.id)}" data-status-pop="1" data-tip="${escapeHtml(spec.title)}">${escapeHtml(spec.label)}</button>`;
  const dueCls = due.cls && due.cls !== "none" ? ` is-due-${escapeHtml(due.cls)}` : "";
  const bits = [
    line ? `<span class="phone-board-line pill line-${escapeHtml(line)}">${escapeHtml(line)}</span>` : "",
    due.label && due.label !== "—"
      ? `<span class="phone-board-due${dueCls}" data-tip="${escapeHtml(due.title)}">${escapeHtml(due.label)}</span>`
      : "",
    hours ? `<span class="phone-board-hours">${escapeHtml(hours)}</span>` : "",
    cue ? `<span class="phone-board-cue">Note</span>` : "",
  ].filter(Boolean);
  return `<article class="phone-board-card tone-${escapeHtml(isPlayables(t) ? playableStatusKey(t) : t.studioStatus || "new")}${isUrgent(t) ? " is-urgent" : ""}${turnClass(t)}${cue ? " has-note" : ""}" data-id="${escapeHtml(t.id)}" role="button" tabindex="0">
    <header class="phone-board-head">
      <div class="phone-board-title">
        ${flag}<span class="phone-board-name">${escapeHtml(t.name)}</span>
      </div>
      ${chip}
    </header>
    <div class="phone-board-row">
      ${phoneWhoCell(t)}
      <div class="phone-board-bits">${bits.join("")}</div>
    </div>
    ${next ? `<p class="phone-board-next">${escapeHtml(next)}</p>` : ""}
  </article>`;
}

function noticeBoardOpts() {
  return {
    clientId: activeClientId(),
    taskClient: (taskId) => {
      const t = (state.db?.tasks || []).find((x) => x.id === taskId);
      return t ? clientOf(t) : "";
    },
  };
}

function phoneNoticeRowHtml(n, { read = false } = {}) {
  const N = window.LGNotices;
  return `<button type="button" class="phone-notice${read ? " is-read" : ""}" data-id="${escapeHtml(n.id)}" data-task="${escapeHtml(n.taskId || "")}">
      <strong>${escapeHtml(phoneNoticeTitle(N.titleOf(n)))}</strong>
      <span>${escapeHtml(stripFilePrefixText(N.detailOf(n)))}</span>
    </button>`;
}
function renderPhoneInbox() {
  const N = window.LGNotices;
  const unread = N && state.db && me()?.id ? N.forPerson(state.db, me().id, true, noticeBoardOpts()) : [];
  const kept = readClientNotices();
  const openCount = $("phoneOpenCount");
  if (openCount) {
    openCount.hidden = false;
    openCount.textContent = unread.length ? `${unread.length} new` : "";
  }
  if (!unread.length && !kept.length) {
    $("board").innerHTML = emptyStateHtml("Nothing for you right now.", "");
    return;
  }
  const groups = [];
  const map = new Map();
  for (const notice of unread) {
    if (!map.has(notice.kind)) {
      const group = { kind: notice.kind, items: [] };
      map.set(notice.kind, group);
      groups.push(group);
    }
    map.get(notice.kind).items.push(notice);
  }
  const unreadHtml = groups
    .map((group) => {
      const label = N.labelOf(group.kind, group.items[0]);
      return `<section class="phone-inbox-group">
        <h2>${escapeHtml(label)} · <span>${group.items.length}</span></h2>
        <div class="phone-inbox-card">${group.items.map((n) => phoneNoticeRowHtml(n)).join("")}</div>
      </section>`;
    })
    .join("");
  const keptHtml = kept.length
    ? `<section class="phone-inbox-group">
        <h2>Read · <span>${kept.length}</span></h2>
        <div class="phone-inbox-card">${kept.map((n) => phoneNoticeRowHtml(n, { read: true })).join("")}</div>
      </section>`
    : "";
  $("board").innerHTML = `${unreadHtml}${keptHtml}`;
  $("board").querySelectorAll(".phone-notice").forEach((el) => {
    el.addEventListener("click", async () => {
      const taskId = el.dataset.task;
      await ackNotices({ ids: [el.dataset.id] });
      if (taskId) openTask(taskId);
    });
  });
}

function phoneFilterChipsHtml() {
  if (isPerformer()) return "";
  const f = state.designerFilter || "open";
  const scope = pipeScopeTasks();
  const chip = (id, label, count, late) =>
    `<button type="button" class="pipe-filter${f === id ? " is-on" : ""}${count ? "" : " is-zero"}" data-pipe-filter="${id}">${late ? `<i class="phone-late-dot"></i>` : ""}${escapeHtml(label)} <b>${count}</b></button>`;
  return `${chip("late", "Late", scope.filter((t) => pipelineDueBucket(t) === "late").length, true)}
      ${chip("lpCheck", "LP check", scope.filter((t) => ["tlcheck", "check"].includes(t.studioStatus)).length)}
      ${chip("backClient", "Back from client", scope.filter((t) => t.studioStatus === "revision").length)}
      ${chip("withClient", "With client", scope.filter((t) => isClientWaitStatus(t.studioStatus)).length)}`;
}
function bindPhoneFilters() {
  $("board").querySelectorAll("[data-pipe-filter]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const id = btn.dataset.pipeFilter;
      if (id === "who") {
        document.documentElement.classList.toggle("phone-who-open");
        return;
      }
      state.designerFilter = state.designerFilter === id ? null : id;
      render();
    });
  });
}
function closePhoneSheet() {
  document.getElementById("phonePickSheet")?.remove();
  const bg = document.getElementById("phoneShowSheet");
  const sheet = bg?.querySelector(".phone-show-sheet");
  const drop = () => bg?.remove();
  if (sheet && isPhone() && window.LG?.sheet && sheet.classList.contains("is-open")) LG.sheet.close(sheet, drop);
  else drop();
}
function sheetWaitMs() {
  const raw = String(getComputedStyle(document.documentElement).getPropertyValue("--lg-t-sheet") || "").trim();
  const n = parseFloat(raw);
  if (!Number.isFinite(n)) return 0;
  return raw.endsWith("ms") ? n : n * 1000;
}
function paintSegThumb(seg) {
  if (!seg) return;
  seg.classList.add("lg-seg");
  let thumb = seg.querySelector(":scope > .lg-seg-thumb");
  if (!thumb) {
    thumb = document.createElement("span");
    thumb.className = "lg-seg-thumb";
    thumb.setAttribute("aria-hidden", "true");
    seg.insertBefore(thumb, seg.firstChild);
  }
  const items = [...seg.querySelectorAll(":scope > button, :scope > .ios-seg")].filter((el) => !el.classList.contains("lg-seg-thumb"));
  const i = Math.max(0, items.findIndex((el) => el.classList.contains("is-on") || el.classList.contains("on")));
  const n = Math.max(1, Math.min(4, items.length));
  seg.dataset.segN = String(n);
  seg.dataset.segOn = String(Math.min(i, n - 1));
}
function paintBoardSegs() {
  if (!isPhone()) return;
  document.querySelectorAll("#dirSwitch, .phone-show-seg, .cab-section-tabs").forEach((seg) => paintSegThumb(seg));
}
function markBoardReady() {
  document.documentElement.classList.add("board-ready");
}
function bindSheetSwipe(sheet, onClose) {
  if (!sheet || !window.LG?.sheet) return;
  LG.sheet.bind(sheet, { onClose });
}
function openLgSheet(el, opts) {
  if (!isPhone() || !el || !window.LG?.sheet) return;
  LG.sheet.open(el, opts || {});
}
function closeLgSheet(el, done) {
  if (!el || !window.LG?.sheet || !isPhone()) {
    done && done();
    return;
  }
  LG.sheet.close(el, done);
}
function phoneMonthShort(ym) {
  return String(monthLabel(ym) || "").split(" ")[0] || monthLabel(ym);
}
function phoneMonthAbbr(ym) {
  const [y, m] = String(ym || "").split("-").map(Number);
  if (!y || !m) return phoneMonthShort(ym);
  return new Date(y, m - 1, 1).toLocaleString("en-US", { month: "short" });
}
function phoneCtxKind() {
  if (!isPhone()) return "";
  if (state.view === "board") return "queue";
  if (state.view === "report") return "hours";
  if (state.view === "close" || state.view === "overview" || state.view === "payouts") return "money";
  return "";
}
function phoneShowClients() {
  return liveClients().filter((c) => canSeeClient(c));
}
function phoneFilterCount() {
  const f = state.designerFilter;
  return f && f !== "open" ? 1 : 0;
}
function phoneShowHtml(focusFilters) {
  const kind = phoneCtxKind() || "queue";
  const monthName = monthLabel(state.month);
  let clientBlock = "";
  if (kind === "queue") {
    const cur = activeClientId();
    clientBlock = phoneShowClients()
      .map((c) => {
        const on = c.id === cur;
        return `<button type="button" class="phone-show-opt${on ? " is-on" : ""}" data-show-client="${escapeHtml(c.id)}"><i class="client-dot${clientDotClass(c.id)}" aria-hidden="true"></i><span>${escapeHtml(c.label || c.id)}</span><small>${monthClientOpenCount(c.id)} open</small>${on ? `<i class="phone-show-check" aria-hidden="true">✓</i>` : ""}</button>`;
      })
      .join("");
  } else {
    const cur = kind === "hours" ? (state.hoursClient === "all" ? "all" : activeClientId()) : state.moneyClient || "all";
    const rows = [{ id: "all", label: "All" }].concat(phoneShowClients().map((c) => ({ id: c.id, label: c.label || c.id })));
    clientBlock = rows
      .map((c) => {
        const on = c.id === cur;
        const dot = c.id === "all" ? "" : `<i class="client-dot${clientDotClass(c.id)}" aria-hidden="true"></i>`;
        return `<button type="button" class="phone-show-opt${on ? " is-on" : ""}" data-show-client="${escapeHtml(c.id)}">${dot}<span>${escapeHtml(c.label)}</span>${on ? `<i class="phone-show-check" aria-hidden="true">✓</i>` : ""}</button>`;
      })
      .join("");
  }
  const dirs =
    kind === "queue"
      ? clientDirections(clientMeta(activeClientId())).filter((d) => canSeeDirection(d.id))
      : [];
  const lineBlock =
    dirs.length > 1
      ? `<div class="phone-show-lab">Line</div><div class="phone-show-seg lg-seg"><span class="lg-seg-thumb" aria-hidden="true"></span>${dirs
          .map(
            (d) =>
              `<button type="button" class="${d.id === state.direction ? "is-on" : ""}" data-show-line="${escapeHtml(d.id)}">${escapeHtml(d.label)}</button>`,
          )
          .join("")}</div>`
      : "";
  const filters =
    kind === "queue" && !isPerformer()
      ? `<div class="phone-show-lab" id="phoneShowFilters">Filter</div><div class="phone-show-filters">${phoneFilterChipsHtml()}</div>`
      : "";
  return `<div class="phone-show-lab">Client</div>
      <div class="phone-show-list">${clientBlock}</div>
      ${lineBlock}
      <div class="phone-show-lab">Month</div>
      <div class="phone-show-month"><button type="button" data-show-month="-1" aria-label="Previous month">‹</button><span class="phone-show-month-name lg-month-name">${escapeHtml(monthName)}</span><button type="button" data-show-month="1" aria-label="Next month">›</button></div>
      ${filters}
      <button type="button" class="phone-show-done">Done</button>`;
}
function ensurePhoneShowSheet(bg) {
  let sheet = bg.querySelector(".phone-show-sheet");
  if (sheet) return sheet;
  bg.innerHTML = `<div class="phone-show-sheet lg-sheet" role="dialog" aria-label="Show">
      <div class="lg-sheet-grab phone-show-grab" aria-hidden="true"><i class="lg-sheet-bar"></i></div>
      <div class="lg-sheet-head phone-show-head"><b>Show</b><span class="lg-sheet-hint">swipe down to close</span></div>
      <div class="lg-sheet-body"></div>
    </div>`;
  return bg.querySelector(".phone-show-sheet");
}
function paintPhoneShowSheet(focusFilters) {
  const bg = document.getElementById("phoneShowSheet");
  if (!bg) return;
  const sheet = ensurePhoneShowSheet(bg);
  const wasOpen = Boolean(sheet?.classList.contains("is-open"));
  const body = sheet?.querySelector(".lg-sheet-body");
  if (body) body.innerHTML = phoneShowHtml(focusFilters);
  bindPhoneShowSheet(bg, focusFilters, wasOpen);
}
function bindPhoneShowSheet(bg, focusFilters, alreadyOpen) {
  const sheet = bg.querySelector(".phone-show-sheet");
  const done = () => closePhoneSheet();
  bg.onclick = (e) => {
    if (e.target.closest(".phone-show-done")) done();
  };
  paintSegThumb(bg.querySelector(".phone-show-seg"));
  if (isPhone() && window.LG?.sheet && sheet) {
    const opts = {
      scroll: sheet.querySelector(".lg-sheet-body"),
      onClose: () => bg.remove(),
    };
    if (alreadyOpen) LG.sheet.hold(sheet, opts);
    else LG.sheet.open(sheet, opts);
  }
  bg.querySelectorAll("[data-show-client]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const id = btn.getAttribute("data-show-client");
      const kind = phoneCtxKind();
      if (kind === "hours") {
        if (!id || id === (state.hoursClient === "all" ? "all" : activeClientId())) return;
        state.hoursClient = id;
        if (id !== "all") setBoardClient(id);
        state.view = "report";
        render();
        paintPhoneShowSheet(false);
        return;
      }
      if (kind === "money") {
        if (!id || id === (state.moneyClient || "all")) return;
        state.moneyClient = id;
        if (id !== "all") {
          setBoardClient(id);
          state.hoursClient = id;
        }
        render();
        paintPhoneShowSheet(false);
        return;
      }
      if (!id || id === activeClientId()) return;
      setBoardClient(id);
      const dirs = clientDirections(clientMeta(id)).filter((d) => isFinance() || canSeeDirection(d.id));
      const next = lastDirFor(id, dirs);
      if (next) setDirection(next);
      else render();
      paintPhoneShowSheet(false);
    });
  });
  bg.querySelectorAll("[data-show-line]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const id = btn.getAttribute("data-show-line");
      if (id && id !== state.direction) setDirection(id);
      paintPhoneShowSheet(false);
    });
  });
  bg.querySelectorAll("[data-show-month]").forEach((btn) => {
    btn.addEventListener("click", () => {
      setMonth(shiftMonth(state.month, Number(btn.getAttribute("data-show-month")) || 0));
      paintPhoneShowSheet(false);
    });
  });
  bg.querySelectorAll("[data-pipe-filter]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const id = btn.dataset.pipeFilter;
      state.designerFilter = state.designerFilter === id ? null : id;
      render();
      paintPhoneShowSheet(true);
    });
  });
  if (focusFilters) {
    requestAnimationFrame(() => {
      const body = bg.querySelector(".lg-sheet-body");
      const lab = bg.querySelector("#phoneShowFilters");
      if (body && lab) body.scrollTop = Math.max(0, lab.offsetTop - 8);
    });
  }
}
function openPhoneShowSheet(opts = {}) {
  closePhoneSheet();
  const bg = document.createElement("div");
  bg.id = "phoneShowSheet";
  bg.className = "phone-show-bg";
  document.body.appendChild(bg);
  paintPhoneShowSheet(Boolean(opts.filters));
}
function openPhoneClientSheet() {
  openPhoneShowSheet();
}
function openPhoneLineSheet() {
  openPhoneShowSheet();
}
function openPhoneMonthSheet() {
  openPhoneShowSheet();
}
function closePhoneSearch() {
  document.documentElement.classList.remove("phone-search-open");
  const dock = $("phoneSearchDock");
  if (dock) {
    dock.hidden = true;
    dock.innerHTML = "";
  }
  state.search = "";
  state.searchFocus = false;
  render();
}
function openPhoneSearch() {
  document.documentElement.classList.add("phone-search-open");
  const dock = $("phoneSearchDock");
  if (!dock) return;
  dock.hidden = false;
  dock.innerHTML = `${searchHtml()}`;
  const box = dock.querySelector(".search");
  const clear = dock.querySelector(".search-clear");
  if (box) {
    box.value = state.search || "";
    box.addEventListener("input", () => {
      state.search = box.value;
      state.searchFocus = true;
      state.searchCaret = box.selectionStart;
      renderPhoneQueue();
      renderPhoneCtx();
    });
    box.focus();
  }
  if (clear) clear.hidden = false;
  clear?.addEventListener("click", () => closePhoneSearch());
}
function renderPhoneCtx() {
  const bar = $("phoneCtx");
  if (!bar) return;
  const kind = phoneCtxKind();
  const cardOpen = document.documentElement.classList.contains("card-open");
  document.documentElement.classList.toggle("phone-ctx-on", Boolean(kind) && !cardOpen);
  if (!kind || cardOpen) {
    bar.hidden = true;
    bar.innerHTML = "";
    return;
  }
  bar.hidden = false;
  let pill = "";
  let extra = "";
  if (kind === "queue") {
    const cid = activeClientId();
    const dir =
      (clientDirections(clientMeta(cid)).find((d) => d.id === state.direction) || {}).label || state.direction || "";
    pill = `<button type="button" class="phone-ctx-pill" id="phoneCtxPill"><i class="client-dot${clientDotClass(cid)}" aria-hidden="true"></i><span class="phone-ctx-copy"><b>${escapeHtml(clientMeta(cid).label)} · ${escapeHtml(dir)}</b><small>${escapeHtml(monthLabel(state.month))}</small></span><i class="phone-ctx-caret" aria-hidden="true">▾</i></button>`;
    if (!isPerformer()) {
      const n = phoneFilterCount();
      extra += `<button type="button" class="phone-ctx-btn" id="phoneCtxFilter" aria-label="Filters">☰${n ? `<b class="phone-ctx-badge">${n}</b>` : ""}</button>`;
    }
    extra += `<button type="button" class="phone-ctx-btn" id="phoneCtxSearch" aria-label="Search">⌕</button>`;
    if (canOps()) extra += `<button type="button" class="phone-ctx-btn is-add" id="phoneCtxAdd" aria-label="Create task">+</button>`;
  } else if (kind === "hours") {
    const all = state.hoursClient === "all";
    const label = all ? "All clients" : clientMeta(activeClientId()).label;
    const dot = all ? "" : `<i class="client-dot${clientDotClass(activeClientId())}" aria-hidden="true"></i>`;
    pill = `<button type="button" class="phone-ctx-pill" id="phoneCtxPill">${dot}<span class="phone-ctx-copy"><b>${escapeHtml(label)} · ${escapeHtml(phoneMonthAbbr(state.month))}</b></span><i class="phone-ctx-caret" aria-hidden="true">▾</i></button>`;
    extra = `<button type="button" class="phone-ctx-btn" id="btnHoursXlsx" aria-label="Download Excel">⤓</button>`;
  } else {
    const all = (state.moneyClient || "all") === "all";
    const label = all ? "All clients" : clientMeta(state.moneyClient).label;
    const dot = all ? "" : `<i class="client-dot${clientDotClass(state.moneyClient)}" aria-hidden="true"></i>`;
    pill = `<button type="button" class="phone-ctx-pill" id="phoneCtxPill">${dot}<span class="phone-ctx-copy"><b>${escapeHtml(label)} · ${escapeHtml(phoneMonthAbbr(state.month))}</b></span><i class="phone-ctx-caret" aria-hidden="true">▾</i></button>`;
  }
  bar.innerHTML = `${pill}${extra}`;
  $("phoneCtxPill")?.addEventListener("click", () => openPhoneShowSheet());
  $("phoneCtxFilter")?.addEventListener("click", () => openPhoneShowSheet({ filters: true }));
  $("phoneCtxSearch")?.addEventListener("click", () => openPhoneSearch());
  $("phoneCtxAdd")?.addEventListener("click", () => openCreateTask());
  if (kind === "hours") bindHoursDownload();
}
function phoneHoursRowHtml(t) {
  const spec = statusMark(t);
  return `<div class="phone-hours-row${isClosedTask(t) ? " is-closed" : ""}" data-id="${escapeHtml(t.id)}">
      <span class="pill ${statusPillClass(t)} phone-status">${escapeHtml(spec.label)}</span>
      <span class="phone-hours-name">${escapeHtml(phoneShortTitle(t))}</span>
      <b class="phone-hours-num">${fmtHour(hoursOf(t))}</b>
    </div>`;
}
function renderPhoneHours() {
  const all = state.hoursClient === "all";
  const monthRows = (state.db?.tasks || []).filter((t) => taskMonth(t) === state.month);
  const hours = monthRows.reduce((s, t) => s + hoursOf(t), 0);
  const slotHours = monthRows.filter((t) => clientOf(t) === "slotomania").reduce((s, t) => s + hoursOf(t), 0);
  const bank = playtikaBankSnap();
  const left = Number(bank?.left);
  const leftLabel = Number.isFinite(left) ? `${fmtHour(left)} h left` : "—";
  let summary = "";
  if (all) {
    summary = `<div class="phone-hours-sum">
        <div class="phone-hours-kv"><span>Playtika · hour bank</span><b>${escapeHtml(leftLabel)}</b></div>
        <div class="phone-hours-kv"><span>Hours this month</span><b>${fmtHour(hours)} h</b></div>
        <div class="phone-hours-kv"><span>Slotomania</span><b>${fmtHour(slotHours)} h</b></div>
      </div>`;
  } else {
    const cid = activeClientId();
    const rows = monthRows.filter((t) => clientOf(t) === cid);
    const clientHours = rows.reduce((s, t) => s + hoursOf(t), 0);
    summary = `<div class="phone-hours-sum"><div class="phone-hours-kv"><span>${escapeHtml(clientMeta(cid).label)}</span><b>${fmtHour(clientHours)} h</b></div></div>`;
    if (cid === "playtika") {
      summary = `<div class="phone-hours-sum">
          <div class="phone-hours-kv"><span>Playtika · hour bank</span><b>${escapeHtml(leftLabel)}</b></div>
          <div class="phone-hours-kv"><span>Hours this month</span><b>${fmtHour(clientHours)} h</b></div>
        </div>`;
    }
  }
  const clients = all ? liveClients() : liveClients().filter((c) => c.id === activeClientId());
  const groups = clients
    .flatMap((c) => {
      const tasks = monthRows.filter((t) => clientOf(t) === c.id);
      if (!tasks.length) return [];
      return reportSections(tasks).map((sec) => {
        const totalH = sec.rows.reduce((s, t) => s + hoursOf(t), 0);
        return `<div class="phone-hours-group"><span>${escapeHtml(c.label)} · ${escapeHtml(sec.label)}</span><span>${fmtHour(totalH)} h</span></div><div class="phone-hours-list">${sec.rows.map(phoneHoursRowHtml).join("")}</div>`;
      });
    })
    .join("");
  $("board").innerHTML = `${summary}${groups || emptyStateHtml(`No hours in ${monthLabel(state.month)}.`, "")}`;
  $("board").querySelectorAll(".phone-hours-row").forEach((el) => {
    el.addEventListener("click", () => openTask(el.dataset.id));
  });
}
function renderPhoneQueue() {
  const visible = visibleTasks();
  const openTasks = sortedTasks(visible.filter((t) => !isClosedTask(t)));
  const closedTasks = sortClosedNewest(visible.filter((t) => isClosedTask(t)));
  let tasks = openTasks.concat(closedTasks);
  const openN = tasks.filter((t) => isBoardActive(t)).length;
  const monthName = String(monthLabel(state.month) || "").split(" ")[0] || monthLabel(state.month);
  const empty = emptyStateHtml(`Nothing assigned in ${monthName}`, "New tasks will show up here.");
  const noneAssigned = !tasks.length && !searchQuery() && !state.designerFilter;
  document.documentElement.classList.toggle("phone-queue-empty", noneAssigned);
  // Always the proven full-width phone-queue — never phone-board cards on live.
  $("board").innerHTML = `<div class="phone-queue">${
    tasks.length ? tasks.map(phoneCardHtml).join("") : empty
  }</div>`;
  const openCount = $("phoneOpenCount");
  if (openCount) {
    openCount.hidden = false;
    openCount.textContent = `${clientMeta(activeClientId()).label} · ${monthName} · ${openN} open`;
  }
  bindPhoneFilters();
  $("board").querySelectorAll(".phone-card").forEach((el) => {
    el.addEventListener("click", (e) => {
      // Status / who chips never open the card — even a dead status span.
      if (e.target.closest("[data-status-pop], [data-who-pop], .phone-status")) return;
      closeNamePop();
      openTask(el.dataset.id);
    });
    el.addEventListener("keydown", (e) => {
      if (e.key !== "Enter" && e.key !== " ") return;
      if (e.target.closest("[data-status-pop], [data-who-pop], .phone-status")) return;
      e.preventDefault();
      closeNamePop();
      openTask(el.dataset.id);
    });
  });
  bindStatusPop($("board"));
  bindWhoPop($("board"));
  renderToolbar();
  renderPhoneCtx();
}

function unreadNoticeCount() {
  const N = window.LGNotices;
  if (!N || !state.db || !me()?.id) return 0;
  return N.forPerson(state.db, me().id, true, noticeBoardOpts()).length;
}
function readClientNotices() {
  const N = window.LGNotices;
  if (!N || !state.db || !me()?.id) return [];
  const reads = (state.db.noticeReads || {})[me().id] || {};
  return N.forPerson(state.db, me().id, false, noticeBoardOpts())
    .filter((n) => n.kind === "task.comment" && reads[n.id])
    .slice(0, 12);
}
function phoneScrollY() {
  return window.scrollY || document.documentElement.scrollTop || document.body.scrollTop || 0;
}
function syncPhoneTitleCollapse() {
  const collapsed = Boolean(isPhone() && state.view === "board" && phoneScrollY() > 28);
  document.documentElement.classList.toggle("phone-title-collapsed", collapsed);
  const top = document.querySelector(".top-row");
  if (!top) return;
  let small = document.getElementById("phoneCollapsedTitle");
  if (!isPhone()) {
    small?.remove();
    return;
  }
  if (!small) {
    small = document.createElement("button");
    small.type = "button";
    small.id = "phoneCollapsedTitle";
    small.className = "phone-collapsed-title";
    small.hidden = true;
    small.addEventListener("click", () => document.querySelector(".board-title")?.click());
    top.insertBefore(small, top.firstChild);
  }
  const label = document.querySelector(".board-title")?.textContent?.trim() || "";
  if (small.textContent !== label) small.textContent = label;
  small.hidden = !collapsed;
}
function bindPhoneTitleCollapse() {
  if (bindPhoneTitleCollapse.bound) return;
  bindPhoneTitleCollapse.bound = true;
  window.addEventListener("scroll", syncPhoneTitleCollapse, { passive: true });
  document.addEventListener("scroll", syncPhoneTitleCollapse, { passive: true, capture: true });
}
function renderPhoneBar() {
  const bar = $("phoneBar");
  const inApp = document.documentElement.classList.contains("in-app");
  const phone = inApp && isPhone();
  const queueView = phone && state.view === "board";
  document.documentElement.classList.toggle("phone-plain-top", phone && !queueView && !phoneCtxKind());
  if (!(phone && state.view === "board")) document.documentElement.classList.remove("phone-queue-empty");
  const userBtn = $("phoneUserBtn");
  if (userBtn) {
    userBtn.hidden = !phone;
    if (phone) {
      const role = me()?.role || "";
      userBtn.textContent = role === "finance" ? "DL" : initials(displayName(me()) || me()?.name || "");
      userBtn.style.background = personSwatch(me());
      userBtn.classList.toggle("is-light", personSwatchLight(personSwatch(me())));
    }
  }
  const markAll = $("phoneInboxAllTop");
  if (markAll) markAll.hidden = !(phone && state.view === "inbox" && unreadNoticeCount() > 0);
  const bankSync = $("phoneBankSync");
  if (bankSync) bankSync.hidden = !(phone && state.view === "ownerFinance");
  const openCount = $("phoneOpenCount");
  const phoneSub =
    phone &&
    (state.view === "board" ||
      state.view === "inbox" ||
      state.view === "report" ||
      state.view === "close" ||
      state.view === "overview" ||
      state.view === "payouts");
  if (openCount && !phoneSub) openCount.hidden = true;
  if (phone && state.view !== "board" && document.documentElement.classList.contains("phone-search-open")) {
    document.documentElement.classList.remove("phone-search-open");
    const dock = $("phoneSearchDock");
    if (dock) {
      dock.hidden = true;
      dock.innerHTML = "";
    }
    state.search = "";
    state.searchFocus = false;
  }
  document.documentElement.classList.toggle("phone-ui", phone);
  document.documentElement.classList.toggle("phone", phone);
  if (!phone) {
    const hint = $("pushHint");
    if (hint) hint.hidden = true;
  }
  syncRailChrome();
  bindPhoneTitleCollapse();
  syncPhoneTitleCollapse();
  if (!bar) return;
  if (!phone) {
    bar.hidden = true;
    bar.innerHTML = "";
    const ctx = $("phoneCtx");
    if (ctx) {
      ctx.hidden = true;
      ctx.innerHTML = "";
    }
    document.documentElement.classList.remove("phone-ctx-on", "phone-search-open");
    setNavOpen(false);
    paintSideSettingsFoot();
    return;
  }
  paintSideSettingsFoot();
  bar.hidden = false;
  const notices = unreadNoticeCount();
  const items = [
    { view: "board", label: "Queue" },
    { view: "inbox", label: "For you", count: notices },
  ];
  if (isFinance()) {
    items.push({ view: "report", label: "Hours" });
    items.push({ view: "close", label: "Money" });
    // Owner Finance — DL only (never manager / crew).
    if (canOwnerFinance()) items.push({ view: "ownerFinance", label: "Bank" });
  }
  setHtmlIfChanged(
    bar,
    items
      .map((item) => {
        const on =
          item.view === "inbox"
            ? state.view === "inbox"
            : item.view === "board"
              ? state.view !== "close" &&
                state.view !== "overview" &&
                state.view !== "ownerFinance" &&
                state.view !== "report" &&
                state.view !== "team" &&
                state.view !== "crew" &&
                state.view !== "payouts" &&
                state.view !== "cabinets" &&
                state.view !== "inbox"
              : item.view === "close"
                ? state.view === "close" || state.view === "overview" || state.view === "payouts"
                : state.view === item.view;
        const count =
          item.count > 0
            ? `<span class="phone-bar-count">${item.count > 9 ? "9+" : item.count}</span>`
            : "";
        return `<button type="button" class="phone-bar-btn${on ? " active" : ""}${item.count > 0 ? " has-unread" : ""}" data-phone-view="${item.view}"><i class="phone-bar-ico" aria-hidden="true">${count}</i><span>${escapeHtml(item.label)}</span></button>`;
      })
      .join("")
  );
  renderPhoneCtx();
}

function renderChrome() {
  syncDirection();
  if (state.view === "cabinets" && !isFinance()) state.view = "board";
  if (state.view === "overview" && !isFinance()) state.view = "board";
  if (state.view === "payouts" && !isFinance()) state.view = "board";
  if (state.view === "team" && !isFinance()) state.view = "board";
  if (state.view === "close" && !isFinance()) state.view = "board";
  if (state.view === "report" && !isFinance() && !isClient()) state.view = "board";
  if (state.view === "ownerFinance" && !canOwnerFinance()) state.view = "board";
  if (state.view === "crew" && !isFinance()) state.view = "board";
  document.documentElement.classList.toggle("standalone-app", isStandaloneApp());
  if ($("inboxWrap")) $("inboxWrap").hidden = isClient();
  if ($("soundWrap")) {
    // Sound lives in sidebar Settings (desktop + phone). Topbar control is redundant.
    const hideSound = true;
    $("soundWrap").hidden = hideSound;
    if (hideSound) setSoundOpen(false);
  }
  const cid = activeClientId();
  {
    const screen = boardHeading();
    document.title = screen && screen !== "Lisenbart Board" ? `${screen} — Lisenbart Board` : "Lisenbart Board";
  }
  const title = document.querySelector(".board-title");
  const overline = $("boardOverline");
  const boardLogo = $("boardLogo");
  const clientHours = isClient() || isHoursPage();
  const doorMark = $("doorMark");
  if (doorMark) doorMark.hidden = !clientHours;
  document.documentElement.classList.toggle("client-page", isClientDoor());
  if (title) {
    title.hidden = false;
    if (clientHours) {
      const label = clientMeta(cid).label;
      const kind = cid === "playtika" ? "Hours" : "Projects";
      const mon = String(monthLabel(state.month) || "").split(" ")[0] || "";
      if (overline) overline.textContent = label;
      if (isClientDoor()) {
        if (!$("spStamp")) title.innerHTML = `<span id="spStamp"></span>`;
        paintHoursStamp();
      } else {
        title.textContent = mon ? `${kind} · ${mon}` : kind;
      }
      title.removeAttribute("data-door-by");
    } else if (
      state.view === "board" ||
      state.view === "excel" ||
      state.view === "guide" ||
      state.view === "timeline"
    ) {
      title.removeAttribute("data-door-by");
      const client = clientMeta(cid).label;
      const dir =
        (clientDirections(clientMeta(cid)).find((d) => d.id === state.direction) || {}).label ||
        state.direction ||
        "";
      if (overline) overline.textContent = client;
      title.textContent = dir || boardHeading();
    } else {
      title.removeAttribute("data-door-by");
      if (overline) overline.textContent = cabinetViewOn() ? "Cabinet" : clientMeta(cid).label;
      title.textContent =
        state.view === "cabinets" || state.view === "team" || state.view === "crew"
          ? "Settings"
          : boardHeading().replace(/^Settings · /, "");
    }
    if (isPhone()) {
      if (state.view === "ownerFinance") {
        const snap = state.ownerFinanceSnap;
        const sample = Boolean(snap && (snap.sample || !snap.tokenConfigured));
        title.innerHTML = sample ? `Bank <span class="bank-example">Example figures</span>` : "Bank";
      }
      if (state.view === "inbox") title.textContent = "For you";
      if (state.view === "report") title.textContent = "Hours";
      if (state.view === "close" || state.view === "payouts" || state.view === "overview") title.textContent = "Money";
      const clientBoard =
        state.view === "board" || state.view === "excel" || state.view === "guide" || state.view === "timeline";
      if (clientBoard) {
        const dirs = clientDirections(clientMeta(cid)).filter((d) => canSeeDirection(d.id));
        const dir =
          (dirs.find((d) => d.id === state.direction) || {}).label || state.direction || title.textContent;
        title.textContent = dir;
        title.removeAttribute("data-phone-dir");
      } else {
        title.removeAttribute("data-phone-dir");
      }
      const stack = document.querySelector(".title-stack");
      if (overline && stack && overline.parentElement !== stack) stack.insertBefore(overline, title);
      if (overline) overline.hidden = true;
      const openCount = $("phoneOpenCount");
      if (openCount && stack && openCount.parentElement !== stack) stack.appendChild(openCount);
      const monthName = phoneMonthShort(state.month);
      if (openCount) {
        if (clientBoard) {
          openCount.hidden = false;
        } else if (state.view === "report") {
          const who = state.hoursClient === "all" ? "All clients" : clientMeta(activeClientId()).label;
          openCount.hidden = false;
          openCount.textContent = `${who} · ${monthName}`;
        } else if (state.view === "close" || state.view === "overview" || state.view === "payouts") {
          const who = (state.moneyClient || "all") === "all" ? "All clients" : clientMeta(state.moneyClient).label;
          openCount.hidden = false;
          openCount.textContent = `${who} · ${monthName}`;
        }
      }
    }
  }
  if (boardLogo) boardLogo.hidden = true;
  const pill = document.querySelector(".top-row > .pill");
  if (pill) {
    // Design FIXES: title already carries the line as plum subtitle — no duplicate chip.
    pill.hidden = true;
  }
  const monthSwitch = document.querySelector(".month-switch");
  if (monthSwitch) {
    // Phone keeps the old month hide rules. Desktop FIX 13 shows the month on every studio page.
    const settingsView = state.view === "cabinets" || state.view === "team" || state.view === "crew";
    monthSwitch.hidden = isPhone() ? true : settingsView;
  }
  renderBoardsNav();
  renderMonth();
  if (!isPhone()) paintSideSettingsFoot();
  ensureDriveStatus();

  // Cabinet / Studio pages are not desk tabs (Pipeline · Excel · Guide).
  const deskView =
    state.view !== "overview" &&
    state.view !== "close" &&
    state.view !== "team" &&
    state.view !== "crew" &&
    state.view !== "payouts" &&
    state.view !== "report" &&
    state.view !== "inbox" &&
    state.view !== "cabinets" &&
    state.view !== "ownerFinance";
  const tabs = [];
  if (isClient()) {
    tabs.push({ id: "report", label: clientMeta(cid).label });
  } else if (deskView) {
    tabs.push({
      id: "board",
      label: isPerformer() ? "My projects" : isTeamLead() ? "All projects" : "Tasks",
    });
    if (!isPhone()) tabs.push({ id: "timeline", label: "Timeline" });
    if (!isPhone()) tabs.push({ id: "excel", label: "Table" });
    if (!isPhone()) tabs.push({ id: "guide", label: "How it works" });
  }
  // Legacy Ready to send tab → Pipeline (To Client KPI removed).
  if (state.view === "ready") {
    state.view = "board";
    if (state.designerFilter === "readySend") state.designerFilter = null;
  }
  if (
    !isClient() &&
    !deskView &&
    !["overview", "close", "team", "crew", "payouts", "report", "inbox", "cabinets", "ownerFinance", "timeline"].includes(state.view)
  ) {
    state.view = "board";
  }
  const views = $("views");
  if (tabs.length <= 1) {
    if (views) {
      if (views.innerHTML) {
        views.innerHTML = "";
        delete views.dataset.htmlFinger;
      }
      views.hidden = true;
    }
  } else if (views) {
    views.hidden = false;
    const taskCount = !isPhone() && deskView ? pipeScopeTasks().length : 0;
    setHtmlIfChanged(
      views,
      tabs
        .map((t) => {
          const count =
            t.id === "board" && !isPhone()
              ? `<span class="view-count">${taskCount}</span>`
              : "";
          return `<button type="button" class="view-tab ${state.view === t.id ? "active" : ""}" data-view="${t.id}" role="tab" aria-selected="${state.view === t.id ? "true" : "false"}">${t.label}${count}</button>`;
        })
        .join("")
    );
  }
  paintClientHeader();
}

function paintClientHeader() {
  const stack = document.querySelector(".title-stack");
  const title = document.querySelector(".board-title");
  const overline = $("boardOverline");
  let sw = $("dirSwitch");
  if (!stack || !title || isPhone() || isClient() || isHoursPage()) {
    stack?.classList.remove("is-client-head");
    if (sw) sw.hidden = true;
    return;
  }
  const boardView =
    state.view === "board" || state.view === "excel" || state.view === "guide" || state.view === "timeline";
  if (!boardView) {
    stack.classList.remove("is-client-head");
    if (overline) overline.hidden = false;
    if (sw) sw.hidden = true;
    return;
  }
  const cid = activeClientId();
  const client = clientMeta(cid);
  const dirs = clientDirections(client).filter((d) => isFinance() || canSeeDirection(d.id));
  stack.classList.add("is-client-head");
  if (overline) overline.hidden = true;
  title.innerHTML = `<span class="client-sq hdr-sq${clientDotClass(cid)}" aria-hidden="true">${escapeHtml(clientMark(cid))}</span><span class="hdr-name">${escapeHtml(client.label)}</span>`;
  if (!sw) {
    sw = document.createElement("div");
    sw.id = "dirSwitch";
    sw.className = "ios-segment dir-switch";
    sw.addEventListener("click", (e) => {
      const b = e.target.closest("[data-dir]");
      if (!b || b.classList.contains("is-on")) return;
      setDirection(b.dataset.dir);
    });
    stack.appendChild(sw);
  }
  sw.hidden = false;
  sw.classList.toggle("is-single", dirs.length < 2);
  const shown = [...dirs].sort((a, b) => {
    const rank = (id) => (id === "playables" ? 0 : id === "mgx" ? 1 : 2);
    return rank(a.id) - rank(b.id);
  });
  sw.innerHTML = shown
    .map(
      (d) =>
        `<button type="button" class="ios-seg${d.id === state.direction ? " is-on" : ""}" data-dir="${escapeHtml(d.id)}"${dirs.length < 2 ? " disabled" : ""}>${escapeHtml(d.label)}</button>`,
    )
    .join("");
}

function bindToolbarActions() {
  bindSearch();
  $("btnCreateTask")?.addEventListener("click", openCreateTask);
  $("btnEmail")?.addEventListener("click", () => {
    const title = $("emailModal")?.querySelector("h3");
    if (title) title.textContent = "Shift list";
    $("emailModal").classList.add("show");
    refreshEmailGo();
  });
  $("btnClientLink")?.addEventListener("click", copyClientPage);
  $("toolbarMore")?.addEventListener("click", (e) => {
    e.stopPropagation();
    const menu = $("toolbarMoreMenu");
    if (!menu) return;
    const open = menu.hidden;
    menu.hidden = !open;
    $("toolbarMore")?.setAttribute("aria-expanded", open ? "true" : "false");
  });
  $("toolbarMoreMenu")?.querySelectorAll("[data-toolbar-proxy]").forEach((el, i) => {
    el.addEventListener("click", (e) => {
      const src = $("toolbar")?.querySelectorAll(".toolbar-actions button, .toolbar-actions a")[i];
      const menu = $("toolbarMoreMenu");
      if (menu) menu.hidden = true;
      if (!src) return;
      if (src.tagName === "A") return;
      e.preventDefault();
      src.click();
    });
  });
  bindDriveButtons();
}
function toolbarMenuHtml(actions) {
  return String(actions || "").replace(/\sid="[^"]*"/g, "").replace(/<(button|a)\b/g, '<$1 data-toolbar-proxy="1"');
}
function renderToolbar() {
  const bar = $("toolbar");
  if (!bar) return;
  if (
    state.view === "team" ||
    state.view === "crew" ||
    state.view === "payouts" ||
    state.view === "cabinets" ||
    state.view === "overview" ||
    state.view === "close" ||
    state.view === "ownerFinance" ||
    state.view === "guide" ||
    state.view === "inbox" ||
    state.view === "report"
  ) {
    // Money · Hours / Finance / Payouts: no Search project strip (empty bar was a leftover line).
    if (bar.innerHTML) {
      bar.innerHTML = "";
      delete bar.dataset.htmlFinger;
    }
    return;
  }
  if (isPhone()) {
    if (bar.innerHTML) {
      bar.innerHTML = "";
      delete bar.dataset.htmlFinger;
    }
    return;
  }
  const clientLabel = clientMeta(activeClientId()).label;
  if (state.view === "excel") {
    const sl = activeClientId() === "slotomania";
    const hoursDrive = sl ? "" : state.db?.meta?.driveLiveExcel || "";
    const actions = `
      ${isFinance() && !sl ? `<button type="button" class="btn quiet" id="btnDrivePull">Read Drive</button>` : ""}
      ${hoursDrive ? `<a class="btn quiet" href="${escapeHtml(hoursDrive)}" target="_blank" rel="noreferrer">Open Drive</a>` : ""}
      ${canOps() ? `<button class="btn ghost quiet" id="btnClientLink">Copy ${escapeHtml(clientLabel)} link</button>` : ""}
    `;
    const html = `
      ${canOps() ? `<button type="button" class="btn primary" id="btnCreateTask">+ Create task</button>` : ""}
      ${searchHtml()}
      <span class="toolbar-spacer" aria-hidden="true"></span>
      <span class="toolbar-actions">${actions}</span>
      <button type="button" class="btn quiet toolbar-more" id="toolbarMore" aria-label="More actions" aria-expanded="false">···</button>
      <div class="toolbar-more-menu" id="toolbarMoreMenu" hidden>${toolbarMenuHtml(actions)}</div>
    `;
    if (setHtmlIfChanged(bar, html)) bindToolbarActions();
    return;
  }
  const drive = liveMonthDriveUrl();
  const actions = isExecView()
    ? `${drive ? `<a class="btn quiet" href="${escapeHtml(drive)}" target="_blank" rel="noreferrer">Open Drive</a>` : ""}`
    : `
      ${activeClientId() === "slotomania" || activeClientId() === "playtika" || state.direction === "playables" ? "" : `<button class="btn quiet" id="btnEmail">Shift email</button>`}
      ${drive ? `<a class="btn quiet" href="${escapeHtml(drive)}" target="_blank" rel="noreferrer">Open Drive</a>` : ""}
      ${canOps() ? `<button class="btn ghost quiet" id="btnClientLink">Copy ${escapeHtml(clientLabel)} link</button>` : ""}
    `;
  const html = isExecView()
    ? `
      ${searchHtml()}
      <span class="toolbar-spacer" aria-hidden="true"></span>
      <span class="toolbar-actions">${actions}</span>
    `
    : `
      ${canOps() && (state.view === "board" || state.view === "timeline" || state.view === "excel") ? `<button type="button" class="btn primary" id="btnCreateTask">+ Create task</button>` : ""}
      ${searchHtml()}
      <span class="toolbar-spacer" aria-hidden="true"></span>
      <span class="toolbar-actions">${actions}</span>
      <button type="button" class="btn quiet toolbar-more" id="toolbarMore" aria-label="More actions" aria-expanded="false">···</button>
      <div class="toolbar-more-menu" id="toolbarMoreMenu" hidden>${toolbarMenuHtml(actions)}</div>
    `;
  if (setHtmlIfChanged(bar, html)) bindToolbarActions();
}
async function copyClientPage() {
  const label = clientMeta(activeClientId()).label;
  const ok = await copyText(clientLink());
  toast(ok ? `${label} link copied` : "Copy failed");
}

function refreshCreateMonthHint() {
  const land = String($("createTaskMonth")?.value || "");
  const hint = $("createTaskMonthHint");
  const more = $("createTaskMonthMore");
  const now = calendarMonth();
  if (!hint || !land) return;
    if (land === now) {
    hint.textContent = monthLabel(land);
    hint.classList.remove("is-warn");
    hint.hidden = true;
    if (more) more.open = false;
  } else {
    hint.textContent = `${monthLabel(land)} · not this month`;
    hint.classList.add("is-warn");
    hint.hidden = false;
    if (more) more.open = true;
  }
}

function openCreateTask() {
  if (!canOps()) return;
  $("createTaskErr").textContent = "";
  $("createTaskName").value = "";
  const cid = activeClientId();
  const sl = cid === "slotomania";
  const pt = cid === "playtika";
  const name = $("createTaskName");
  const now = calendarMonth();
  fillMonthSelect($("createTaskMonth"), now);
  refreshCreateMonthHint();
  if (name) name.placeholder = sl ? "Coin Cruiser" : pt ? "13580276486" : "DS-P-060_MergeSolitaire";
  const where = $("createTaskWhere");
  if (where) {
    const line = state.direction === "playables" ? "Playables" : "MGX";
    where.textContent = `${clientMeta(cid).label} · ${line}`;
  }
  $("createTaskModal").classList.add("show");
  refreshCreateGo();
  $("createTaskName").focus();
}
function closeCreateTask() {
  $("createTaskModal").classList.remove("show");
}
let pendingDeleteIds = [];

function closeTaskDelete() {
  pendingDeleteIds = [];
  $("taskDelModal")?.classList.remove("show");
}

function askDeleteTasks(ids) {
  const list = [...new Set((ids || []).filter(Boolean))];
  if (!list.length || !canOps()) return;
  pendingDeleteIds = list;
  const first = state.db.tasks.find((x) => x.id === list[0]);
  const titleEl = $("taskDelTitle");
  const introEl = $("taskDelIntro");
  if (titleEl) {
    titleEl.textContent =
      list.length === 1
        ? `Delete ${first?.name || "this project"}?`
        : `Delete ${list.length} projects?`;
  }
  if (introEl) {
    introEl.textContent =
      "This removes it from the board and moves the Drive folder to trash. You cannot undo this.";
  }
  $("taskDelModal")?.classList.add("show");
}

async function confirmDeleteTasks() {
  const list = [...pendingDeleteIds];
  if (!list.length) return;
  const go = $("taskDelConfirm");
  if (go?.classList.contains("is-busy")) return;
  setBusy(go, true, "Deleting…");
  const path = list.length === 1 ? "/api/tasks/delete" : "/api/tasks/delete-many";
  const body =
    list.length === 1
      ? { id: list[0], role: me().role, actorId: me().id }
      : { ids: list, role: me().role, actorId: me().id };
  try {
    const out = await api(path, body);
    if (out.error || !out.state) {
      toast(out.error || "Could not delete");
      return;
    }
    closeTaskDelete();
    applyState(out.state);
    closeDrawer({ force: true });
    toast(
      list.length === 1
        ? "Deleted on the board. Drive trash and Excel catch up in the background."
        : `Deleted ${list.length} on the board. Drive and Excel catch up in the background.`
    );
  } finally {
    setBusy(go, false);
  }
}
async function submitCreateTask() {
  const name = String($("createTaskName")?.value || "").replace(/\s+/g, " ").trim();
  const err = $("createTaskErr");
  if (!name) {
    if (err) err.textContent = "Paste the full project name";
    refreshCreateGo();
    return;
  }
  const go = $("createTaskGo");
  if (go?.classList.contains("is-busy")) return;
  const ym = String($("createTaskMonth")?.value || calendarMonth());
  const now = calendarMonth();
  if (ym < now) {
    const ok = await LG.confirm({
      title: `Create in ${monthLabel(ym)}?`,
      text: `Create this project in ${monthLabel(ym)}? This month is ${monthLabel(now)}. Cancel unless the hours really belong in ${monthLabel(ym)}.`,
      ok: "Create",
    });
    if (!ok) return;
  }
  if (err) err.textContent = "";
  const wait = $("createTaskWait");
  if (wait) wait.hidden = false;
  setBusy(go, true, "Creating…");
  const cancel = $("createTaskCancel");
  if (cancel) cancel.disabled = true;
  let payload = {
    name,
    month: ym,
    role: me().role,
    actorId: me().id,
    direction: activeClientId() === "slotomania" ? "playables" : activeClientId() === "playtika" ? "mgx" : state.direction,
    clientId: activeClientId(),
  };
  if (activeClientId() === "playtika") payload.line = "SGH";
  if (activeClientId() === "slotomania") payload.line = "SL";
  let out = {};
  try {
    out = await api("/api/tasks/create", payload);
  } finally {
    if (wait) wait.hidden = true;
    setBusy(go, false);
    if (cancel) cancel.disabled = false;
  }
  if (out.error || !out.state) {
    if (err) err.textContent = out.error || "Could not create the task";
    return;
  }
  applyState(out.state);
  closeCreateTask();
  if (ym && ym !== state.month) setMonth(ym);
  toast(`Task on ${monthLabel(ym)}. Drive folder and Excel catch up in the background.`);
  if (out.task?.id) {
    if (out.drive?.queued) state.driveQueued[out.task.id] = true;
    openTask(out.task.id);
    if (isPhone()) focusPhoneBriefEditor();
  }
}

function focusPhoneBriefEditor() {
  const pin = $("pinFold");
  const brief = $("stBrief");
  if (!pin || !brief || brief.readOnly) return;
  pin.classList.remove("is-folded");
  const btn = $("pinFoldBtn");
  btn?.setAttribute("aria-expanded", "true");
  const cue = btn?.querySelector(".pin-fold-cue");
  if (cue) cue.textContent = "Hide";
  brief.focus();
}

function renderPlaytikaBankPanel() {
  const panel = $("ptBankPanel");
  if (!panel) return;
  const desk =
    activeClientId() === "playtika" &&
    !isClient() &&
    !["overview", "close", "team", "crew", "payouts", "guide", "report", "inbox"].includes(state.view);
  if (!desk || !canEditPlaytikaBank() || !state.ptBankOpen) {
    panel.hidden = true;
    panel.innerHTML = "";
    return;
  }
  const bank = playtikaBankSnap();
  panel.hidden = false;
  panel.innerHTML = playtikaBankEditHtml(bank);
  bindPlaytikaBankEdit();
}

function playtikaBankTopKpisHtml(bank) {
  if (!bank) return "";
  const open = state.ptBankOpen && canEditPlaytikaBank();
  const low = bank.low ? " is-low" : "";
  const press = canEditPlaytikaBank()
    ? `data-pt-bank-kpi="1" aria-pressed="${open ? "true" : "false"}" aria-controls="ptBankPanel"`
    : `data-pt-bank-kpi="1"`;
  const carry = bank.carry != null ? bank.carry : 0;
  const orderHours = bank.orderHours != null ? bank.orderHours : bank.ordered;
  const used = kpiChipHtml({
    id: "kpiPtUsed",
    value: fmtReportNum(bank.used, 1),
    label: "Used",
    on: open,
    pressable: canEditPlaytikaBank(),
    extraClass: `is-bank${low}`,
    attrs: press,
    title: "Hour bank",
  });
  const left = kpiChipHtml({
    id: "kpiPtLeft",
    value: fmtReportNum(bank.left, 1),
    label: bank.low ? "Left · order" : "Left",
    on: open,
    pressable: canEditPlaytikaBank(),
    extraClass: `is-bank pt-bank-left${low}`,
    attrs: press,
    title: "Hour bank",
  });
  // Phone: only Used + Left in the strip (Carry/Orders live in the bank editor).
  if (isPhone()) return `${used}${left}`;
  return `${kpiChipHtml({
    id: "kpiPtCarry",
    value: fmtReportNum(carry, 1),
    label: "Carry",
    on: open,
    pressable: canEditPlaytikaBank(),
    extraClass: `is-bank${low}`,
    attrs: press,
    title: "Hour bank",
  })}${kpiChipHtml({
    id: "kpiPtOrders",
    value: fmtReportNum(orderHours, 1),
    label: "Orders",
    on: open,
    pressable: canEditPlaytikaBank(),
    extraClass: `is-bank${low}`,
    attrs: press,
    title: "Hour bank",
  })}${kpiChipHtml({
    id: "kpiPtPaid",
    value: fmtReportNum(bank.paidHours != null ? bank.paidHours : 0, 1),
    label: "Paid",
    on: open,
    pressable: canEditPlaytikaBank(),
    extraClass: `is-bank${low}`,
    attrs: press,
    title: "Quoted hours already paid",
  })}${used}${left}`;
}

function kpiChipHtml({ id, value, label, on, title, pressable, extraClass, attrs }) {
  const cls = `kpi-chip${on ? " on" : ""}${extraClass ? ` ${extraClass}` : ""}`;
  const body = `<b>${value}</b><span>${escapeHtml(label)}</span>`;
  if (!pressable) return `<span class="${cls}">${body}</span>`;
  return `<button type="button" class="${cls}" id="${escapeHtml(id || "")}" aria-pressed="${on ? "true" : "false"}" data-tip="${escapeHtml(title || label)}" ${attrs || ""}>${body}</button>`;
}

function renderKpis() {
  if (isPhone() && (state.view === "board" || state.view === "excel" || state.view === "timeline")) {
    if ($("kpis")) $("kpis").innerHTML = "";
    renderPlaytikaBankPanel();
    return;
  }
  if (
    state.view === "overview" ||
    state.view === "close" ||
    state.view === "team" ||
    state.view === "crew" ||
    state.view === "payouts" ||
    state.view === "cabinets" ||
    state.view === "guide" ||
    state.view === "report" ||
    state.view === "inbox" ||
    state.view === "ownerFinance"
  ) {
    $("kpis").innerHTML = "";
    renderPlaytikaBankPanel();
    return;
  }
  const tasks = visibleTasks();
  if (isPerformer() && state.view !== "excel") {
    const hours = tasks.reduce((s, t) => s + hoursForPerson(t, me().id), 0);
    const active = tasks.filter((t) => isBoardActive(t)).length;
    if (isPhone()) {
      $("kpis").innerHTML = `<div class="pipe-filters performer-tiles" role="group" aria-label="My month">
      <div class="pipe-tile"><span class="lb">Mine</span><b>${tasks.length}</b><small>this month</small></div>
      <div class="pipe-tile"><span class="lb">Active</span><b class="${active ? "" : "is-zero"}">${active}</b><small>not closed</small></div>
      <div class="pipe-tile"><span class="lb">Hours</span><b>${hours.toFixed(1)} h</b><small>my hours</small></div>
    </div>`;
    } else {
      $("kpis").innerHTML = `<div class="performer-sum" role="group" aria-label="My month">
        <span class="fix13-sum"><b>${tasks.length}</b> tasks · <b>${fmtHour(hours)} h</b></span>
        <div class="fix13-strip">
          <div><small>Mine</small><b>${tasks.length}</b></div>
          <div><small>Active</small><b>${active}</b></div>
          <div><small>Hours</small><b>${fmtHour(hours)} h</b></div>
        </div>
      </div>`;
    }
    renderPlaytikaBankPanel();
    return;
  }
  // Drop stale To Client filter — chip is gone.
  if (state.designerFilter === "readySend") state.designerFilter = null;
  if (state.designerFilter === "done") state.designerFilter = null;
  // FIX2 §3: quick-filter chips instead of stat pills.
  if (state.view === "board" || state.view === "excel" || state.view === "timeline") {
    const f = state.designerFilter || "open";
    const scope = pipeScopeTasks();
    const lateRows = scope.filter((t) => pipelineDueBucket(t) === "late");
    const oldest = lateRows.reduce((n, t) => {
      const d = deadlineMark(t);
      if (!d.iso) return n;
      const days = Math.round((new Date(`${d.iso}T12:00:00`) - new Date().setHours(12, 0, 0, 0)) / -86400000);
      return Math.max(n, days);
    }, 0);
    const hours = scope.reduce((s, t) => s + deskHours(t), 0);
    const tile = (id, label, count, sub, late) =>
      `<button type="button" class="pipe-tile${f === id ? " is-on" : ""}${count ? "" : " is-zero"}" data-pipe-filter="${id}">
        <span class="lb">${late ? "<i></i>" : ""}${escapeHtml(label)}</span>
        <b class="${count ? "" : "is-zero"}">${count}</b>
        ${isPhone() ? `<small>${escapeHtml(sub)}</small>` : ""}
      </button>`;
    const bankHtml =
      activeClientId() === "playtika" && playtikaBankSnap()
        ? `<div class="pipe-bank${isPhone() ? "" : " fix13-strip"}">${
            isPhone() ? "" : `<div class="fix13-cap">Hour bank</div>`
          }${playtikaBankTopKpisHtml(playtikaBankSnap())}</div>`
        : "";
    const filters = isPhone()
      ? `<div class="pipe-filters" role="group" aria-label="Quick filters">
      ${tile("late", "Late", lateRows.length, oldest ? `oldest · ${oldest} days` : "none late", true)}
      ${tile("lpCheck", "LP check", scope.filter((t) => ["tlcheck", "check"].includes(t.studioStatus)).length, "waiting for LP", false)}
      ${tile("backClient", "Back from client", scope.filter((t) => t.studioStatus === "revision").length, "needs fixing", false)}
      ${tile("withClient", "With client", scope.filter((t) => isClientWaitStatus(t.studioStatus)).length, "waiting for feedback", false)}
    </div>`
      : `<div class="fix13-filters pipe-filters" role="group" aria-label="Quick filters">
      <span class="fix13-sum"><b>${scope.length}</b> tasks · <b>${fmtHour(hours)} h</b></span>
      ${tile("late", "Late", lateRows.length, "", true)}
      ${tile("lpCheck", "LP check", scope.filter((t) => ["tlcheck", "check"].includes(t.studioStatus)).length, "", false)}
      ${tile("backClient", "Back from client", scope.filter((t) => t.studioStatus === "revision").length, "", false)}
      ${tile("withClient", "With client", scope.filter((t) => isClientWaitStatus(t.studioStatus)).length, "", false)}
    </div>`;
    $("kpis").innerHTML = `${filters}${bankHtml}`;
    $("kpis").querySelectorAll("[data-pipe-filter]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const id = btn.dataset.pipeFilter;
        state.designerFilter = state.designerFilter === id ? null : id;
        if (state.view === "excel" || state.view === "guide") state.view = "board";
        render();
      });
    });
    $("kpis").querySelectorAll("[data-pt-bank-kpi]").forEach((el) => {
      el.addEventListener("click", () => {
        if (!canEditPlaytikaBank()) return;
        state.ptBankOpen = !state.ptBankOpen;
        render();
      });
    });
    renderPlaytikaBankPanel();
    return;
  }
  const month = monthTasks();
  const hours = month.reduce((s, t) => s + deskHours(t), 0);
  const doneCount = month.filter((t) => isDoneKpiStatus(t)).length;
  const bank = activeClientId() === "playtika" ? playtikaBankSnap() : null;
  const projectWord = month.length === 1 ? "project" : "projects";
  $("kpis").innerHTML = `<div class="kpi-strip" role="group" aria-label="Month summary">
    ${kpiChipHtml({ value: String(month.length), label: projectWord })}
    ${kpiChipHtml({ value: `${hours.toFixed(1)} h`, label: "hours" })}
    ${kpiChipHtml({ value: String(doneCount), label: "Done" })}
    ${bank ? playtikaBankTopKpisHtml(bank) : ""}
  </div>`;
  if (bank && canEditPlaytikaBank()) {
    $("kpis").querySelectorAll("[data-pt-bank-kpi]").forEach((el) => {
      el.addEventListener("click", () => {
        state.ptBankOpen = !state.ptBankOpen;
        render();
      });
    });
  }
  renderPlaytikaBankPanel();
}

function avatarPeerNames() {
  return (state.db?.people || []).map((p) => displayName(p) || p.name || "").filter(Boolean);
}
function initials(name) {
  const raw = String(name || "?").trim() || "?";
  return raw.slice(0, 1);
}
function monogramForGroup(name, color, group) {
  const raw = String(name || "?").trim() || "?";
  const first = raw.slice(0, 1);
  const same = (group || []).filter((row) => {
    const other = String(row.name || "").trim();
    return other.slice(0, 1).toLocaleLowerCase() === first.toLocaleLowerCase() && row.color === color;
  });
  if (same.length <= 1) return first;
  return raw.slice(0, 2) || first;
}
function avatarHtml(p, name, group) {
  const label = name || displayName(p) || p?.name || "?";
  const bg = personSwatch(p);
  const inner = p?.avatarStar ? "🌟" : escapeHtml(monogramForGroup(label, bg, group));
  return `<span class="avatar${p?.avatarStar ? " is-star" : ""}${personSwatchLight(bg) ? " is-light" : ""}" style="background:${bg}">${inner}</span>`;
}
function fmtHour(n) {
  const x = Number(n);
  return (Number.isFinite(x) ? x : 0).toFixed(1);
}
function dueLine(t) {
  const mark = deadlineMark(t);
  if (!mark.iso) return { cls: "none", text: "", title: "No deadline" };
  const due = new Date(`${mark.iso}T12:00:00`);
  const today = new Date();
  today.setHours(12, 0, 0, 0);
  const days = Math.round((due - today) / 86400000);
  const dateLbl = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short" }).format(due);
  if ((t.studioStatus || "") === "closed") return { cls: "closed", text: `${dateLbl} · closed`, title: "Closed" };
  if (days < 0) return { cls: "late", text: `${dateLbl} · ${-days}d late`, title: mark.title };
  if (days === 0) return { cls: "soon", text: `${dateLbl} · today`, title: "Due today" };
  return { cls: days <= 7 ? "week" : "ok", text: `${dateLbl} · in ${days}d`, title: mark.title };
}
function listNameHtml(t) {
  const parts = pipeTaskParts(t);
  return `${parts.code ? `<span class="pipe-code">${escapeHtml(parts.code)}</span>` : ""}<span class="name-text">${escapeHtml(parts.title || t?.name || "")}</span>`;
}
function phoneShortTitle(t) {
  const parts = pipeTaskParts(t);
  let title = String(parts.title || t?.name || "");
  if (!parts.code) {
    const m = String(t?.name || "").match(/^(\d{2,4})[-_](.+)$/);
    if (m) title = m[2];
  }
  return title || String(t?.name || "");
}
function phoneListNameHtml(t) {
  return `<span class="name-text">${escapeHtml(phoneShortTitle(t))}</span>`;
}
function phoneNoticeTitle(text) {
  let s = stripFilePrefixText(text);
  const cut = s.indexOf("_");
  if (cut > 0 && /\d/.test(s.slice(0, cut))) s = s.slice(cut + 1);
  return s.replace(/^\d{2,4}[-_]/, "") || s;
}
function stripFilePrefixText(text) {
  return String(text || "")
    .replace(/\bReskin_/gi, "")
    .replace(/\b[A-Za-z]{1,4}-P-(?=[^\s·]+)/g, "");
}
function jobMeta(p) {
  return JOB_BADGE[p?.role] || { code: "?", title: ROLE_LABEL[p?.role] || p?.role || "" };
}
function jobBadgeHtml(p) {
  const b = jobMeta(p);
  return `<span class="job-badge job-${escapeHtml(b.code.toLowerCase())}" data-tip="${escapeHtml(b.title)}">${escapeHtml(b.code)}</span>`;
}
function personCell(id) {
  const p = person(id);
  if (!p) return `<span class="empty">unassigned</span>`;
  return `<span class="person">${avatarHtml(p)}${escapeHtml(displayName(p))}${jobBadgeHtml(p)}</span>`;
}
/** Payouts person cell (Design): avatar · name · seat tag · muted note. */
function finWhoHtml(pOrId, opts = {}) {
  const p = typeof pOrId === "string" ? person(pOrId) : pOrId;
  if (!p) return `<span class="empty">unassigned</span>`;
  const legal = String(opts.legal != null ? opts.legal : p.legalName || "").trim();
  const seatNote = String(opts.seatNote || "").trim();
  const seat = jobMeta(p).code;
  const fop = !seatNote && personIsFop(p) ? "FOP" : "";
  const under = [seatNote, fop, legal].filter(Boolean).join(" · ");
  // Payouts/Money: open the person card in place — never leave the page for Team.
  const open = isFinance()
    ? ` role="button" tabindex="0" data-open-person="${escapeHtml(p.id)}" data-tip="Open profile"`
    : "";
  return `<div class="fin-who${isFinance() ? " is-openable" : ""}"${open}>
            <div class="fin-who-main">
              ${avatarHtml(p)}
              <span class="fin-who-copy">
                <span class="fin-who-name">${escapeHtml(displayName(p))}</span>
                <span class="fin-who-tag">${escapeHtml(seat)}</span>
                ${under ? `<span class="fin-who-sub">${escapeHtml(under)}</span>` : ""}
              </span>
            </div>
          </div>`;
}
function maskPayKind(kind) {
  const k = String(kind || "").toLowerCase();
  if (k === "iban") return "IBAN ••••";
  if (k === "card") return "Card ••••";
  if (k === "pin") return "PIN ••••";
  if (k === "tax" || k === "ipn") return "ІПН ••••";
  return "••••";
}
/** Payouts account cell: masked kind + Copy (full value only on copy; Team owns edit). */
function payAccountCellHtml(rowOrBits) {
  const copy =
    rowOrBits && rowOrBits.person
      ? payCopy(rowOrBits)
      : rowOrBits && (rowOrBits.label || rowOrBits.value)
        ? rowOrBits
        : null;
  if (!copy) {
    return `<div class="fin-acct"><span class="fin-acct-mask is-empty">No card or IBAN · add in Team</span></div>`;
  }
  return `<div class="fin-acct">
      <span class="fin-acct-mask">${maskPayKind(copy.kind)}</span>
      <button type="button" class="btn ghost fin-copy">Copy</button>
    </div>`;
}
/** Person card: show masked bank fields until focus; save still reads the real value. */
function bindMaskedSecretInputs(root) {
  (root || document).querySelectorAll("[data-secret-kind]").forEach((el) => {
    if (el.dataset.secretBound === "1") return;
    el.dataset.secretBound = "1";
    const kind = el.dataset.secretKind || "iban";
    const readFull = () => {
      const raw = el.value || "";
      if (kind === "card") return normalizeCard(raw);
      if (kind === "iban") return normalizeIban(raw);
      if (kind === "pin") return String(raw).replace(/\D/g, "").slice(0, 8);
      return String(raw).trim();
    };
    const paintMask = () => {
      const full = String(el.dataset.secretFull || readFull() || "").trim();
      el.dataset.secretFull = full;
      el.value = full ? maskPayKind(kind) : "";
      el.classList.toggle("is-masked", Boolean(full));
    };
    paintMask();
    el.addEventListener("focus", () => {
      const full = el.dataset.secretFull || "";
      if (kind === "pin") {
        // PIN never revealed — clear for re-entry; blur with empty keeps prior secretFull.
        el.value = "";
        el.dataset.secretEditing = "1";
      } else {
        el.value = kind === "card" ? formatCard(full) : full;
      }
      el.classList.remove("is-masked");
      el.select?.();
    });
    el.addEventListener("blur", () => {
      if (kind === "pin" && el.dataset.secretEditing === "1") {
        const typed = readFull();
        if (typed) el.dataset.secretFull = typed;
        delete el.dataset.secretEditing;
        paintMask();
        return;
      }
      const full = readFull();
      el.dataset.secretFull = full;
      paintMask();
    });
  });
}
function secretInputValue(id, kind) {
  const el = $(id);
  if (!el) return "";
  const raw = el.classList.contains("is-masked")
    ? el.dataset.secretFull || ""
    : el.value || el.dataset.secretFull || "";
  if (kind === "card") return normalizeCard(raw);
  if (kind === "iban") return normalizeIban(raw);
  if (kind === "pin") return String(raw).replace(/\D/g, "").slice(0, 8);
  return String(raw).trim();
}

function personPayBits(p) {
  const card = normalizeCard(p?.bankCard);
  const iban = normalizeIban(p?.iban);
  const fop = personIsFop(p);
  const fopPack = p?.fop && typeof p.fop === "object" ? p.fop : {};
  const fopReady = fop && Boolean(String(fopPack.contractNo || "").trim() && String(fopPack.iban || iban || "").trim());
  const payReady = Boolean(card || iban || (fop && String(fopPack.iban || "").trim()));
  return { card, iban, fop, fopReady, payReady, seat: String(fopPack.seat || "").toUpperCase() };
}

function showBoardMoneyCols() {
  // Money columns stay with DL/LP — billing + crew pay, not the floor pipeline.
  return activeClientId() === "slotomania" && (isFinance() || canOps()) && !isClient() && !isHoursPage();
}
function quoteCellHtml(t) {
  if (!showBoardMoneyCols() || !isSlotomania(t)) {
    return showBoardMoneyCols() ? `<span class="empty">—</span>` : "";
  }
  const on = quoteOnDrive(t) || Number(t.quoteHours) > 0;
  const title = on
    ? hrefOf(t.quoteUrl || "")
      ? "Quote PDF on Drive"
      : t.quoteNumber
        ? `Quote ${t.quoteNumber}`
        : "Quote sent"
    : "No quote file in Drive · SLOTOMANIA/quote yet";
  // OFF/ON labels differ — color alone is not enough (To Quote vs Quoted).
  // Pipeline shows quote status only. Client $ stays on the DL card and DL payouts.
  return `<span class="inv-pay-chip ${on ? "quoted" : "unpaid"}" data-tip="${escapeHtml(title)}">${on ? "Quoted" : "To Quote"}</span>`;
}
function invoiceCellHtml(t) {
  if (!showBoardMoneyCols() || !isSlotomania(t)) {
    return showBoardMoneyCols() ? `<span class="empty">—</span>` : "";
  }
  const st = String(t.invoiceStatus || "").toLowerCase();
  const on = st === "invoiced" || st === "paid";
  const title = on
    ? t.invoiceNumber
      ? `Invoice ${t.invoiceNumber}`
      : "Invoice on Drive"
    : "No invoice file on Drive yet";
  return `<span class="inv-pay-chip ${on ? "invoiced" : "unpaid"}" data-tip="${escapeHtml(title)}">${on ? "Invoiced" : "To invoice"}</span>`;
}
function crewPayCellHtml(t) {
  if (!showBoardMoneyCols() || !isSlotomania(t)) {
    return showBoardMoneyCols() ? `<span class="empty">—</span>` : "";
  }
  const st = crewPayStatus(t);
  if (st === "waiting") {
    return `<span class="crew-pay-chip waiting" data-tip="Hours not approved">Waiting</span>`;
  }
  if (st === "paid") {
    return `<span class="crew-pay-chip paid" data-tip="Crew fully paid">Paid</span>`;
  }
  return `<span class="crew-pay-chip unpaid" data-tip="Still to pay">To pay</span>`;
}
function whoGroup(ids) {
  return (ids || []).map((id) => {
    const p = person(id);
    const name = p ? displayName(p) : String(id || "?");
    return { id, name, color: personSwatch(p), person: p };
  });
}
function whoFaceHtml(id, group) {
  const p = person(id);
  const name = p ? displayName(p) : String(id || "?");
  return `<span class="who-face">${avatarHtml(p, name, group)}</span>`;
}
function whoCell(t) {
  const ids = whoIds(t);
  if (!ids.length) return `<span class="empty">unassigned</span>`;
  const names = ids.map((id) => person(id)?.name || id).join(", ");
  const group = whoGroup(ids);
  return `<button type="button" class="who-faces" data-who-pop="${escapeHtml(t.id)}" aria-haspopup="dialog" aria-label="${escapeHtml(names)}">${ids.map((id) => whoFaceHtml(id, group)).join("")}</button>`;
}
function normalizeDriveFolder(url) {
  const raw = String(url || "");
  const open = raw.match(/drive\.google\.com\/open\?id=([a-zA-Z0-9_-]+)/i);
  if (open) return `https://drive.google.com/drive/folders/${open[1]}`;
  const fold = raw.match(/https:\/\/drive\.google\.com\/drive\/(?:u\/\d+\/)?folders\/[a-zA-Z0-9_-]+/i);
  return fold ? fold[0] : "";
}
function driveFolderIn(text) {
  return normalizeDriveFolder(text);
}
function labeledWorkFolder(text) {
  const m = String(text || "").match(
    /(?:working folder|pls work here|please work here|work here|pls work)[:\s]*\n*(https:\/\/drive\.google\.com\/(?:drive\/(?:u\/\d+\/)?folders\/|open\?id=)[a-zA-Z0-9_-]+)/i
  );
  return m ? normalizeDriveFolder(m[1]) : "";
}
function taskFolder(t) {
  return String(t?.folderUrl || "").trim();
}
function workFolder(t) {
  return labeledWorkFolder(t?.brief);
}
function packFolderButtons(t) {
  const task = taskFolder(t);
  const work = workFolder(t);
  const brief = t.docUrl
    ? `<a class="btn pack-brief" href="${escapeHtml(t.docUrl)}" target="_blank" rel="noreferrer">Open brief</a>`
    : "";
  const taskBtn = task
    ? `<a class="btn pack-folder" href="${escapeHtml(task)}" target="_blank" rel="noreferrer">Task folder</a>`
    : "";
  const comments = commentsFolder(t);
  const commentsBtn = comments
    ? `<a class="btn pack-comments" href="${escapeHtml(comments)}" target="_blank" rel="noreferrer">Comments</a>`
    : "";
  const workBtn = work
    ? `<a class="btn pack-work" href="${escapeHtml(work)}" target="_blank" rel="noreferrer">Working folder</a>`
    : `<button type="button" class="btn pack-work" disabled data-tip="No working folder in the brief">Working folder</button>`;
  return { brief, taskBtn, commentsBtn, workBtn, task, work, comments };
}
function parseBrief(t) {
  const raw = String(t?.brief || "").trim();
  const urls = raw.match(/https?:\/\/[^\s)<>"]+/gi) || [];
  const fileUrl =
    urls.find((u) => /\/file\//i.test(u) || /\.(mp4|mov|mkv)(\?|$)/i.test(u)) || "";
  const downloads = [
    ...raw.matchAll(/download\s*[-–—:]?\s*(\S+\.(?:mp4|mov|mkv))/gi),
  ].map((m) => m[1]);
  return { raw, fileUrl, downloads };
}
function linkifyBrief(text) {
  return escapeHtml(text).replace(
    /(https:\/\/[^\s<]+)/g,
    '<a class="pin-link" href="$1" target="_blank" rel="noreferrer">$1</a>'
  );
}
function escapeRegExp(s) {
  return String(s || "").replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}
function noteMentionCandidates(t) {
  if (!isPlayables(t)) return [];
  return playablePingSeats(t).filter((row) => row.id && row.id !== me().id);
}
function parseNoteMentionIds(text, t) {
  const seats = noteMentionCandidates(t)
    .slice()
    .sort((a, b) => String(b.name || "").length - String(a.name || "").length);
  const body = String(text || "");
  const found = [];
  const seen = new Set();
  for (const seat of seats) {
    const name = String(seat.name || "").trim();
    if (!name) continue;
    const re = new RegExp(`(?:^|[^\\w])@${escapeRegExp(name)}(?=$|[^\\w])`, "i");
    if (!re.test(body) || seen.has(seat.id)) continue;
    seen.add(seat.id);
    found.push(seat.id);
  }
  return found;
}
function mentionQueryAtCaret(el) {
  const value = String(el?.value || "");
  const caret = Number(el?.selectionStart ?? value.length);
  const before = value.slice(0, caret);
  const m = before.match(/(^|[\s([{])@([^\s@]*)$/);
  if (!m) return null;
  return { start: caret - m[2].length - 1, end: caret, query: m[2] };
}
/** One @ autocomplete for brief, new notes, and note edit — same seats, same keys. */
function bindAtMentions({ input, menu, task, picked }) {
  const pickedSet = picked instanceof Set ? picked : new Set();
  const noop = { hide() {}, destroy() {}, picked: pickedSet };
  if (!input || !menu || !isPlayables(task)) return noop;
  let active = -1;
  let matches = [];
  let range = null;
  const hide = () => {
    menu.hidden = true;
    menu.innerHTML = "";
    active = -1;
    matches = [];
    range = null;
  };
  const paint = () => {
    if (!matches.length) {
      hide();
      return;
    }
    menu.hidden = false;
    menu.innerHTML = matches
      .map(
        (row, i) =>
          `<button type="button" class="notes-at-option${i === active ? " is-on" : ""}" role="option" data-id="${escapeHtml(row.id)}" data-name="${escapeHtml(row.name)}" aria-selected="${i === active ? "true" : "false"}">${escapeHtml(row.seat)} · ${escapeHtml(row.name)}</button>`
      )
      .join("");
    menu.querySelectorAll(".notes-at-option").forEach((btn) => {
      btn.addEventListener("mousedown", (e) => {
        e.preventDefault();
        insert(btn.dataset.id, btn.dataset.name);
      });
    });
  };
  const refresh = () => {
    const at = mentionQueryAtCaret(input);
    if (!at) {
      hide();
      return;
    }
    range = at;
    const q = String(at.query || "").toLowerCase();
    matches = noteMentionCandidates(task).filter((row) => {
      const name = String(row.name || "").toLowerCase();
      const seat = String(row.seat || "").toLowerCase();
      return !q || name.includes(q) || seat.includes(q);
    });
    active = matches.length ? 0 : -1;
    paint();
  };
  const insert = (id, name) => {
    if (!id || !name) return;
    const at = range || mentionQueryAtCaret(input);
    if (!at) return;
    const value = String(input.value || "");
    input.value = `${value.slice(0, at.start)}@${name} ${value.slice(at.end)}`;
    const caret = at.start + name.length + 2;
    input.focus();
    input.setSelectionRange(caret, caret);
    pickedSet.add(id);
    hide();
    refreshCardActions();
  };
  const onInput = () => refresh();
  const onKey = (e) => {
    if (menu.hidden) return;
    if (e.key === "ArrowDown") {
      e.preventDefault();
      e.stopPropagation();
      active = (active + 1) % matches.length;
      paint();
      return;
    }
    if (e.key === "ArrowUp") {
      e.preventDefault();
      e.stopPropagation();
      active = (active - 1 + matches.length) % matches.length;
      paint();
      return;
    }
    if (e.key === "Enter" || e.key === "Tab") {
      e.preventDefault();
      e.stopPropagation();
      const row = matches[active];
      if (row) insert(row.id, row.name);
      return;
    }
    if (e.key === "Escape") {
      e.preventDefault();
      e.stopPropagation();
      hide();
    }
  };
  const onBlur = () => setTimeout(hide, 120);
  input.addEventListener("input", onInput);
  input.addEventListener("keydown", onKey);
  input.addEventListener("blur", onBlur);
  return {
    hide,
    picked: pickedSet,
    destroy() {
      input.removeEventListener("input", onInput);
      input.removeEventListener("keydown", onKey);
      input.removeEventListener("blur", onBlur);
      hide();
    },
  };
}
function linkifyNoteBody(text, t) {
  let html = linkifyBrief(text);
  const seats = playablePingSeats(t)
    .slice()
    .sort((a, b) => String(b.name || "").length - String(a.name || "").length);
  const seen = new Set();
  for (const seat of seats) {
    const name = String(seat.name || "").trim();
    if (!name || seen.has(name.toLowerCase())) continue;
    seen.add(name.toLowerCase());
    const re = new RegExp(`@(${escapeRegExp(name)})(?=$|[^\\w])`, "gi");
    html = html.replace(re, '<span class="notes-at">@$1</span>');
  }
  return html;
}
function attachChipHtml(inputId) {
  return `<label class="btn ghost notes-attach" for="${escapeHtml(inputId)}" data-tip="Attach a screenshot, video, or file">
            <svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true"><path fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" d="M21.4 11.6 12 21a6 6 0 1 1-8.5-8.5l9.9-9.9a4 4 0 0 1 5.7 5.7l-9.9 9.9a2 2 0 1 1-2.8-2.8l8.5-8.5"/></svg>
            Attach
          </label>
          <input id="${escapeHtml(inputId)}" type="file" accept="image/*,video/mp4,video/quicktime,video/webm,.mp4,.mov,.webm,.pdf,.doc,.docx,.xls,.xlsx,.ppt,.pptx,.zip,.txt,.csv,.rtf" multiple hidden />`;
}
function pinHtml(t) {
  const phone = isPhone();
  const raw = String(t?.brief || "").trim();
  const briefReadOnly = phone && !canOps();
  const body = canOps()
    ? `<div class="pin-body"><div class="notes-compose-editor">
        <textarea id="stBrief" class="pin-edit" rows="${phone ? 3 : 3}" placeholder="Brief · @name to ping a seat">${escapeHtml(raw)}</textarea>
        <div class="notes-at-menu" id="stBriefMentionMenu" hidden role="listbox" aria-label="Mention"></div>
      </div></div>`
    : briefReadOnly
    ? `<div class="pin-body"><div class="notes-compose-editor">
        <textarea id="stBrief" class="pin-edit" rows="3" readonly>${escapeHtml(raw)}</textarea>
      </div></div>`
    : raw
    ? `<div class="pin-body">${linkifyNoteBody(raw, t)}</div>`
    : "";
  const pack = packFolderButtons(t);
  const retry = canOps() && t.source === "portal" && !pack.task
    ? `<button type="button" class="btn" id="ensureDrive">Create Drive folder</button>`
    : "";
  const actions = `<footer class="pin-actions">${pack.brief}${pack.taskBtn}${pack.commentsBtn}${pack.workBtn}${retry}</footer>`;
  const files = notesFilesHtml(t);
  const composer = canWriteNotes()
    ? `<div class="notes-compose pin-compose" id="stBriefBox">
        <div class="notes-compose-actions">
          ${attachChipHtml("stBriefFiles")}
          ${canOps() ? `<button class="btn primary" type="button" id="sendBrief" disabled>OK</button>` : ""}
        </div>
      </div>`
    : "";
  const briefFlat = raw.replace(/\s+/g, " ");
  const preview = briefFlat
    ? escapeHtml(briefFlat.slice(0, phone ? 110 : 160)) + (briefFlat.length > (phone ? 110 : 160) ? "…" : "")
    : canOps() && phone
      ? "Tap to write brief"
      : "No brief yet";
  if (!phone) {
    return `<article class="pin phone-fold is-folded" id="pinFold">
      <button type="button" class="pin-head pin-fold-btn" id="pinFoldBtn" aria-expanded="false">
        <span>Brief</span><span class="pin-fold-cue">Show</span>
      </button>
      <p class="pin-preview">${preview}</p>
      <div class="pin-fold-body">
        ${body}
        ${actions}
        ${files}
        ${composer}
      </div>
    </article>`;
  }
  return `<article class="pin phone-fold is-folded" id="pinFold">
      <button type="button" class="pin-head pin-fold-btn" id="pinFoldBtn" aria-expanded="false">
        Brief<span class="pin-fold-cue">Show</span>
      </button>
      <p class="pin-preview">${preview}</p>
      <div class="pin-fold-body">
        ${body}
        ${actions}
        ${files}
        ${composer}
      </div>
    </article>`;
}
function isDriveVideo(v) {
  if (!v || v.kind === "file" || v.kind === "image") return false;
  return String(v.mime || "").startsWith("video") || /\.(mp4|mov|webm|m4v)$/i.test(v.name || "");
}
function isDriveImage(v) {
  if (!v || v.kind === "file" || v.kind === "video") return false;
  if (v.kind === "image") return true;
  return String(v.mime || "").startsWith("image/") || /\.(png|jpe?g|gif|webp|bmp)$/i.test(v.name || "");
}
function drivePoster(v) {
  const local = String(v?.posterUrl || "").trim();
  if (local) return local;
  const id = String(v?.driveId || "").trim() || driveFileId(v?.driveUrl);
  if (id) return `https://drive.google.com/thumbnail?id=${encodeURIComponent(id)}&sz=w640`;
  return "";
}
function fileExtOf(name) {
  return (String(name || "").split(".").pop() || "FILE").toUpperCase();
}
function fileKindClass(name) {
  const ext = fileExtOf(name).toLowerCase();
  if (ext === "pdf") return "kind-pdf";
  if (/^xlsx?$/.test(ext) || ext === "csv") return "kind-xls";
  if (/^docx?$/.test(ext) || ext === "odt" || ext === "rtf") return "kind-doc";
  if (/^pptx?$/.test(ext)) return "kind-ppt";
  if (ext === "zip") return "kind-zip";
  if (/^(txt|md)$/.test(ext)) return "kind-txt";
  return "kind-file";
}
function driveFileTileHtml(v) {
  const href = String(v?.driveUrl || "").trim();
  const name = String(v?.name || "file");
  const del = canWriteNotes()
    ? `<button type="button" class="card-video-del" data-del-video="${escapeHtml(v.id || "")}" aria-label="Remove file">×</button>`
    : "";
  if (isDriveVideo(v) || isDriveImage(v)) {
    const poster = drivePoster(v);
    const face = poster
      ? `<img src="${escapeHtml(poster)}" alt="">`
      : `<span class="card-video-fallback">${escapeHtml(name)}</span>`;
    const play = isDriveVideo(v) ? `<span class="card-video-icon" aria-hidden="true">▶</span>` : "";
    return `<div class="card-video${isDriveImage(v) ? " is-image" : ""}" data-video-id="${escapeHtml(v.id || "")}">
      <a class="card-video-play" href="${escapeHtml(href)}" target="_blank" rel="noopener noreferrer">
        ${face}
        ${play}
      </a>
      ${del}
      <p class="card-video-name">${escapeHtml(name)}</p>
    </div>`;
  }
  const ext = escapeHtml(fileExtOf(name).slice(0, 4));
  return `<div class="notes-file ${fileKindClass(name)}" data-video-id="${escapeHtml(v.id || "")}">
    <a class="notes-file-link" href="${escapeHtml(href)}" target="_blank" rel="noopener noreferrer">
      <span class="notes-file-face"><span class="notes-file-ext">${ext}</span></span>
      <span class="notes-file-name">${escapeHtml(name)}</span>
    </a>
    ${del}
  </div>`;
}
function notesFilesHtml(t) {
  const rows = Array.isArray(t?.videos) ? t.videos : [];
  if (!rows.length) return "";
  return `<div class="notes-files">${rows.map(driveFileTileHtml).join("")}</div>`;
}
function uploadsBusy() {
  return Boolean($("drawer")?.querySelector(".is-uploading"));
}
function commentStamp(t) {
  return JSON.stringify(
    (t?.comments || []).map((row) => [row.id, row.body || "", row.editedAt || row.at || ""]),
  );
}
function ensureNotesFilesGrid() {
  let grid = $("drawer")?.querySelector(".notes-files");
  if (grid) return grid;
  grid = document.createElement("div");
  grid.className = "notes-files";
  const briefBox = $("stBriefBox");
  if (briefBox) {
    briefBox.parentElement?.insertBefore(grid, briefBox);
    return grid;
  }
  const notes = $("drawer")?.querySelector(".notes");
  const box = $("stCommentBox");
  if (box) notes?.insertBefore(grid, box);
  else notes?.appendChild(grid);
  return grid;
}
async function deleteCardVideo(videoId) {
  if (!canWriteNotes() || !videoId) return;
  const t = state.db?.tasks?.find((row) => row.id === state.openId);
  if (!t) return;
  if (!(await LG.confirm({ title: "Remove this file?", text: "Remove this file from the card? It goes to Drive trash.", ok: "Remove", danger: true }))) return;
  const out = await api("/api/tasks/video/delete", {
    id: t.id,
    videoId,
    actorId: me().id,
    role: me().role,
  });
  if (out.error || !out.state) {
    toast(out.error || "Could not remove file", 5000);
    return;
  }
  applyState(out.state, { render: false });
  const fresh = state.db?.tasks?.find((row) => row.id === t.id);
  if (fresh && state.openCard && state.openCard.id === t.id) Object.assign(state.openCard, fresh);
  $("drawer")?.querySelector(`[data-video-id="${CSS.escape(videoId)}"]`)?.remove();
  const grid = $("drawer")?.querySelector(".notes-files");
  if (grid && !grid.childElementCount) grid.remove();
  toastSaved();
}
function bindCardVideoButtons(root = $("drawer")) {
  root?.querySelectorAll("[data-del-video]").forEach((btn) => {
    if (btn.dataset.boundDel) return;
    btn.dataset.boundDel = "1";
    btn.addEventListener("click", (e) => {
      e.preventDefault();
      e.stopPropagation();
      deleteCardVideo(btn.getAttribute("data-del-video") || "");
    });
  });
}
function syncOpenCardFiles(t) {
  if (!t || state.openId !== t.id) return;
  const rows = Array.isArray(t.videos) ? t.videos : [];
  let grid = $("drawer")?.querySelector(".notes-files");
  if (!rows.length && !grid) return;
  if (!grid) grid = ensureNotesFilesGrid();
  const pending = [...grid.querySelectorAll(".is-uploading, .is-error")];
  const have = new Set(
    [...grid.children].map((el) => el.getAttribute("data-video-id") || "").filter(Boolean),
  );
  const liveIds = new Set(rows.map((row) => row.id).filter(Boolean));
  for (const el of [...grid.children]) {
    if (el.classList.contains("is-uploading") || el.classList.contains("is-error")) continue;
    const id = el.getAttribute("data-video-id") || "";
    if (id && !liveIds.has(id)) el.remove();
  }
  for (const row of rows) {
    if (!row?.id || have.has(row.id)) continue;
    const name = String(row.name || "");
    const inflight = pending.find(
      (el) => !el.getAttribute("data-video-id") && (el.getAttribute("data-file-name") || "") === name,
    );
    if (inflight) continue;
    grid.insertAdjacentHTML("beforeend", driveFileTileHtml(row));
    have.add(row.id);
  }
  bindCardVideoButtons(grid);
  if (!grid.childElementCount) grid.remove();
}
function driveFileId(url) {
  const text = String(url || "");
  const file = text.match(/\/file\/d\/([a-zA-Z0-9_-]+)/i);
  if (file) return file[1];
  const id = text.match(/[?&]id=([a-zA-Z0-9_-]+)/i);
  return id ? id[1] : "";
}
function shotThumb(url) {
  const id = driveFileId(url);
  if (id) return `https://drive.google.com/thumbnail?id=${encodeURIComponent(id)}&sz=w480`;
  if (/\.(?:png|jpe?g|gif|webp|bmp)(?:\?|$)/i.test(url)) return url;
  return "";
}
function commentWhen(at) {
  const d = new Date(at);
  if (Number.isNaN(d.getTime())) return "";
  return d.toLocaleString("en-GB", { day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit" });
}
function boardWhen(at) {
  const N = window.LGNotices;
  if (N && typeof N.whenOf === "function") return N.whenOf(at);
  const d = new Date(at);
  if (!at || Number.isNaN(d.getTime())) return "";
  return (
    d.toLocaleString("en-GB", {
      timeZone: "Europe/Kyiv",
      day: "2-digit",
      month: "short",
      hour: "2-digit",
      minute: "2-digit",
      hour12: false,
    }) + " Kyiv"
  );
}
function statusLogLabel(row, t) {
  const raw = String(row?.label || "").trim();
  // Map old receipts onto the current WHAT · WHO chip language.
  if (raw === "Client art" || raw === "Sent" || raw === "Sent · Art") return "Art · Client";
  if (raw === "Sent · HTML" || raw === "Send") return isPlayables(t) ? "HTML · Client" : "Client";
  if (raw === "Senior Approval" || raw === "Appr.") return isPlayables(t) ? "HTML · Client" : "Client";
  if (raw === "Check · Art") return "Art · LP";
  if (raw === "Check · HTML") return "HTML · LP";
  if (raw === "WIP · HTML") return "WIP · DEV";
  if (raw === "WIP" && !isPlayables(t)) return "WIP · MD";
  if (raw === "Done" && isPlayables(t)) return "Send · HTML";
  if (raw === "Done" && isPlaytika(t) && !isPlayables(t)) return "Sent to LP";
  if (raw === "Done") return "Ready to send";
  if (raw === "Check" || raw === "WIP" || raw === "Need Fixing") {
    return statusText(row.to, t);
  }
  if (raw === "Final art" || raw === "Art ready" || raw === "Art OK" || raw === "Build") return "to DEV";
  return raw || statusText(row.to, t);
}
function statusLogFromWasHtml(row, t) {
  const from = String(row?.from || "");
  const to = String(row?.to || "");
  const toLabel = String(row?.label || "");
  if (["approve", "done", "artready"].includes(from)) return true;
  if (from === "clientart" || to === "clientart") return false;
  if (to === "approve" || to === "done" || to === "artready") return true;
  if (to === "revision" || to === "check" || to === "wip") {
    if (/HTML|DEV|MD/i.test(toLabel)) return true;
    if (/Art/i.test(toLabel)) return false;
  }
  return isPlayables(t) ? playableInHtml(t) : false;
}
function statusLogFromLabel(row, t) {
  const key = String(row?.from || "").trim();
  if (!key) return "";
  if (!isPlayables(t)) {
    if (key === "approve") return "Client";
    return statusText(key, t);
  }
  const probe = {
    ...t,
    studioStatus: key,
    playableHtml: statusLogFromWasHtml(row, t),
  };
  if (key === "wip" && /MD/i.test(String(row?.label || "")) && String(row?.to || "") === "check") {
    probe.motionId = probe.motionId || "__md__";
    probe.sequenceReady = false;
  }
  return statusText(key, probe);
}
function statusLogHtml(t) {
  const rows = [...(t?.statusLog || [])].filter((row) => row && row.to).slice(-6).reverse();
  if (!rows.length) return "";
  return `<ol class="status-log" aria-label="Status history">${rows
    .map((row) => {
      const who = String(row.actorName || "").trim() || "Board";
      const toLabel = statusLogLabel(row, t);
      const fromLabel = statusLogFromLabel(row, t);
      const when = boardWhen(row.at);
      const move = fromLabel && fromLabel !== toLabel ? `${fromLabel} → ${toLabel}` : toLabel;
      return `<li><span class="status-log-move">${escapeHtml(move)}</span> · ${escapeHtml(who)}${when ? ` · ${escapeHtml(when)}` : ""}</li>`;
    })
    .join("")}</ol>`;
}
function isLocalShotUrl(url) {
  const u = String(url || "");
  return u.includes("/api/comment-file") || u.startsWith("/comments/");
}
function shotSrc(a) {
  const url = String(a?.url || "");
  if (url.startsWith("data:image") || isLocalShotUrl(url)) return url;
  if (a?.kind === "image") return shotThumb(url) || url;
  return shotThumb(url);
}
function isShot(a) {
  const url = String(a?.url || "");
  return a?.kind === "image" || url.startsWith("data:image") || isLocalShotUrl(url) || Boolean(shotThumb(url));
}
function closeShot() {
  const box = $("shotBox");
  if (!box) return;
  box.hidden = true;
  const img = box.querySelector("img");
  if (img) img.removeAttribute("src");
}
function projectRoot(t) {
  const m = String(t?.name || "").trim().match(/^([A-Z]{2}-[A-Z0-9]+-\d+(?:-\d+)?)/i);
  const raw = (m ? m[1].toUpperCase() : String(t?.id || "SHOT")).replace(/[^A-Z0-9-]/g, "");
  return raw || "SHOT";
}
function allShotAtts(t) {
  const out = [];
  for (const row of clientComments(t)) {
    for (const att of row.attachments || []) {
      if (isShot(att)) out.push(att);
    }
  }
  return out;
}
function shotFileName(t, att) {
  if (att?.name) return att.name;
  const shots = allShotAtts(t);
  const total = shots.length;
  const index = Math.max(1, shots.indexOf(att) + 1);
  const extMatch = String(att?.url || "").match(/\.(png|jpe?g|gif|webp)(?:\?|$)/i);
  const ext = (extMatch ? extMatch[1] : "png").toLowerCase().replace("jpeg", "jpg");
  const root = projectRoot(t);
  if (total <= 1) return `${root}.${ext}`;
  return `${root}_${String(index).padStart(2, "0")}.${ext}`;
}
function mimeFromName(name) {
  const ext = String(name || "").split(".").pop().toLowerCase();
  return { png: "image/png", jpg: "image/jpeg", jpeg: "image/jpeg", gif: "image/gif", webp: "image/webp" }[ext] || "image/png";
}
function safeShotName(name) {
  return String(name || "screenshot.png").replace(/[/\\?%*:|"<>]/g, "-") || "screenshot.png";
}
const MAX_SHOT_EDGE = 1920;
const MAX_SHOT_FILE = 6 * 1024 * 1024;
const MAX_NOTE_BYTES = 18_000_000;
function loadShotImage(src) {
  return new Promise((resolve, reject) => {
    const img = new Image();
    img.onload = () => resolve(img);
    img.onerror = () => reject(new Error("bad image"));
    img.src = src;
  });
}
function canvasShot(img) {
  let w = img.naturalWidth || img.width;
  let h = img.naturalHeight || img.height;
  if (!w || !h) return null;
  if (w > MAX_SHOT_EDGE || h > MAX_SHOT_EDGE) {
    const scale = MAX_SHOT_EDGE / Math.max(w, h);
    w = Math.max(1, Math.round(w * scale));
    h = Math.max(1, Math.round(h * scale));
  }
  const canvas = document.createElement("canvas");
  canvas.width = w;
  canvas.height = h;
  const ctx = canvas.getContext("2d");
  ctx.fillStyle = "#fff";
  ctx.fillRect(0, 0, w, h);
  ctx.drawImage(img, 0, 0, w, h);
  let data = canvas.toDataURL("image/jpeg", 0.82);
  if (data.length > 1_400_000) data = canvas.toDataURL("image/jpeg", 0.7);
  return { mime: "image/jpeg", data };
}
function readShotFile(file) {
  return new Promise((resolve) => {
    const reader = new FileReader();
    reader.onload = () => resolve({ mime: file.type || "image/png", data: String(reader.result || "") });
    reader.onerror = () => resolve(null);
    reader.readAsDataURL(file);
  });
}
async function fileToShot(file) {
  if (!file || !String(file.type || "").startsWith("image/")) return null;
  if (file.size > MAX_SHOT_FILE) {
    toast("Screenshot is over 6 MB");
    return null;
  }
  const url = URL.createObjectURL(file);
  try {
    const img = await loadShotImage(url);
    const small =
      file.size <= 350000 &&
      (img.naturalWidth || 0) <= MAX_SHOT_EDGE &&
      (img.naturalHeight || 0) <= MAX_SHOT_EDGE;
    if (small) return await readShotFile(file);
    return canvasShot(img) || (await readShotFile(file));
  } catch {
    return readShotFile(file);
  } finally {
    URL.revokeObjectURL(url);
  }
}
function videoPoster(file) {
  return new Promise((resolve) => {
    if (!file) {
      resolve(null);
      return;
    }
    const url = URL.createObjectURL(file);
    const video = document.createElement("video");
    let settled = false;
    const done = (shot) => {
      if (settled) return;
      settled = true;
      URL.revokeObjectURL(url);
      resolve(shot);
    };
    const grab = () => {
      try {
        const w = video.videoWidth || 0;
        const h = video.videoHeight || 0;
        if (!w || !h) {
          done(null);
          return;
        }
        const scale = Math.min(1, 640 / Math.max(w, h));
        const canvas = document.createElement("canvas");
        canvas.width = Math.max(1, Math.round(w * scale));
        canvas.height = Math.max(1, Math.round(h * scale));
        canvas.getContext("2d").drawImage(video, 0, 0, canvas.width, canvas.height);
        done({ mime: "image/jpeg", data: canvas.toDataURL("image/jpeg", 0.72) });
      } catch {
        done(null);
      }
    };
    video.muted = true;
    video.playsInline = true;
    video.preload = "auto";
    video.onloadeddata = () => {
      try {
        const t = Math.min(0.2, (video.duration || 1) * 0.04);
        if (Number.isFinite(t) && t > 0) video.currentTime = t;
        else grab();
      } catch {
        grab();
      }
    };
    video.onseeked = grab;
    video.onerror = () => done(null);
    setTimeout(() => done(null), 4000);
    video.src = url;
  });
}
function videoError(err) {
  const text = String(err || "");
  if (/over 500/i.test(text)) return "File is over 500 MB.";
  if (/image, video, or a document|use mp4/i.test(text)) return "Use an image, video, or a document.";
  if (/expired/i.test(text)) return "Upload expired. Attach the file again.";
  if (/Drive is not connected|no Drive folder/i.test(text)) return "Drive folder is missing. Create it, then attach the file.";
  if (/timed out/i.test(text)) return "File took too long to send. Try again.";
  return text || "Could not add file";
}
function noteError(err) {
  const text = String(err || "");
  if (/payload too large|too large together/i.test(text)) {
    return "Screenshots are too large together. Remove a few and Save again.";
  }
  if (/timed out/i.test(text)) {
    return "Screenshots took too long to send. Try fewer, then Save again.";
  }
  if (/could not read those screenshots/i.test(text)) {
    return "Could not read those screenshots. Try PNG/JPG under 6 MB each.";
  }
  return text || "Could not add note";
}
function dataToBlob(src) {
  const comma = src.indexOf(",");
  if (comma < 0) throw new Error("bad image");
  const header = src.slice(0, comma);
  const body = src.slice(comma + 1);
  const mime = (header.match(/data:([^;]+)/i) || [, "image/png"])[1];
  if (/;base64/i.test(header)) {
    const bin = atob(body);
    const arr = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) arr[i] = bin.charCodeAt(i);
    return new Blob([arr], { type: mime });
  }
  return new Blob([decodeURIComponent(body)], { type: mime });
}
function triggerNamedDownload(blob, file) {
  const objectUrl = URL.createObjectURL(new File([blob], file, { type: blob.type || mimeFromName(file) }));
  const a = document.createElement("a");
  a.href = objectUrl;
  a.download = file;
  a.rel = "noopener";
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(objectUrl), 4000);
}
function saveShot(src, name) {
  const file = safeShotName(name);
  const startPicker = (blob) => {
    const picker = window.showSaveFilePicker;
    if (typeof picker !== "function") {
      triggerNamedDownload(blob, file);
      return;
    }
    const ext = "." + (file.split(".").pop() || "png").toLowerCase();
    picker({
      suggestedName: file,
      types: [{ description: "Screenshot", accept: { [blob.type || mimeFromName(file)]: [ext] } }],
    })
      .then(async (handle) => {
        const writable = await handle.createWritable();
        await writable.write(blob);
        await writable.close();
      })
      .catch((err) => {
        if (err && err.name === "AbortError") return;
        triggerNamedDownload(blob, file);
      });
  };
  if (String(src).startsWith("data:")) {
    try {
      startPicker(dataToBlob(src));
      return;
    } catch {
      /* fall through */
    }
  }
  const a = document.createElement("a");
  a.href = src;
  a.download = file;
  a.rel = "noopener";
  document.body.appendChild(a);
  a.click();
  a.remove();
}
function bindShotSave(el, src, name) {
  if (!el) return;
  el.addEventListener("contextmenu", (e) => {
    e.preventDefault();
    e.stopPropagation();
    saveShot(src, name);
  });
}
function openShot(src, name) {
  if (!src) return;
  let box = $("shotBox");
  if (!box) {
    box = document.createElement("div");
    box.id = "shotBox";
    box.className = "shot-box";
    box.hidden = true;
    box.innerHTML = `<button type="button" class="shot-box-x" aria-label="Close">×</button><a class="shot-box-dl" href="#" download>Download</a><img alt="Screenshot">`;
    document.body.appendChild(box);
    box.querySelector(".shot-box-x").addEventListener("click", (e) => {
      e.stopPropagation();
      closeShot();
    });
    box.addEventListener("click", (e) => {
      if (e.target === box) closeShot();
    });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && !box.hidden) closeShot();
    });
    const img = box.querySelector("img");
    const dl = box.querySelector(".shot-box-dl");
    img.addEventListener("contextmenu", (e) => {
      e.preventDefault();
      e.stopPropagation();
      saveShot(box.dataset.src, box.dataset.file);
    });
    dl.addEventListener("click", (e) => {
      e.preventDefault();
      e.stopPropagation();
      saveShot(box.dataset.src, box.dataset.file);
    });
  }
  const file = safeShotName(name);
  const img = box.querySelector("img");
  const dl = box.querySelector(".shot-box-dl");
  box.dataset.src = src;
  box.dataset.file = file;
  img.alt = file;
  img.setAttribute("data-tip", `Save as ${file}`);
  img.src = src;
  if (dl) {
    dl.href = src;
    dl.download = file;
    dl.textContent = file;
  }
  box.hidden = false;
}
function notesShotsHtml(row) {
  const files = (row.attachments || []).filter((a) => a?.url || a?.driveUrl);
  if (!files.length) return "";
  return `<div class="notes-shots">${files
    .map((a, i) => {
      const href = a.driveUrl || a.url || "";
      if (isShot(a)) {
        return `<button type="button" class="notes-shot" data-comment="${escapeHtml(row.id || "")}" data-i="${i}">
          <img alt="Screenshot" />
        </button>`;
      }
      const label = escapeHtml(a.name || "Open file");
      return `<a class="pin-link" href="${escapeHtml(href)}" target="_blank" rel="noreferrer">${label}</a>`;
    })
    .join("")}</div>`;
}
function bindNoteShots(t) {
  $("drawer")?.querySelectorAll(".notes-shot").forEach((btn) => {
    if (btn.dataset.bound === "1") return;
    btn.dataset.bound = "1";
    const comment = clientComments(t).find((row) => row.id === btn.dataset.comment);
    const att = (comment?.attachments || [])[Number(btn.dataset.i)];
    const src = shotSrc(att) || att?.url || "";
    const img = btn.querySelector("img");
    const file = shotFileName(t, att);
    if (img && src) {
      img.src = src;
      img.alt = file;
      img.setAttribute("data-tip", `Save as ${file}`);
      img.addEventListener("error", () => btn.remove());
      bindShotSave(img, src, file);
    }
    bindShotSave(btn, src, file);
    btn.addEventListener("click", (e) => {
      e.preventDefault();
      e.stopPropagation();
      openShot(img?.currentSrc || img?.src || src, file);
    });
  });
}
function notesHtml(t) {
  const rows = clientComments(t);
  const canWrite = canWriteNotes();
  const canSee = canSeeNotes(t);
  if (!canSee) return "";
  const folder = commentsFolder(t);
  const items = rows
    .map((row) => {
      const num = commentIndexLabel(row);
      const open = row.folderUrl
        ? `<a class="notes-open" href="${escapeHtml(row.folderUrl)}" target="_blank" rel="noreferrer">Open</a>`
        : "";
      const loop = commentLoopKey(row, t);
      const isPing = row.source === "ping";
      const loopChip = isPing
        ? `<span class="notes-loop notes-loop-ping">@</span>`
        : loop
          ? `<span class="notes-loop notes-loop-${loop}">${escapeHtml(commentLoopLabel(loop))}</span>`
          : "";
      const mentionTo =
        Array.isArray(row.notifyIds) && row.notifyIds.length
          ? `<span class="notes-ping-to">${escapeHtml(row.notifyIds.map((id) => `@${person(id)?.name || id}`).join(" "))}</span>`
          : "";
      return `<article class="notes-item${isPing ? " is-ping" : ""}" data-id="${escapeHtml(row.id || "")}">
        <header class="notes-meta">
          ${num ? `<span class="notes-num">${escapeHtml(num)}</span>` : ""}
          ${loopChip}
          <strong>${escapeHtml(row.authorName || person(row.authorId)?.name || "Client")}</strong>
          ${mentionTo}
          <span>${escapeHtml(commentWhen(row.editedAt || row.at))}${row.editedAt ? " · edited" : ""}${row.source === "monday" ? " · Monday" : ""}${isPing ? " · ping" : ""}</span>
          ${open}
          ${
            canWrite && row.source !== "monday" && row.source !== "ping" && row.id
              ? `<button type="button" class="notes-edit" data-id="${escapeHtml(row.id)}">Edit</button>
                 <button type="button" class="notes-del" data-id="${escapeHtml(row.id)}" aria-label="Remove note">×</button>`
              : ""
          }
        </header>
        <div class="notes-body">${linkifyNoteBody(row.body || "", t)}</div>
        ${notesShotsHtml(row)}
      </article>`;
    })
    .join("");
  const canCompose = canWrite || canPingSeats(t);
  const loopPick = isPlayables(t) && canWrite
    ? `<div class="notes-loop-pick" role="group" aria-label="Note for">
        <button type="button" class="notes-loop-btn" data-loop="art">Art</button>
        <button type="button" class="notes-loop-btn" data-loop="html">HTML</button>
        <button type="button" class="notes-loop-btn" data-loop="both">Both</button>
      </div>`
    : "";
  const notePlaceholder = canWrite
    ? "Write a client note · @name to ping · Enter for a new line · ⌘↵ / Ctrl+Enter or OK to send"
    : "Write a note · @name to ping a seat · ⌘↵ / Ctrl+Enter or OK to send";
  const composer = canCompose
    ? `<div class="notes-compose" id="stCommentBox">
        ${loopPick}
        <div class="notes-draft" id="stCommentShots"></div>
        <div class="notes-compose-editor">
          <textarea id="stComment" rows="3" placeholder="${escapeHtml(notePlaceholder)}"></textarea>
          <div class="notes-at-menu" id="stMentionMenu" hidden role="listbox" aria-label="Mention"></div>
        </div>
        <div class="notes-compose-actions">
          ${canWrite ? attachChipHtml("stCommentFiles") : ""}
          <button class="btn primary" type="button" id="sendNote" disabled>OK</button>
        </div>
      </div>`
    : "";
  const driveLink = folder
    ? `<a class="notes-drive btn" href="${escapeHtml(folder)}" target="_blank" rel="noreferrer">Open Comments</a>`
    : "";
  const phone = isPhone();
  const foldEmpty = phone && !rows.length;
  if (!phone) {
    const last = rows.length ? String(rows[rows.length - 1].body || "").replace(/\s+/g, " ") : "";
    const preview = last
      ? escapeHtml(last.slice(0, 140)) + (last.length > 140 ? "…" : "")
      : "No client notes yet";
    return `<div class="notes phone-fold is-folded${rows.length ? "" : " is-empty"}" id="notesFold">
      <div class="notes-head notes-fold-bar">
        <button type="button" class="notes-fold-btn" id="notesFoldBtn" aria-expanded="false">
          <span>Client notes</span><span class="pin-fold-cue">Show</span>
        </button>
        ${driveLink}
      </div>
      <p class="pin-preview">${preview}</p>
      <div class="notes-fold-body">
        ${items}
        ${composer}
      </div>
    </div>`;
  }
  if (!foldEmpty) {
    return `<div class="notes${rows.length ? "" : " is-empty"}">
      <header class="notes-head"><span>Client notes</span>${driveLink}</header>
      ${items}
      ${composer}
    </div>`;
  }
  return `<div class="notes is-empty phone-fold is-folded" id="notesFold">
      <div class="notes-head notes-fold-bar">
        <button type="button" class="notes-fold-btn" id="notesFoldBtn" aria-expanded="false">
          <span>Client notes</span><span class="pin-fold-cue">Show</span>
        </button>
        ${driveLink}
      </div>
      <div class="notes-fold-body">
        ${items}
        ${composer}
      </div>
    </div>`;
}
function sourceHtml(t) {
  const parts = parseBrief(t);
  const videoBtn = parts.fileUrl
    ? `<a class="btn pack-brief" href="${escapeHtml(parts.fileUrl)}" target="_blank" rel="noreferrer">Open video</a>`
    : "";
  const files = parts.downloads
    .map((f) => `<span class="file-chip">${escapeHtml(f)}</span>`)
    .join("");
  if (!videoBtn && !files) return "";
  return `<section class="io io-source">
      <h3>Source</h3>
      ${videoBtn}${files ? `<div class="file-row">${files}</div>` : ""}
    </section>`;
}
function resultHtml(t, performer, canPaste) {
  if (!showResultField(t)) return "";
  const play = isPlayables(t);
  const html = play && playableInHtml(t);
  const seatedDevWaiting = canPasteHtmlDraft(t);
  if (seatedDevWaiting) {
    const board = String(t.storyboardUrl || t.resultUrl || "").trim();
    // Shared Drive pack often equals the storyboard URL — still show the HTML draft.
    const htmlVal = String(t.htmlUrl || "").trim();
    return `<section class="io io-result is-focus">
      <h3>Storyboard</h3>
      ${linkRowHtml({
        id: "stStoryboard",
        value: board,
        placeholder: "",
        canPaste: false,
        emptyText: "Waiting for the storyboard",
        updatedAt: t.storyboardUpdatedAt,
      })}
      ${sequenceRowHtml(t)}
      <div class="link-sub">
        <h4>HTML · DEV</h4>
        ${linkRowHtml({
          id: "stHtml",
          value: htmlVal,
          placeholder: "Paste link",
          canPaste: true,
          emptyText: "",
          updatedAt: t.htmlUpdatedAt,
        })}
      </div>
    </section>`;
  }
  const title = !play ? "Result" : html ? "HTML" : "Storyboard";
  const placeholder = "Paste link";
  const waitingDev = `Waiting for ${escapeHtml(person(t.programmerId)?.name || "designer")}`;
  const waitingAd = `Waiting for ${escapeHtml(person(playableAdId(t) || t.assigneeId)?.name || "designer")}`;
  const waiting = html ? waitingDev : waitingAd;
  const body = linkRowHtml({
    id: "stResult",
    value: html ? playableHtmlUrl(t) : t.resultUrl || "",
    placeholder,
    canPaste,
    emptyText: waiting,
    updatedAt: play ? (html ? t.htmlUpdatedAt : t.storyboardUpdatedAt) : t.resultUpdatedAt,
  });
  const board = play ? playableArtUrl(t) : "";
  const htmlDraft = play && !html ? String(t.htmlUrl || "").trim() : "";
  if (html) {
    const seqPaste = canPasteSequence(t);
    return `<section class="io io-result${performer || seqPaste ? " is-focus" : ""}">
      <h3>Storyboard</h3>
      ${linkRowHtml({
        id: "stStoryboard",
        value: board,
        placeholder: "",
        canPaste: false,
        emptyText: waitingAd,
        updatedAt: t.storyboardUpdatedAt,
      })}
      ${sequenceRowHtml(t, { canPaste: true })}
      <div class="link-sub">
        <h4>HTML · DEV</h4>
        ${body}
      </div>
    </section>`;
  }
  const htmlDraftRow = htmlDraft
    ? `<div class="link-sub">
        <h4>HTML · DEV</h4>
        ${linkRowHtml({ id: "stHtmlView", value: htmlDraft, placeholder: "", canPaste: false, emptyText: "", updatedAt: t.htmlUpdatedAt })}
      </div>`
    : "";
  const seqOnArt = sequenceRowHtml(t, { canPaste: true });
  return `<section class="io io-result${performer || canPasteSequence(t) ? " is-focus" : ""}">
      <h3>${title}</h3>
      ${body}
      ${seqOnArt}
      ${htmlDraftRow}
    </section>`;
}
function hasDriveDoc(t) {
  return Boolean(String(t?.docUrl || "").trim());
}
function hasDriveFolder(t) {
  return Boolean(taskFolder(t));
}
function cardJob(t) {
  const play = isPlayables(t);
  const adId = play ? playableAdId(t) : t.assigneeId;
  const role = me().role;
  const mine = adId === me().id;
  const hasResult = Boolean(String(t.resultUrl || "").trim());
  const who = person(adId);
  const name = who ? displayName(who) : "";
  if (play) return playableCardJob(t, { role, mine, hasResult, name });
  const pt = isPlaytika(t);
  if (role === "designer") {
    if (!mine && helpedOn(t, me().id)) {
      const share = hoursForPerson(t, me().id);
      return {
        tone: "ok",
        title: "You helped",
        body: pt
          ? `${share}h studio pay on this task. ${name || "Who"} still sends to LP.`
          : `${share}h studio pay on this task. ${name || "Who"} still owns Done.`,
      };
    }
    if (t.studioStatus === "closed") {
      return { tone: "ok", title: "Closed", body: "Client accepted. This task is finished." };
    }
    if (t.studioStatus === "cancelled") {
      return { tone: "ok", title: "Cancelled", body: "LP / DL stopped this. Hours stay if logged." };
    }
    if (t.studioStatus === "paused") {
      return { tone: "wait", title: "On Pause", body: "Waiting. LP / DL resumes when the project is back." };
    }
    if (t.studioStatus === "approve") {
      return { tone: "ok", title: "Sent to client", body: "LP already sent this. Nothing else on this card." };
    }
    if (t.studioStatus === "preview") {
      return {
        tone: "wait",
        title: "Preview · Client",
        body: "One pass is with the client. After they ok it, LP sets Finalize · MD — then you put WIP · MD and finish.",
      };
    }
    if (t.studioStatus === "finalize") {
      return {
        tone: "do",
        title: "WIP · MD",
        body: "Preview is approved. Set WIP · MD, finish the rest, paste the link, then Send to LP.",
      };
    }
    if (t.studioStatus === "tlcheck" && !pt) {
      return { tone: "wait", title: "Waiting for TL", body: "Result is in. Team Lead checks it, then Done." };
    }
    if (t.studioStatus === "done") {
      return pt
        ? {
            tone: "do",
            title: "Sent to LP",
            body: "Anastasia has it — or set Preview · Client yourself if this pass is the one-size preview for the client.",
          }
        : {
            tone: "wait",
            title: "Waiting for LP",
            body: "TL already checked. Line Producer sends it to the client.",
          };
    }
    if (t.studioStatus === "revision") {
      return { tone: "fix", title: "Need Fixing", body: "" };
    }
    if (!hasResult) {
      return { tone: "do", title: "Your job", body: "" };
    }
    return {
      tone: "do",
      title: pt ? "Send to LP" : "Send to TL",
      body: pt ? "Or set Preview · Client if this is the one-pass preview." : "",
    };
  }
  if (role === "teamlead") {
    if (pt) {
      return { tone: "wait", title: "Playtika", body: "No Team Lead on Playtika. Anastasia (LP) owns this board." };
    }
    if (t.studioStatus === "cancelled") {
      return { tone: "ok", title: "Cancelled", body: "LP / DL stopped this. Hours stay if logged." };
    }
    if (t.studioStatus === "paused") {
      return { tone: "wait", title: "On Pause", body: "Waiting. LP / DL resumes when the project is back." };
    }
    if (!t.assigneeId) {
      return { tone: "do", title: "Your job", body: "Assign a designer. They see it in their queue after Save." };
    }
    if (mine && t.studioStatus !== "done" && t.studioStatus !== "approve" && t.studioStatus !== "closed") {
      if (t.studioStatus === "revision") {
        return { tone: "fix", title: "This is your work · Need Fixing", body: "Fix, paste the new result link, then TL Check." };
      }
      if (t.studioStatus === "tlcheck") {
        return { tone: "do", title: "Your work · TL Check", body: "Need Fixing if it needs another pass. Ready to send when you accept it." };
      }
      if (!hasResult) {
        return { tone: "do", title: "This is your work", body: "Same as MD: paste the result link, then TL Check." };
      }
      return { tone: "do", title: "TL Check", body: "Result link is in. Set TL Check, then Ready to send." };
    }
    if (t.studioStatus === "tlcheck") {
      return { tone: "do", title: "Your job", body: `${name || "Designer"} submitted. Need Fixing if it is not ready. Ready to send if you accept it.` };
    }
    if (t.studioStatus === "done") {
      return { tone: "wait", title: "Waiting for LP", body: `${name || "Designer"} is Ready to send. You cannot Send to client — that is LP.` };
    }
    if (t.studioStatus === "closed") {
      return { tone: "ok", title: "Closed", body: "Client accepted. This task is finished." };
    }
    if (t.studioStatus === "approve") {
      return { tone: "ok", title: "Sent to client", body: "Nothing else on this card." };
    }
    if (t.studioStatus === "revision") {
      return { tone: "fix", title: "Need Fixing", body: `${name || "Designer"} must fix and paste a new result.` };
    }
    return { tone: "wait", title: "Assigned", body: `${name || "They"} work this. Reassign here if the person is wrong.` };
  }
  if (t.studioStatus === "closed") {
    return { tone: "ok", title: "Closed", body: "Client accepted. Hours stay on this month." };
  }
  if (t.studioStatus === "cancelled") {
    return { tone: "ok", title: "Cancelled", body: "Stopped. Reopen with Ready / WIP when needed." };
  }
  if (t.studioStatus === "paused") {
    return { tone: "do", title: "On Pause", body: "Resume with WIP · MD (or Ready) when the project is back." };
  }
  if (t.studioStatus === "approve") {
    return { tone: "ok", title: "Already sent", body: "Copy the Monday reply if External Weekly still needs it. Mark Closed when the client accepts." };
  }
  if (t.studioStatus === "preview") {
    return {
      tone: "do",
      title: "Finalize · MD",
      body: "Preview is with the client. If they ok it → Finalize · MD (Sergey then sets WIP · MD himself). Bounce → Need Fixing. Full accept with nothing left → Closed.",
    };
  }
  if (t.studioStatus === "finalize") {
    return {
      tone: "wait",
      title: "Waiting for MD",
      body: `${name || "Designer"} must set WIP · MD and finish. You send again only after Sent to LP.`,
    };
  }
  if (t.studioStatus === "done" && hasResult) {
    return {
      tone: "do",
      title: "Your job",
      body: pt
        ? "Sent to LP — result is in. Send preview (one pass) or Send to client (final). Mark Closed if Playtika already accepted."
        : "Ready to send — result is in. Send to client, or Mark Closed if SuperPlay already accepted.",
    };
  }
  if (t.studioStatus === "tlcheck" && !pt) {
    return { tone: "wait", title: "Waiting for TL", body: `${name || "Designer"} submitted for TL Check. If they are away, set Ready to send yourself. Send only after Ready to send.` };
  }
  if (!t.assigneeId) {
    return pt
      ? { tone: "wait", title: "Unassigned", body: "Set hours if needed. Assign Sergey (or who works it). You send only after Sent to LP." }
      : { tone: "wait", title: "Waiting for TL", body: "Set hours if needed. Team Lead assigns. If MD or TL are away, set the status yourself. You send only after Ready to send." };
  }
  if (t.studioStatus === "revision") {
    return pt
      ? { tone: "wait", title: "In Need Fixing", body: `${name || "Designer"} is fixing. You send only after Sent to LP.` }
      : { tone: "wait", title: "In Need Fixing", body: `${name || "Designer"} is fixing. If they are away, set the status yourself. Send only after Ready to send.` };
  }
  return {
    tone: "wait",
    title: "In progress",
    body: pt
      ? `${name || "Designer"} is on this. Send preview / Send to client only after Sent to LP and the result link is pasted.`
      : `${name || "Designer"} is on this. If they are away, set the status yourself. Send only when status is Ready to send and the result link is pasted.`,
  };
}
function playableCardJob(t, { role, mine, hasResult, name }) {
  const st = playableStatusKey(t);
  const prog = person(t.programmerId);
  const progName = prog ? displayName(prog) : "";
  const html = playableInHtml(t);
  if (role === "art_director") {
    // Sound pass first — Anna often sits as AD help, not lead art.
    if (st === "sfx" && playableSfxActor(t)) {
      return {
        tone: "do",
        title: "Add SFX",
        body: "1) Put sounds in the project Sounds folder. 2) Optional: WIP · SFX while you work. 3) SFX in when ready — that signals DEV.",
      };
    }
    if (st === "wip" && playableStatusFrom(t) === "sfx" && playableSfxActor(t)) {
      return {
        tone: "do",
        title: "WIP · SFX",
        body: "Finish sound in the Sounds folder, then SFX in for DEV.",
      };
    }
    if (!mine && helpedOn(t, me().id)) {
      return { tone: "ok", title: "You helped", body: `${hoursForPerson(t, me().id)}h on this playable. ${name || "AD"} owns the card.` };
    }
    if (st === "closed") return { tone: "ok", title: "Closed", body: "Client accepted. This playable is finished." };
    if (st === "cancelled") return { tone: "ok", title: "Cancelled", body: "LP / DL stopped this playable. Hours stay if logged." };
    if (st === "paused") return { tone: "wait", title: "On Pause", body: "Waiting. LP / DL resumes when the project is back." };
    if (st === "approve") return { tone: "ok", title: "Sent to client", body: "LP already sent the HTML. Nothing else on this card." };
    if (st === "artready") return { tone: "wait", title: "to DEV", body: "" };
    if (st === "done") return { tone: "wait", title: "Waiting for LP", body: "" };
    if (playableBothFix(t) && !playableAdDelivered(t)) {
      return {
        tone: "fix",
        title: "Need Fixing · Art/HTML",
        body: "Art still needs a fix alongside HTML. Update the storyboard, then Send to LP.",
      };
    }
    if (html) return { tone: "wait", title: "Waiting for DEV / LP", body: "" };
    if (st === "clientart") return { tone: "wait", title: "Art · Client", body: "" };
    if (st === "check") {
      if (!playableAdDelivered(t)) {
        return { tone: "do", title: "Your job", body: "" };
      }
      return { tone: "do", title: "Check", body: "" };
    }
    if (st === "revision") {
      return {
        tone: "fix",
        title: "Need Fixing",
        body: "",
      };
    }
    if (st === "wip") return { tone: "do", title: "WIP", body: "" };
    return { tone: "do", title: "Your job", body: "" };
  }
  if (role === "programmer") {
    const onDev = String(t.programmerId || "") === String(me().id);
    if (st === "closed" || st === "approve") return { tone: "ok", title: st === "closed" ? "Closed" : "Sent to client", body: "Nothing else on this card." };
    if (!onDev) return { tone: "wait", title: "Not on you yet", body: "You are not on this card. LP can assign you from Ready — you start HTML after LP taps to DEV." };
    if (st === "done") return { tone: "wait", title: "Waiting for LP", body: "" };
    if (html) {
      if (playableMdPending(t)) {
        const md = person(t.motionId);
        return {
          tone: "wait",
          title: "Waiting for MD",
          body: `${md ? displayName(md) : "MD"} makes the sequence, then Send to DEV.`,
        };
      }
      if (st === "sfxin") {
        return {
          tone: "do",
          title: "SFX in",
          body: "Sound is ready in the project Sounds folder. Put it into the HTML, then Send to LP.",
        };
      }
      if (st === "wip" && playableStatusFrom(t) === "sfxin") {
        return {
          tone: "do",
          title: "WIP · DEV",
          body: "Finish putting SFX into the HTML, then Send to LP.",
        };
      }
      if (st === "revision") {
        return { tone: "fix", title: "Need Fixing", body: "" };
      }
      if (playableDevDelivered(t)) return { tone: "wait", title: "Waiting for LP", body: "" };
      if (st === "artready") return { tone: "do", title: "to DEV", body: "" };
      if (playableSequenceUrl(t) && st === "check") {
        return { tone: "do", title: "Sequence in", body: "MD handed the sequence. Insert it into HTML, then Send to LP." };
      }
      if (!hasResult) return { tone: "do", title: "Your job", body: "" };
      return { tone: "do", title: "Send to LP", body: "" };
    }
    return { tone: "wait", title: "Art is still in progress", body: "" };
  }
  if (role === "designer") {
    const onMd = String(t.motionId || "") === String(me().id);
    if (onMd && playableMdPending(t)) {
      if (st === "revision") {
        return { tone: "fix", title: "Need Fixing · HTML", body: "Make the sequence from the client video, paste the Sequence link, then Send to DEV." };
      }
      if (st === "wip") {
        return {
          tone: playableSequenceUrl(t) ? "do" : "do",
          title: "WIP · sequence",
          body: playableSequenceUrl(t)
            ? "Sequence link is in. Send to DEV."
            : "Paste the Sequence link, then Send to DEV.",
        };
      }
      return { tone: "do", title: "Your job", body: "Paste the Sequence link, then Send to DEV." };
    }
    if (onMd && hoursForPerson(t, me().id)) {
      return { tone: "ok", title: "MD on this card", body: `${hoursForPerson(t, me().id)}h logged. DEV / LP continue the HTML.` };
    }
    return { tone: "ok", title: "Art help", body: `${hoursForPerson(t, me().id) || 0}h on this playable. LP owns Done and Need Fixing — you do not change status.` };
  }
  if (role === "teamlead") {
    if (st === "closed") return { tone: "ok", title: "Closed", body: "Client accepted. This playable is finished." };
    if (st === "approve" || st === "done") return { tone: "wait", title: "With LP", body: "AD / DEV finished this step. Only LP sends to SuperPlay." };
    return { tone: "wait", title: "Playables seats are LP", body: "Read the card. LP assigns AD / DEV. You do not set Playables status." };
  }
  if (st === "closed") return { tone: "ok", title: "Closed", body: "Client accepted. Hours stay on this month." };
  if (st === "cancelled") return { tone: "ok", title: "Cancelled", body: "Project stopped. Reopen with Ready to Start if it comes back." };
  if (st === "paused") return { tone: "wait", title: "On Pause", body: "Parked for now. Resume with Ready to Start or WIP when it moves again." };
  if (st === "approve") return { tone: "ok", title: "Already sent", body: "HTML is with the client. Mark Closed when they accept. Need Fixing if they bounce it. SuperPlay: Add SFX when sound is still needed (Anna)." };
  if (st === "sfx") {
    const ad = person(playableAdId(t));
    return {
      tone: "wait",
      title: "Add SFX",
      body: `${ad ? displayName(ad) : "AD"} puts sound in Sounds, then SFX in for DEV.`,
    };
  }
  if (st === "sfxin") {
    return {
      tone: "wait",
      title: "SFX in",
      body: progName ? `${progName} puts SFX into HTML, then Send to LP.` : "Assign DEV — sound is ready in Sounds.",
    };
  }
  if (st === "done" && hasResult) {
    return {
      tone: "do",
      title: "Your job",
      body: "HTML is in. Prefer Send to client (copies the reply). Or Mark Closed if they already accepted.",
    };
  }
  if (st === "check") {
    if (html && t.programmerId && !playableDevDelivered(t)) {
      return {
        tone: "wait",
        title: playableSequenceReady(t) ? "Sequence with DEV" : "Waiting on DEV",
        body: progName || "DEV builds HTML, then Send to LP.",
      };
    }
    return {
      tone: "do",
      title: "Your job",
      body: html
        ? "HTML is in. Prefer Send to client → HTML · Client. Need Fixing if it still needs work."
        : "Storyboard is in. Prefer Send to client → Art · Client, or to DEV when the board is approved.",
    };
  }
  if (st === "clientart") return { tone: "wait", title: "Art · Client", body: "Waiting on the client. Need Fixing if they bounce it. to DEV when they approve the board." };
  if (st === "artready") {
    if (!t.programmerId) {
      return { tone: "do", title: "Assign DEV", body: "" };
    }
    if (playableDevDelivered(t)) {
      return { tone: "do", title: "HTML is in", body: "" };
    }
    return { tone: "wait", title: "to DEV", body: progName };
  }
  if (html && t.programmerId) {
    if (playableDevDelivered(t)) {
      return { tone: "do", title: "HTML is in", body: "" };
    }
    if (st === "new") {
      return { tone: "wait", title: "Waiting for DEV", body: progName };
    }
    return { tone: "wait", title: "In WIP", body: progName };
  }
  if (st === "revision") return { tone: "wait", title: "Need Fixing", body: html ? progName : name };
  const ad = playableAdId(t);
  if (!ad && !t.programmerId) {
    return { tone: "do", title: "Assign people", body: "Put AD and DEV on the card now. Hours sit next to the person. One DEV is enough if this is code-only." };
  }
  if (!ad && t.programmerId) {
    return {
      tone: "wait",
      title: "In progress",
      body: `${progName || "Programmer"} is on this. One DEV is enough — put AD on only if art starts.`,
    };
  }
  if (st === "wip") return { tone: "wait", title: "WIP", body: name };
  if (st === "new") {
    return { tone: "wait", title: "Waiting for AD", body: name };
  }
  return { tone: "wait", title: "In progress", body: name };
}
function showResultField(t) {
  const hasLink = Boolean(taskLinkUrl(t) || String(t.storyboardUrl || "").trim());
  if (hasLink) return true;
  if (isPlayables(t)) {
    if (canOps()) return true;
    if (isProgrammer() && String(t.programmerId || "") === String(me().id)) return true;
    if (isDesigner() && String(t.motionId || "") === String(me().id)) return true;
    if (isArtDirector() && playableAdId(t) === me().id) {
      const st = playableStatusKey(t);
      // Add SFX / WIP · SFX: show existing HTML link read-only (no paste duty).
      if (st === "sfx" || (st === "wip" && playableStatusFrom(t) === "sfx")) return hasLink;
      if (!playableInHtml(t) || playableBothFix(t)) return true;
    }
    return false;
  }
  if (t.assigneeId === me().id && (isDesigner() || isTeamLead())) return true;
  if (canOps() && t.studioStatus !== "new") return true;
  return false;
}
function fillDrivePackIfMissing(t) {
  if (!isStudioHost() || !canOps()) return;
  if ((hasDriveDoc(t) && hasDriveFolder(t)) || state.driveTried[t.id]) return;
  // Create already spawned the pack. A second /api/drive/ensure raced it and
  // made a twin folder with the same name.
  if (state.driveQueued[t.id]) return;
  state.driveTried[t.id] = true;
  api("/api/drive/ensure", { id: t.id, month: taskMonth(t), role: me().role }).then((out) => {
    const hadDoc = hasDriveDoc(t);
    if (out.state) applyState(out.state, { render: uploadsBusy() ? false : undefined });
    if (out.ok && state.openId === t.id) {
      if (uploadsBusy()) syncOpenCardFiles(state.db?.tasks?.find((row) => row.id === t.id) || t);
      else openTask(t.id);
    }
    else if (out.error) toast(out.error);
    if (out.ok && out.docUrl && !hadDoc) toast("Linked the brief Doc from Drive");
  });
}
async function retryDrivePack(t) {
  state.driveTried[t.id] = false;
  state.driveQueued[t.id] = false;
  let out = await api("/api/drive/ensure", { id: t.id, month: taskMonth(t), role: me().role });
  if (out.error || !out.ok) {
    toast(out.error || "Drive folder was not created");
    if (state.openId === t.id && !uploadsBusy()) openTask(t.id);
    return;
  }
  if (out.state) applyState(out.state, { render: uploadsBusy() ? false : undefined });
  toast("Drive folder + brief Doc ready");
  if (state.openId === t.id) {
    if (uploadsBusy()) syncOpenCardFiles(state.db?.tasks?.find((row) => row.id === t.id) || t);
    else openTask(t.id);
  }
}

function bindDriveButtons() {
  $("btnDrivePull")?.addEventListener("click", pullDrive);
  const excelBtn = $("btnExcelPull");
  if (excelBtn && !excelBtn.dataset.bound) {
    excelBtn.dataset.bound = "1";
    excelBtn.addEventListener("click", pullExcel);
  }
}
function timeCell(t) {
  const hours = t.hours || hoursFromShifts(t.shifts || 0);
  if (isPlayables(t)) {
    const shown = isPerformer()
      ? hoursForPerson(t, me().id)
      : isFinance()
        ? playableDeskTotal(t)
        : playableCrewTotal(t);
    return shown ? `${shown}h` : `<span class="empty">—</span>`;
  }
  if (isPlaytika(t)) {
    // Pipeline Time = billed Who · hours (lengths roll into each MD).
    const people = hoursOf(t);
    return people ? `${people}h` : `<span class="empty">—</span>`;
  }
  if (canEditTime()) {
    return `<span class="time-edit">
      ${deskNumInput("shift-in", t.id, t.shifts, `Shifts · hours = shifts × ${shiftHours()}`)}
      <small>${hours ? hours + "h" : "—"}</small>
    </span>`;
  }
  if (!t.shifts && !t.hours) return `<span class="empty">—</span>`;
  return `${t.shifts || "—"} / ${hours || "—"}h`;
}

function statusRank(t) {
  const key = isPlayables(t) ? playableStatusKey(t) : t.studioStatus || "new";
  return STATUS[key]?.order || 99;
}

function isUrgent(t) {
  return Boolean(t && t.urgent);
}

function sortedTasks(list) {
  return list.slice().sort((a, b) => {
    // Only Closed is inactive — everything else stays above it.
    const aa = Number(isBoardActive(a));
    const bb = Number(isBoardActive(b));
    if (aa !== bb) return bb - aa;
    const u = Number(isUrgent(b)) - Number(isUrgent(a));
    if (u) return u;
    const d = statusRank(a) - statusRank(b);
    if (d) return d;
    return String(a.name).localeCompare(String(b.name));
  });
}

const REPORT_SORT_KEY = "lg-report-sort";

function reportSortState() {
  if (!state.reportSort) {
    let saved = null;
    try {
      saved = JSON.parse(localStorage.getItem(REPORT_SORT_KEY) || "null");
    } catch {
      saved = null;
    }
    // Migrate older "name" / "status" string preference.
    if (saved === "name" || saved === "status") saved = { key: saved, dir: "asc" };
    if (saved && ["name", "status", "hours", "shifts"].includes(saved.key)) {
      state.reportSort = { key: saved.key, dir: saved.dir === "desc" ? "desc" : "asc" };
    } else {
      state.reportSort = { key: "status", dir: "asc" };
    }
  }
  const key = ["name", "status", "hours", "shifts"].includes(state.reportSort.key)
    ? state.reportSort.key
    : "status";
  const dir = state.reportSort.dir === "desc" ? "desc" : "asc";
  return { key, dir };
}

function setReportSort(key) {
  const want = ["name", "status", "hours", "shifts"].includes(key) ? key : "status";
  const cur = reportSortState();
  let dir = want === "hours" || want === "shifts" ? "desc" : "asc";
  if (cur.key === want) dir = cur.dir === "asc" ? "desc" : "asc";
  state.reportSort = { key: want, dir };
  localStorage.setItem(REPORT_SORT_KEY, JSON.stringify(state.reportSort));
}

/** Client / Hours desk: click column headers — name, status, hours/shifts. */
function reportSortedTasks(list, sort = reportSortState()) {
  const rows = list.slice();
  const flip = sort.dir === "desc" ? -1 : 1;
  return rows.sort((a, b) => {
    let cmp = 0;
    if (sort.key === "name") {
      cmp = String(a.name || "").localeCompare(String(b.name || ""), undefined, { sensitivity: "base" });
    } else if (sort.key === "hours") {
      cmp = (Number(hoursOf(a)) || 0) - (Number(hoursOf(b)) || 0);
    } else if (sort.key === "shifts") {
      cmp = (Number(a.shifts) || 0) - (Number(b.shifts) || 0);
    } else if (isClientDoor()) {
      cmp = clientPhaseRank(a) - clientPhaseRank(b);
    } else {
      const u = Number(isUrgent(b)) - Number(isUrgent(a));
      if (u) return u;
      cmp = statusRank(a) - statusRank(b);
    }
    if (cmp) return cmp * flip;
    return String(a.name || "").localeCompare(String(b.name || ""), undefined, { sensitivity: "base" });
  }).sort((a, b) => Number(isClosedTask(a)) - Number(isClosedTask(b)) || (isClosedTask(a) && isClosedTask(b) ? closeStamp(b) - closeStamp(a) : 0));
}

function reportSortTh(key, label, extraClass = "") {
  const sort = reportSortState();
  const on = sort.key === key;
  const aria = on ? (sort.dir === "desc" ? "descending" : "ascending") : "none";
  const mark = on ? (sort.dir === "desc" ? "↓" : "↑") : "";
  return `<th class="${extraClass} sp-sort-th${on ? " is-sorted" : ""}" data-report-sort="${escapeHtml(key)}" role="columnheader" aria-sort="${aria}" data-tip="Sort by ${escapeHtml(label)}"><button type="button" class="sp-sort-head">${escapeHtml(label)}${mark ? `<span class="sp-sort-mark" aria-hidden="true">${mark}</span>` : ""}</button></th>`;
}

function loadTone(hours, fair) {
  // 0 h on assigned work = free, not EMPTY (Design System LoadChip).
  if (!hours) return "free";
  if (!fair) return "even";
  if (hours < fair * 0.7) return "light";
  if (hours > fair * 1.3) return "heavy";
  return "even";
}

function renderLoad() {
  const box = $("load");
  if (!box) return;
  if (
    isPhone() ||
    isClient() ||
    isDesigner() ||
    isArtDirector() ||
    isProgrammer() ||
    state.view === "overview" ||
    state.view === "close" ||
    state.view === "team" ||
    state.view === "crew" ||
    state.view === "payouts" ||
    state.view === "cabinets" ||
    state.view === "guide" ||
    state.view === "excel" ||
    state.view === "report" ||
    state.view === "ownerFinance"
  ) {
    box.hidden = true;
    box.innerHTML = "";
    return;
  }
  box.hidden = false;
  const people = boardPeople();
  const tasks = monthTasks();
  // Only people seated on a task this month — empty EMPTY cards clutter Load.
  const rows = people
    .map((p) => {
      const mine = tasks.filter((t) => assignedOnTask(t, p.id));
      const hours = mine.reduce((s, t) => s + hoursForPerson(t, p.id), 0);
      return { person: p, mine, count: mine.length, hours };
    })
    .filter((r) => r.count > 0);
  if (
    state.designerFilter &&
    !isBoardMetaFilter(state.designerFilter) &&
    !rows.some((r) => r.person.id === state.designerFilter)
  ) {
    state.designerFilter = null;
  }
  const unassigned = tasks.filter((t) =>
    isPlayables(t) ? !playableAdId(t) && !t.programmerId : !t.assigneeId
  );
  const unHours = unassigned.reduce((s, t) => s + deskHours(t), 0);
  const assignedHours = rows.reduce((s, r) => s + r.hours, 0);
  const fair = rows.length ? assignedHours / rows.length : 0;
  const projLabel = (n) => (n === 1 ? "project" : "projects");
  const cards = rows
    .map((r) => {
      const tone = loadTone(r.hours, fair);
      const on = state.designerFilter === r.person.id ? " on" : "";
      const role = JOB_BADGE[r.person.role]?.code || ROLE_LABEL[r.person.role] || r.person.role || "";
      const hrs = r.hours ? `${fmtReportNum(r.hours, 1)} h` : "0 h";
      const share = Math.max(8, Math.round((r.hours / Math.max(fair * 2, 1)) * 100));
      return `<button type="button" class="load-card ${tone}${on}" data-filter="${r.person.id}" data-tip="${escapeHtml(r.person.name || "")} · ${escapeHtml(role)}">
        ${personCell(r.person.id)}<span class="load-role">${escapeHtml(role)}</span><span class="load-tone">${tone}</span>
        <span class="load-bar" aria-hidden="true"><u style="width:${Math.min(100, share)}%"></u></span>
        <span class="load-nums">${r.count} tasks · ${hrs}</span>
      </button>`;
    })
    .join("");
  const unOn = state.designerFilter === "unassigned" ? " on" : "";
  const unCard = unassigned.length
    ? `<button type="button" class="load-card unassigned${unOn}" data-filter="unassigned">
        <span class="person"><span class="avatar" style="background:var(--lg-avatar-fallback)">?</span>Unassigned</span>
        <span class="load-tag">open</span>
        <span class="load-nums"><b>${unassigned.length}</b> ${projLabel(unassigned.length)} · <b>${unHours.toFixed(1)} h</b></span>
      </button>`
    : "";
  const empty = !cards && !unCard ? `<div class="load-empty">No one assigned this month.</div>` : "";
  const personOn = rows.find((r) => r.person.id === state.designerFilter);
  const teamHours = rows.reduce((s, r) => s + r.hours, 0) + (unassigned.length ? unHours : 0);
  const teamTasks = rows.reduce((s, r) => s + r.count, 0) + unassigned.length;
  const monthName = String(monthLabel(state.month) || "").split(" ")[0] || "";
  const stackGroup = rows.map((r) => ({ name: displayName(r.person) || r.person.name || "?", color: personSwatch(r.person) }));
  const stack = rows
    .map((r) => avatarHtml(r.person, displayName(r.person), stackGroup))
    .join("");
  const filtered = Boolean(personOn) || state.designerFilter === "unassigned";
  const btnFace = personOn
    ? `${avatarHtml(personOn.person)}<span>${escapeHtml(displayName(personOn.person))}</span>`
    : state.designerFilter === "unassigned"
      ? `<span>Unassigned</span>`
      : `<span class="team-stack">${stack}</span><span>Team · ${fmtReportNum(teamHours, 1)} h</span>`;
  box.innerHTML = `<div class="team-load${teamPopOpen ? " is-open" : ""}${filtered ? " is-filtered" : ""}">
      <button type="button" class="team-btn" id="btnTeamLoad" aria-expanded="${teamPopOpen ? "true" : "false"}" aria-controls="teamPop">
        ${btnFace}<span class="team-chev">▾</span>
      </button>
      <div class="team-pop" id="teamPop" ${teamPopOpen ? "" : "hidden"} role="dialog" aria-label="Team load this month">
        <div class="team-pop-h">Team load · ${escapeHtml(monthName)}<b>${teamTasks} tasks · ${fmtReportNum(teamHours, 1)} h</b></div>
        <div class="load-row">${cards}${unCard}${empty}</div>
      </div>
    </div>`;
  $("btnTeamLoad")?.addEventListener("click", (e) => {
    e.stopPropagation();
    teamPopOpen = !teamPopOpen;
    renderLoad();
  });
  box.querySelectorAll(".load-card").forEach((el) => {
    el.addEventListener("click", () => {
      const id = el.dataset.filter;
      state.designerFilter = state.designerFilter === id ? null : id;
      teamPopOpen = false;
      render();
    });
  });
}

function projectShort(name) {
  const parts = String(name || "")
    .split(/[_|]+/)
    .map((s) => s.trim())
    .filter(Boolean);
  const skip = (p) =>
    /^(DD|DX|DS|DM)[-]/i.test(p) ||
    /^(EN|JA|IT|DE|FR|UA|LOC|HC|MGX|Comp|Resize)$/i.test(p) ||
    /^\d+s$/i.test(p) ||
    /SettAI/i.test(p);
  const nice = parts.filter((p) => !skip(p) && /[A-Za-z]{3,}/.test(p));
  return nice[0] || parts[1] || String(name).slice(0, 28);
}

function excelDate(value) {
  const m = String(value || "").match(/^(\d{4})-(\d{2})-(\d{2})/);
  if (m) return `${m[3]}/${m[2]}`;
  return value || "";
}
function parseDeadlineIso(value) {
  const s = String(value || "").trim();
  if (!s) return "";
  const ymd = s.match(/^(\d{4})-(\d{2})-(\d{2})/);
  if (ymd) return `${ymd[1]}-${ymd[2]}-${ymd[3]}`;
  const dmy = s.match(/^(\d{1,2})[./](\d{1,2})(?:[./](\d{2,4}))?$/);
  if (!dmy) return "";
  const year = dmy[3]
    ? dmy[3].length === 2
      ? `20${dmy[3]}`
      : dmy[3]
    : String(state.month || "").slice(0, 4) || "2026";
  return `${year}-${String(dmy[2]).padStart(2, "0")}-${String(dmy[1]).padStart(2, "0")}`;
}
function deadlineMark(t) {
  const iso = parseDeadlineIso(t.deadline);
  if (!iso) return { cls: "none", iso: "", label: "—", title: "No deadline", fill: 0 };
  const due = new Date(`${iso}T12:00:00`);
  if (Number.isNaN(due.getTime())) return { cls: "none", iso: "", label: "—", title: "No deadline", fill: 0 };
  const today = new Date();
  today.setHours(12, 0, 0, 0);
  const start = new Date(`${t.month || state.month}-01T12:00:00`);
  const span = Math.max(1, due - start);
  const fill = Math.max(0, Math.min(1, (today - start) / span));
  const days = Math.round((due - today) / 86400000);
  const label = excelDate(iso);
  if (t.studioStatus === "closed") return { cls: "closed", iso, label, title: "Closed", fill };
  if (days < 0) return { cls: "late", iso, label, title: `${-days}d late`, fill: 1 };
  if (days === 0) return { cls: "soon", iso, label, title: "Due today", fill };
  if (days <= 2) return { cls: "soon", iso, label, title: `${days}d left`, fill };
  return { cls: "ok", iso, label, title: `${days}d left`, fill };
}
function dueWords(t) {
  const d = deadlineMark(t);
  if (!d.iso) return { cls: "none", main: "—", sub: "", title: "No deadline" };
  const due = new Date(`${d.iso}T12:00:00`);
  const today = new Date();
  today.setHours(12, 0, 0, 0);
  const days = Math.round((due - today) / 86400000);
  const dateLbl = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short" }).format(due);
  if (t.studioStatus === "closed") return { cls: "closed", main: dateLbl, sub: "closed", title: "Closed" };
  if (days < 0) return { cls: "late", main: dateLbl, sub: `${-days} day${-days === 1 ? "" : "s"} late`, title: d.title };
  if (days === 0) return { cls: "soon", main: dateLbl, sub: "today", title: "Due today" };
  if (days === 1) return { cls: "soon", main: dateLbl, sub: "tomorrow", title: "Due tomorrow" };
  return { cls: days <= 7 ? "week" : "ok", main: dateLbl, sub: `in ${days} days`, title: d.title };
}
function dueShortBit(d) {
  if (!d.sub) return "";
  if (d.cls === "late") return d.sub.replace(/ days? late$/, "d");
  if (d.sub === "today" || d.sub === "tomorrow" || d.sub === "closed") return d.sub;
  return d.sub.replace(/^in /, "").replace(/ days?$/, "d");
}
function dueNarrow() {
  if (isPhone()) return false;
  const mainW = document.querySelector(".main")?.clientWidth || 0;
  return (mainW || window.innerWidth) <= 1000;
}
function dueCell(t) {
  const d = dueLine(t);
  if (!deadlineMark(t).iso) return `<span class="no-dl">No dead line</span>`;
  return `<div class="due due-${d.cls}" data-tip="${escapeHtml(d.title)}"><span>${escapeHtml(d.text)}</span></div>`;
}

// HTML · Client is the playable label of status key "approve". Same list drives the column and the With client filter.
const CLIENT_WAIT_STATUSES = ["approve", "preview", "clientart"];
function isClientWaitStatus(st) {
  return CLIENT_WAIT_STATUSES.includes(String(st || ""));
}
function seesClientWait() {
  return canOps() || isTeamLead();
}
function clientWaitLimitDays(t) {
  const raw = clientMeta(clientOf(t))?.clientWaitLimitDays;
  const n = Number(raw);
  return Number.isFinite(n) && n > 0 ? n : 0;
}
function statusLogRows(t) {
  return [...(t?.statusLog || [])]
    .filter((row) => row && row.at && row.to)
    .sort((a, b) => String(a.at).localeCompare(String(b.at)));
}
function hasStatusHistory(t) {
  return statusLogRows(t).length > 0;
}
function deadlineOverdueAt(t) {
  const iso = parseDeadlineIso(t?.deadline);
  if (!iso) return NaN;
  const next = new Date(`${iso}T00:00:00`);
  if (Number.isNaN(next.getTime())) return NaN;
  next.setDate(next.getDate() + 1);
  return next.getTime();
}
function statusHistoryParts(t) {
  const rows = statusLogRows(t);
  const now = Date.now();
  const overdueAt = deadlineOverdueAt(t);
  const parts = [];
  const pushPiece = (base, start, end, overdue) => {
    if (!Number.isFinite(start) || !Number.isFinite(end) || end <= start) return;
    parts.push({
      from: start,
      to: end,
      kind: base.kind,
      status: base.status,
      actorName: base.actorName,
      label: base.label,
      overdue: Boolean(overdue),
      days: (end - start) / 86400000,
    });
  };
  const pushPart = (status, start, end, actorName, label) => {
    if (!Number.isFinite(start) || !Number.isFinite(end) || end <= start) return;
    if (status === "closed" || status === "cancelled") return;
    const base = {
      kind: isClientWaitStatus(status) ? "wait" : "studio",
      status,
      actorName,
      label,
    };
    if (Number.isFinite(overdueAt) && end > overdueAt && start < overdueAt) {
      pushPiece(base, start, overdueAt, false);
      pushPiece(base, overdueAt, end, true);
    } else if (Number.isFinite(overdueAt) && start >= overdueAt) {
      pushPiece(base, start, end, true);
    } else {
      pushPiece(base, start, end, false);
    }
  };
  for (let i = 0; i < rows.length; i++) {
    const start = Date.parse(rows[i].at);
    const end = i + 1 < rows.length ? Date.parse(rows[i + 1].at) : now;
    const logged = String(rows[i].to || "");
    const status = i + 1 < rows.length ? logged : String(t?.studioStatus || logged);
    const actorName = String(rows[i].actorName || "").trim() || "Board";
    const label = i + 1 < rows.length ? statusLogLabel(rows[i], t) : statusText(status, t);
    pushPart(status, start, end, actorName, label);
  }
  return mergeHistoryParts(parts);
}
function mergeHistoryParts(parts) {
  const minMs = 2 * 3600000;
  const kept = parts.filter((part) => part.to - part.from >= minMs);
  const merged = [];
  for (const part of kept) {
    const prev = merged[merged.length - 1];
    if (prev && prev.kind === part.kind && prev.overdue === part.overdue) {
      prev.to = part.to;
      prev.days = (prev.to - prev.from) / 86400000;
      prev.labels.push(part.label);
      prev.actors.push(part.actorName);
      continue;
    }
    merged.push({
      ...part,
      labels: [part.label],
      actors: [part.actorName],
    });
  }
  return merged;
}
function statusHistorySummary(t) {
  const parts = statusHistoryParts(t);
  let client = 0;
  let studio = 0;
  let overdue = 0;
  for (const part of parts) {
    if (part.kind === "wait") client += part.days;
    else studio += part.days;
    if (part.overdue) overdue += part.days;
  }
  const rows = statusLogRows(t);
  const since = rows[0]?.at || "";
  return { parts, client, studio, overdue, since, total: studio + client };
}
function clientWaitDays(t) {
  const hist = statusHistorySummary(t);
  const rows = statusLogRows(t);
  const now = Date.now();
  let rounds = 0;
  let since = "";
  for (let i = 0; i < rows.length; i++) {
    if (isClientWaitStatus(rows[i].to) && (i === 0 || !isClientWaitStatus(rows[i - 1].to))) rounds += 1;
  }
  const nowWithClient = isClientWaitStatus(t?.studioStatus);
  if (nowWithClient) {
    for (let i = rows.length - 1; i >= 0; i--) {
      if (!isClientWaitStatus(rows[i].to)) break;
      since = rows[i].at;
    }
    if (!since && t?.statusAt) since = t.statusAt;
  }
  const current = since ? Math.max(0, (now - Date.parse(since)) / 86400000) : 0;
  return {
    client: hist.client,
    studio: hist.studio,
    overdue: hist.overdue,
    nowWithClient,
    since,
    rounds,
    current,
    parts: hist.parts,
  };
}
function waitDayLabel(n) {
  const rounded = Math.round((Number(n) || 0) * 10) / 10;
  if (rounded === 0) return "0";
  return rounded.toFixed(1);
}
function historyDayText(n) {
  return `${waitDayLabel(n)} d`;
}
function historyBarDayText(n) {
  return `${Math.round(Number(n) || 0)} d`;
}
function historyDateLabel(ms) {
  const at = new Date(ms);
  if (Number.isNaN(at.getTime())) return "";
  return new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short" }).format(at);
}
function historyPartTip(part) {
  const labels = [];
  for (const raw of part?.labels || [part?.label || part?.status]) {
    const label = String(raw || "").trim();
    if (label && labels[labels.length - 1] !== label) labels.push(label);
  }
  const actors = [];
  for (const raw of part?.actors || [part?.actorName]) {
    const who = String(raw || "").trim() || "Board";
    if (who && !actors.includes(who)) actors.push(who);
  }
  const chain = labels.join(" → ") || "Status";
  const who = actors.join(", ") || "Board";
  return `${chain} · ${who} · ${historyDateLabel(part.from)} – ${historyDateLabel(part.to)} · ${historyDayText(part.days)}`;
}
function historyPartClass(part) {
  const bits = ["tl-part", part.kind === "wait" ? "is-wait" : "is-studio"];
  if (part.overdue) bits.push("is-overdue");
  if (part.overdue && part.kind === "wait") bits.push("is-wait-part");
  return bits.join(" ");
}
function historyStripHtml(t) {
  if (!hasStatusHistory(t)) return "";
  const hist = statusHistorySummary(t);
  const limit = clientWaitLimitDays(t);
  const over = limit > 0 && hist.client > limit;
  const segs = hist.parts
    .map((part) => {
      const cls = [
        part.overdue ? "is-overdue" : part.kind === "wait" ? "is-wait" : "is-studio",
        part.overdue && part.kind === "wait" ? "is-wait-part" : "",
      ]
        .filter(Boolean)
        .join(" ");
      return `<i class="${cls}" style="flex:${Math.max(part.days, 0.05)}" data-tip="${escapeHtml(historyPartTip(part))}"></i>`;
    })
    .join("");
  const clientBit = over
    ? `<span class="k is-alarm"><b style="background:var(--lg-tl-wait)"></b>Client ${historyDayText(hist.client)} · Over client limit</span>`
    : `<span class="k"><b style="background:var(--lg-tl-wait)"></b>Client ${historyDayText(hist.client)}</span>`;
  const overdueBit =
    hist.overdue > 0
      ? `<span class="k is-alarm"><b style="background:var(--lg-tl-overdue)"></b>${Math.round(hist.overdue)}d late</span>`
      : "";
  const since = hist.since ? historyDateLabel(Date.parse(hist.since)) : "";
  return `<div class="tl-strip">
      <div class="tl-strip-track">${segs}</div>
      <div class="tl-strip-text">
        <span class="k"><b style="background:var(--lg-tl-studio)"></b>Studio ${historyDayText(hist.studio)}</span>
        ${clientBit}
        ${overdueBit}
        <span class="tot">${historyDayText(hist.total)} total${since ? ` · since ${escapeHtml(since)}` : ""}</span>
      </div>
    </div>`;
}
function clientWaitSinceLabel(iso) {
  const at = new Date(iso);
  if (Number.isNaN(at.getTime())) return "";
  return new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short" }).format(at);
}
function clientWaitCell(t) {
  const wait = clientWaitDays(t);
  const client = Number(waitDayLabel(wait.client));
  const studio = Number(waitDayLabel(wait.studio));
  const total = studio + client;
  const studioPct = total > 0 ? Math.round((studio / total) * 100) : 0;
  const clientPct = total > 0 ? 100 - studioPct : 0;
  const limit = clientWaitLimitDays(t);
  const over = limit > 0 && client > limit;
  const zero = client <= 0;
  const bits = [`Studio ${waitDayLabel(wait.studio)} d`, `With client ${waitDayLabel(wait.client)} d`];
  if (wait.nowWithClient && wait.since) {
    bits.push(`Current wait ${waitDayLabel(wait.current)} d since ${clientWaitSinceLabel(wait.since)}`);
  }
  bits.push(`Client rounds ${wait.rounds}`);
  const bar =
    limit > 0
      ? `<span class="sb" aria-hidden="true"><i class="st" style="width:${studioPct}%"></i><i class="cl" style="width:${clientPct}%"></i></span>`
      : "";
  return `<div class="cw${over ? " is-over" : ""}${zero ? " is-zero" : ""}" data-tip="${escapeHtml(bits.join(" · "))}">
      <span>${waitDayLabel(wait.client)} d</span>
      ${bar}
      ${wait.nowWithClient && limit > 0 ? `<i class="now" aria-hidden="true"></i>` : ""}
    </div>`;
}
function pipelineDueBucket(t) {
  if ((t.studioStatus || "") === "closed" || (t.studioStatus || "") === "cancelled") return "closed";
  const d = deadlineMark(t);
  if (!d.iso) return "later";
  const due = new Date(`${d.iso}T12:00:00`);
  const today = new Date();
  today.setHours(12, 0, 0, 0);
  const days = Math.round((due - today) / 86400000);
  if (days < 0) return "late";
  if (days <= 7) return "week";
  return "later";
}

function urgentMark(t) {
  if (!isUrgent(t)) return "";
  return `<span class="urgent-mark" data-tip="Urgent — do this first">!</span>`;
}

function withUrgentCue(t, job) {
  return job;
}

function fmtHours(n) {
  if (n === "" || n == null || Number.isNaN(Number(n))) return "";
  return Number(n).toFixed(1);
}

function fmtReportNum(n, digits) {
  const x = Number(n);
  if (!Number.isFinite(x)) return "";
  const rounded = Math.round(x * 10 ** digits) / 10 ** digits;
  return String(rounded);
}

function viewerZone() {
  try {
    return Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC";
  } catch {
    return "UTC";
  }
}
function viewerCity(zone) {
  const part = String(zone || "UTC").split("/").pop() || "UTC";
  return part.replace(/_/g, " ");
}
function stampParts(d) {
  const zone = viewerZone();
  const at = d || new Date();
  const date = new Intl.DateTimeFormat("en-GB", {
    timeZone: zone,
    day: "numeric",
    month: "short",
    year: "numeric",
  }).format(at);
  const time = new Intl.DateTimeFormat("en-GB", {
    timeZone: zone,
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  }).format(at);
  return { date, time, city: viewerCity(zone), zone };
}
let hoursStampTimer = 0;
function paintHoursStamp() {
  const el = $("spStamp");
  if (!el) return false;
  const { date, time, city } = stampParts();
  el.innerHTML = isClientDoor()
    ? `<span class="stamp-long">${escapeHtml(date)}, ${escapeHtml(time)} ${escapeHtml(city)}</span><span class="stamp-short">${escapeHtml(date.replace(/ \d{4}$/, ""))}, ${escapeHtml(time)}</span>`
    : `<b>${escapeHtml(date)}</b><span>${escapeHtml(time)} ${escapeHtml(city)}</span>`;
  return true;
}
function startHoursStamp() {
  paintHoursStamp();
  clearInterval(hoursStampTimer);
  hoursStampTimer = setInterval(() => {
    if (!paintHoursStamp()) clearInterval(hoursStampTimer);
  }, 1000);
}
function hoursXlsxName(res) {
  const raw = res.headers.get("Content-Disposition") || "";
  const m = raw.match(/filename="([^"]+)"/i);
  return m
    ? m[1]
    : `${activeClientId() === "slotomania" ? "SLOTOMANIA" : activeClientId() === "playtika" ? "PLAYTIKA" : "SUPERPLAY"}_${isClient() ? "projects" : "hours"}_${state.month}.xlsx`;
}
function bindHoursDownload() {
  $("btnHoursXlsx")?.addEventListener("click", downloadHoursXlsx);
}
async function downloadHoursXlsx() {
  const btn = $("btnHoursXlsx");
  setBusy(btn, true, "Building…");
  try {
    const qs = new URLSearchParams({ month: state.month, tz: viewerZone(), client: activeClientId() });
    const res = await fetch(`/api/hours/file?${qs}`, {
      credentials: "same-origin",
    });
    if (res.status === 401) {
      writeSession(null);
      showLogin();
      return;
    }
    if (!res.ok) {
      toast("Could not build the hours table");
      return;
    }
    const blob = await res.blob();
    triggerNamedDownload(blob, hoursXlsxName(res));
  } catch {
    toast("Could not build the hours table");
  } finally {
    setBusy(btn, false);
  }
}

function reportSections(tasks) {
  const sections = [];
  for (const dir of ["mgx", "playables"]) {
    const prefix = dir === "playables" ? "Playable" : "MGX";
    const bucket = tasks.filter((t) => directionOf(t) === dir);
    const lines = boardLines(bucket);
    for (const line of lines) {
      const rows = reportSortedTasks(bucket.filter((t) => taskLine(t) === line));
      if (!rows.length) continue;
      sections.push({
        dir,
        line,
        label: `${prefix} ${line}`,
        rows,
        shifts: rows.reduce((s, t) => s + (Number(t.shifts) || 0), 0),
        hours: rows.reduce((s, t) => s + hoursOf(t), 0),
      });
    }
  }
  return sections;
}
function reportDirBlock(sections, dir) {
  const rows = sections.filter((sec) => sec.dir === dir);
  const hours = rows.reduce((s, sec) => s + sec.hours, 0);
  const shifts = rows.reduce((s, sec) => s + sec.shifts, 0);
  return { rows, hours, shifts };
}

function kyivVisitStamp(iso) {
  const at = new Date(iso);
  if (Number.isNaN(at.getTime())) return "—";
  const fmt = new Intl.DateTimeFormat("en-GB", {
    timeZone: "Europe/Kyiv",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  });
  const parts = Object.fromEntries(fmt.formatToParts(at).map((p) => [p.type, p.value]));
  return `${parts.year}-${parts.month}-${parts.day} ${parts.hour}:${parts.minute}`;
}
function uaLabel(ua) {
  const s = String(ua || "");
  if (/Edg\//i.test(s)) return "Edge";
  if (/Chrome\//i.test(s) && !/Edg\//i.test(s)) return "Chrome";
  if (/Firefox\//i.test(s)) return "Firefox";
  if (/Safari\//i.test(s) && !/Chrome/i.test(s)) return "Safari";
  return s.slice(0, 28) || "—";
}
function visitPlace(row) {
  const country = String(row?.country || "").trim();
  const isp = String(row?.isp || "").trim();
  const host = String(row?.host || "").trim();
  if (country && isp && country.toLowerCase() !== isp.toLowerCase()) return `${country} · ${isp}`;
  if (country || isp) return country || isp;
  if (host) return host;
  return "—";
}
function superplayVisitsHtml() {
  const cid = activeClientId();
  const key =
    cid === "slotomania" ? "slotomaniaVisits" : cid === "playtika" ? "playtikaVisits" : "superplayVisits";
  const rows = Array.isArray(state.db?.[key]) ? state.db[key] : [];
  const who = clientMeta(cid).label;
  const blurb =
    "Clock is Kyiv time. Where is the IP country / provider — not the city on the clock. Login is SuperPlay, Playtika, or Slotomania.";
  if (!rows.length) {
    return `<section class="sp-visits">
      <h3>Sign-ins</h3>
      <p>${blurb}</p>
      <p class="sp-visits-empty">No ${escapeHtml(who)} sign-ins yet.</p>
    </section>`;
  }
  const body = rows
    .map(
      (row) => `<tr>
        <td>${escapeHtml(kyivVisitStamp(row.at))}</td>
        <td>${escapeHtml(row.login || who)}</td>
        <td class="sp-where" data-tip="${escapeHtml(row.host || row.ip || "")}">${escapeHtml(visitPlace(row))}</td>
        <td class="sp-ip">${escapeHtml(row.ip || "—")}</td>
        <td data-tip="${escapeHtml(row.ua || "")}">${escapeHtml(uaLabel(row.ua))}</td>
      </tr>`
    )
    .join("");
  return `<section class="sp-visits">
      <h3>Sign-ins · ${rows.length}</h3>
      <p>${blurb}</p>
      <div class="sp-visits-scroll">
        <table class="sp-visits-table">
          <thead><tr><th>When</th><th>Login</th><th>Where</th><th>IP</th><th>Browser</th></tr></thead>
          <tbody>${body}</tbody>
        </table>
      </div>
    </section>`;
}

function hoursKpiHtml(value, label, dir) {
  const on = dir ? state.hoursDir === dir : !state.hoursDir;
  const key = dir || "";
  return `<button type="button" class="kpi${on ? " on" : ""}" data-hours-dir="${escapeHtml(key)}" aria-pressed="${on ? "true" : "false"}"><b>${value}</b><span>${escapeHtml(label)}</span></button>`;
}

function reportProjectCount(block) {
  return (block?.rows || []).reduce((s, sec) => s + (sec.rows || []).length, 0);
}
function playtikaBankSnap(month = state.month) {
  // Client login gets a ready snapshot; studio rebuilds from meta + board hours.
  if (isClient() && state.db?.playtikaBank) {
    const snap = state.db.playtikaBank;
    if (!month || snap.month === month) return snap;
  }
  const bank = state.db?.meta?.playtikaBank || {};
  let orders = Array.isArray(bank.orders) ? bank.orders : [];
  if (!orders.length) {
    orders = [
      { id: "pb-carry", hours: 0, note: "", kind: "carry" },
      { id: "pb-order-400", hours: 400, note: "", kind: "order" },
    ];
  }
  const carry = roundHours(
    orders.filter((row) => String(row.kind || "") === "carry").reduce((s, row) => s + (Number(row.hours) || 0), 0)
  );
  const orderHours = roundHours(
    orders.filter((row) => String(row.kind || "") !== "carry").reduce((s, row) => s + (Number(row.hours) || 0), 0)
  );
  const ordered = roundHours(carry + orderHours);
  const allPt = (state.db?.tasks || []).filter((t) => isPlaytika(t));
  const used = roundHours(allPt.reduce((s, t) => s + hoursOf(t), 0));
  const usedMonth = roundHours(
    allPt.filter((t) => String(t.month || "") === String(month || "")).reduce((s, t) => s + hoursOf(t), 0)
  );
  const left = roundHours(ordered - used);
  const paidHours = roundHours(
    orders
      .filter((row) => String(row.kind || "") !== "carry" && row.paid)
      .reduce((s, row) => s + (Number(row.hours) || 0), 0)
  );
  const unpaidHours = roundHours(Math.max(0, orderHours - paidHours));
  const warnBelow = Number(bank.warnBelow);
  const warn = Number.isFinite(warnBelow) ? warnBelow : 40;
  const rate = isFinance() ? 35 : 0;
  return {
    orders,
    carry,
    orderHours,
    ordered,
    paidHours,
    unpaidHours,
    used,
    usedMonth,
    left,
    warnBelow: warn,
    low: left <= warn,
    month: month || "",
    rate,
    paidUsd: isFinance() ? roundHours(paidHours * 35) : undefined,
    unpaidUsd: isFinance() ? roundHours(unpaidHours * 35) : undefined,
  };
}

function canEditPlaytikaBank() {
  return isFinance();
}

function playtikaBankTile(opts) {
  const { key, label, value, edit, used } = opts;
  const low = key === "left" && opts.low ? " is-low" : "";
  const num = fmtReportNum(Number(value) || 0, 1);
  const raw = String(Number(value) || 0);
  // text + inputmode: number inputs keep a leading 0 and fight caret/select.
  const body = edit
    ? `<input class="pt-bank-tile-input" id="ptBank${escapeHtml(key[0].toUpperCase() + key.slice(1))}" type="text" inputmode="decimal" autocomplete="off" spellcheck="false" value="${escapeHtml(raw)}" aria-label="${escapeHtml(label)}" />`
    : `<b data-pt-bank="${escapeHtml(key)}">${num}</b>`;
  return `<div class="pt-bank-tile${edit ? " is-edit" : ""}${low}${used ? " is-used" : ""}" data-tile="${escapeHtml(key)}">
      <span class="pt-bank-tile-label">${escapeHtml(label)}</span>
      ${body}
    </div>`;
}

/**
 * Hour bank (Playtika prepaid): five tiles.
 * Carry + Orders = Total; Total − Used = Left.
 * DL edits Carry (leftover from old orders) and Orders (new client hours).
 * Used comes from board projects across months.
 */
function playtikaBankBlockHtml(bank) {
  if (!bank) return "";
  const edit = canEditPlaytikaBank();
  const carry = Number(bank.carry) || 0;
  const orderHours =
    bank.orderHours != null ? Number(bank.orderHours) || 0 : Math.max(0, roundHours((Number(bank.ordered) || 0) - carry));
  const total = roundHours(carry + orderHours);
  const used = Number(bank.used) || 0;
  // Prefer live equation — don't collapse real Left with `|| 0` (negatives are valid).
  const left = Number.isFinite(Number(bank.left)) ? Number(bank.left) : roundHours(total - used);
  const low = left <= (Number(bank.warnBelow) || 40) ? " is-low" : "";
  const warn = Number(bank.warnBelow) || 40;
  // No Save — type Carry/Orders like a calculator; Total/Left live, values autosave.
  const pct = total > 0 ? Math.max(0, Math.min(100, Math.round((used / total) * 100))) : 0;
  const ordersVal = edit
    ? `<input class="pt-bank-tile-input" id="ptBankOrders" type="text" inputmode="decimal" autocomplete="off" spellcheck="false" value="${escapeHtml(String(orderHours))}" aria-label="Orders" />`
    : `<b>${escapeHtml(String(orderHours))}</b>`;
  const carryVal = edit
    ? `<input class="pt-bank-tile-input" id="ptBankCarry" type="text" inputmode="decimal" autocomplete="off" spellcheck="false" value="${escapeHtml(String(carry))}" aria-label="Carry" />`
    : escapeHtml(String(carry));
  // FIX2 §6 Hours: one dark hero — Ordered · Used · Left (yellow) + meter + Carry small.
  return `<section class="pt-bank-block pt-bank-hero${low}${edit ? " is-edit" : ""}" data-used="${used}" data-warn="${warn}">
      <header class="pt-bank-head"><h3>Hour bank · ${escapeHtml(clientMeta("playtika").label)}</h3></header>
      <div class="pt-bank-hero-grid">
        <div class="pt-bank-stat"><span>Ordered</span>${ordersVal}</div>
        <div class="pt-bank-stat"><span>Used</span><b>${escapeHtml(String(used))}</b></div>
        <div class="pt-bank-stat is-left"><span>Left</span><b data-pt-bank="left">${escapeHtml(String(left))}</b></div>
      </div>
      <div class="pt-bank-meter" aria-hidden="true"><i style="width:${pct}%"></i></div>
      <div class="pt-bank-carry-line"><span>Carry</span> ${carryVal}</div>
      <span hidden data-pt-bank="total">${escapeHtml(String(total))}</span>
      <span hidden data-pt-bank="used">${escapeHtml(String(used))}</span>
    </section>`;
}

function playtikaHoursStripHtml(bank) {
  if (!bank) return "";
  const left = Number.isFinite(Number(bank.left)) ? Number(bank.left) : 0;
  const warn = Number(bank.warnBelow) || 40;
  const low = left <= warn ? " · order more" : "";
  const monthName = monthLabel(state.month).split(" ")[0] || "";
  return `<div class="hours-kpis fin-kpis pt-bank-strip">
      <div class="kpi is-hero"><span>${isPhone() ? "Left · Playtika bank" : "Left"}${low}</span><b data-pt-bank="left">${fmtReportNum(left, 1)}</b><small>order more below ${warn} h</small></div>
      <div class="kpi"><span>Carry</span><b>${fmtReportNum(Number(bank.carry) || 0, 1)}</b><small>from previous order</small></div>
      <div class="kpi"><span>Orders</span><b>${fmtReportNum(Number(bank.orderHours) || 0, 1)}</b><small>new credits</small></div>
      <div class="kpi"><span>Used</span><b data-pt-bank="used">${fmtReportNum(Number(bank.used) || 0, 1)}</b><small>all months</small></div>
      <div class="kpi"><span>This month</span><b>${fmtReportNum(Number(bank.usedMonth) || 0, 1)}</b><small>${escapeHtml(monthName)}</small></div>
    </div>`;
}

function playtikaBankOrderRows(bank) {
  const rows = Array.isArray(bank?.orders) ? bank.orders : [];
  if (rows.length) return rows;
  const carry = Number(bank?.carry) || 0;
  const orderHours =
    bank?.orderHours != null ? Number(bank.orderHours) || 0 : Math.max(0, roundHours((Number(bank?.ordered) || 0) - carry));
  return [
    { id: "pb-carry", hours: carry, note: "", kind: "carry" },
    ...(orderHours > 0 ? [{ id: "pb-order-1", hours: orderHours, note: "", kind: "order" }] : []),
  ];
}

function playtikaBankRowHtml(row, edit) {
  const kind = String(row.kind || "order") === "carry" ? "carry" : "order";
  const hours = Number(row.hours) || 0;
  const note = String(row.note || "");
  const idAttr = kind === "carry" ? ` id="ptBankCarry"` : "";
  const hoursField = edit
    ? `<input class="pt-bank-tile-input pt-bank-hours" type="text" inputmode="decimal" autocomplete="off" spellcheck="false" value="${escapeHtml(String(hours))}" aria-label="${kind === "carry" ? "Carry" : "Order"} hours"${idAttr} />`
    : `<b>${escapeHtml(String(hours))}</b>`;
  const noteField = edit
    ? `<input class="pt-bank-note" type="text" value="${escapeHtml(note)}" placeholder="${kind === "carry" ? "Carry left from previous order — set when known" : "PO · note"}" aria-label="Note" />`
    : `<span class="pt-bank-note-read">${escapeHtml(note || "—")}</span>`;
  const kindField = edit
    ? `<select class="pt-bank-kind" aria-label="Credit kind"${kind === "carry" ? " disabled" : ""}>
        <option value="carry"${kind === "carry" ? " selected" : ""}>Carry</option>
        <option value="order"${kind === "order" ? " selected" : ""}>Order</option>
      </select>`
    : `<span>${kind === "carry" ? "Carry" : "Order"}</span>`;
  const drop =
    edit && kind !== "carry"
      ? `<button type="button" class="pt-bank-drop" aria-label="Remove credit">×</button>`
      : `<span class="pt-bank-drop-spacer" aria-hidden="true"></span>`;
  return `<div class="pt-bank-credit" data-bank-row data-id="${escapeHtml(row.id || "")}" data-kind="${kind}" data-at="${escapeHtml(row.at || "")}" data-invoice="${escapeHtml(row.invoice || "")}" data-paid="${row.paid ? "1" : ""}" data-paid-at="${escapeHtml(row.paidAt || "")}">
      ${hoursField}
      ${noteField}
      ${kindField}
      ${drop}
    </div>`;
}

function playtikaBankEditHtml(bank) {
  if (!bank) return "";
  const edit = canEditPlaytikaBank();
  const used = Number(bank.used) || 0;
  const warn = Number(bank.warnBelow) || 40;
  const rows = playtikaBankOrderRows(bank);
  const carry = rows.filter((row) => String(row.kind || "") === "carry").reduce((s, row) => s + (Number(row.hours) || 0), 0);
  const orderHours = rows.filter((row) => String(row.kind || "") !== "carry").reduce((s, row) => s + (Number(row.hours) || 0), 0);
  return `<section class="pt-bank-block pt-bank-edit${edit ? " is-edit" : ""}" data-used="${used}" data-warn="${warn}">
      <header class="pt-bank-head"><h3>Hour bank</h3><span>DL only · edit</span></header>
      <div class="pt-bank-credits">${rows.map((row) => playtikaBankRowHtml(row, edit)).join("")}</div>
      ${
        edit
          ? `<div class="pt-bank-edit-foot">
              <button type="button" class="pt-bank-add">+ Add credit</button>
              <label class="pt-bank-warn">Warn below <input id="ptBankWarn" type="text" inputmode="decimal" value="${escapeHtml(String(warn))}" aria-label="Warn below hours" /> h</label>
              <button type="button" class="btn primary" id="ptBankSave">Save bank</button>
            </div>`
          : ""
      }
      <p class="pt-bank-rule">Carry = leftover from the previous Playtika order (cannot delete). New invoices credit Ordered. Board task hours debit Used. Left = Ordered − Used (all months).</p>
      <input type="hidden" id="ptBankOrders" value="${escapeHtml(String(roundHours(orderHours)))}" />
      <span hidden data-pt-bank="total">${escapeHtml(String(roundHours(carry + orderHours)))}</span>
      <span hidden data-pt-bank="left">${escapeHtml(String(Number(bank.left) || 0))}</span>
      <span hidden data-pt-bank="used">${escapeHtml(String(used))}</span>
    </section>`;
}

function playtikaBankKpisHtml(bank) {
  return playtikaBankBlockHtml(bank);
}

/** Prefer Hours board block; pipeline panel only when it actually has the form. */
function playtikaBankBlockEl() {
  const onBoard = $("board")?.querySelector(".pt-bank-block");
  if (onBoard?.querySelector(".pt-bank-tile-input, [data-pt-bank]")) return onBoard;
  const panel = $("ptBankPanel");
  if (panel && !panel.hidden) {
    const onPanel = panel.querySelector(".pt-bank-block");
    if (onPanel) return onPanel;
  }
  return onBoard || null;
}

function playtikaBankEditBox() {
  const block = playtikaBankBlockEl();
  if (!block) return null;
  return block.querySelector(".pt-bank-edit") || (block.classList.contains("pt-bank-edit") ? block : block);
}

function parseBankHoursInput(raw) {
  const s = String(raw ?? "").trim().replace(",", ".");
  if (s === "" || s === "." || s === "-") return null; // still typing
  const n = Number(s);
  if (!Number.isFinite(n) || n < 0) return null;
  return roundHours(n);
}

function readPlaytikaBankHours() {
  // Must read from the visible Hours bank — NOT empty #ptBankPanel.
  const root = playtikaBankBlockEl() || $("board");
  const creditRows = root?.querySelectorAll("[data-bank-row]");
  if (creditRows && creditRows.length) {
    let carrySum = 0;
    let orderSum = 0;
    let ready = true;
    creditRows.forEach((row) => {
      const parsed = parseBankHoursInput(row.querySelector(".pt-bank-hours")?.value);
      if (parsed == null) ready = false;
      const hours = parsed == null ? 0 : parsed;
      const kind = row.querySelector(".pt-bank-kind")?.value || row.dataset.kind || "order";
      if (kind === "carry") carrySum += hours;
      else orderSum += hours;
    });
    return { carry: roundHours(carrySum), orders: roundHours(orderSum), ready };
  }
  const carryRaw = root?.querySelector("#ptBankCarry")?.value;
  const ordersRaw = root?.querySelector("#ptBankOrders")?.value;
  const carry = parseBankHoursInput(carryRaw);
  const orders = parseBankHoursInput(ordersRaw);
  // Empty-while-typing → treat as 0 only for live Total/Left math.
  return {
    carry: carry == null ? 0 : carry,
    orders: orders == null ? 0 : orders,
    ready: carry != null && orders != null,
  };
}

function refreshPlaytikaBankTiles() {
  const root = playtikaBankBlockEl();
  if (!root) return;
  const { carry, orders } = readPlaytikaBankHours();
  const total = roundHours(carry + orders);
  const used = roundHours(Number(root.dataset.used) || 0);
  const warn = Number(root.dataset.warn) || 40;
  const left = roundHours(total - used);
  const set = (key, n) => {
    const el = root.querySelector(`[data-pt-bank="${key}"]`);
    if (el) el.textContent = fmtReportNum(n, 1);
  };
  set("total", total);
  set("left", left);
  root.classList.toggle("is-low", left <= warn);
  root.querySelector('[data-tile="left"]')?.classList.toggle("is-low", left <= warn);
}

function normalizeBankHoursInput(input) {
  if (!input) return;
  const n = parseBankHoursInput(input.value);
  input.value = String(n == null ? 0 : n);
}

function readPlaytikaBankOrders() {
  const root = playtikaBankBlockEl();
  const creditRows = root?.querySelectorAll("[data-bank-row]");
  if (creditRows && creditRows.length) {
    return [...creditRows].map((row, i) => {
      const kind = row.querySelector(".pt-bank-kind")?.value || row.dataset.kind || "order";
      const hours = parseBankHoursInput(row.querySelector(".pt-bank-hours")?.value);
      return {
        id: row.dataset.id || (kind === "carry" ? "pb-carry" : `pb-${i + 1}`),
        at: row.dataset.at || new Date().toISOString(),
        hours: hours == null ? 0 : hours,
        note: String(row.querySelector(".pt-bank-note")?.value || "").trim(),
        kind: kind === "carry" ? "carry" : "order",
        invoice: row.dataset.invoice || "",
        paid: row.dataset.paid === "1",
        paidAt: row.dataset.paidAt || "",
      };
    });
  }
  const snapOrders = playtikaBankSnap().orders || [];
  const prevCarry = snapOrders.find((o) => o.kind === "carry") || {};
  const prevOrders = snapOrders.filter((o) => o.kind !== "carry");
  const { carry, orders } = readPlaytikaBankHours();
  // One Orders number = client new hours pool (multi-month). Keep first order meta.
  const head = prevOrders[0] || {};
  const orderRow = {
    id: head.id || "pb-1",
    at: head.at || new Date().toISOString(),
    hours: orders,
    note: String(head.note || "").trim(),
    kind: "order",
    invoice: head.invoice || "",
    paid: Boolean(head.paid),
    paidAt: head.paidAt || "",
  };
  return [
    {
      id: prevCarry.id || "pb-carry",
      at: prevCarry.at || new Date().toISOString(),
      hours: carry,
      note: "",
      kind: "carry",
      invoice: "",
      paid: false,
      paidAt: "",
    },
    ...(orders > 0 ? [orderRow] : []),
  ];
}

let ptBankSaveSeq = 0;

async function savePlaytikaBankQuiet() {
  if (!canEditPlaytikaBank()) return;
  const root = playtikaBankBlockEl();
  if (!root) return;
  // Never save mid-keystroke / empty field — wait until both cells parse.
  const live = readPlaytikaBankHours();
  if (!live.ready) return;
  const warnParsed = parseBankHoursInput(root.querySelector("#ptBankWarn")?.value);
  const warnBelow = warnParsed == null ? Number(root.dataset.warn) || 40 : warnParsed;
  root.dataset.warn = String(warnBelow);
  const orders = readPlaytikaBankOrders();
  const seq = ++ptBankSaveSeq;
  const out = await api("/api/playtika/bank", {
    role: me().role,
    month: state.month,
    orders,
    warnBelow: Number.isFinite(warnBelow) ? warnBelow : 40,
  });
  if (seq !== ptBankSaveSeq) return;
  if (out.error) {
    toast(out.error);
    return;
  }
  // Patch state only — do not re-render (would wipe the inputs / steal focus).
  if (out.state) state.db = out.state;
  else if (out.playtikaBank && state.db?.meta) {
    state.db.meta.playtikaBank = {
      orders: out.playtikaBank.orders,
      warnBelow: out.playtikaBank.warnBelow,
    };
  }
}

function bindPlaytikaBankEdit() {
  const box = playtikaBankEditBox();
  if (!box || box.dataset.bound) return;
  box.dataset.bound = "1";
  box.querySelectorAll(".pt-bank-tile-input").forEach((input) => {
    // Live calculator only while typing; persist on blur.
    input.addEventListener("input", refreshPlaytikaBankTiles);
    input.addEventListener("focus", () => {
      // Defer select so the click caret does not land after a leading 0.
      requestAnimationFrame(() => {
        try {
          input.select();
        } catch {
          /* ignore */
        }
      });
    });
    input.addEventListener("mouseup", (e) => {
      // Keep focus-select from being cleared by mouseup (avoids typing 0400 after 0).
      e.preventDefault();
    });
    input.addEventListener("blur", () => {
      normalizeBankHoursInput(input);
      refreshPlaytikaBankTiles();
      savePlaytikaBankQuiet().catch(() => toast("Could not save hour bank"));
    });
    input.addEventListener("keydown", (e) => {
      if (e.key === "Enter") {
        e.preventDefault();
        input.blur();
      }
    });
  });
  bindPlaytikaBankInputs(box);
  box.addEventListener("click", (e) => {
    const tile = e.target.closest(".pt-bank-tile.is-edit");
    if (tile && !e.target.closest("input")) tile.querySelector("input")?.focus();
    if (e.target.closest(".pt-bank-add")) {
      const list = box.querySelector(".pt-bank-credits");
      if (!list) return;
      list.insertAdjacentHTML(
        "beforeend",
        playtikaBankRowHtml({ id: `pb-${Date.now()}`, hours: 0, note: "", kind: "order" }, true)
      );
      bindPlaytikaBankInputs(box);
      refreshPlaytikaBankTiles();
      return;
    }
    const drop = e.target.closest(".pt-bank-drop");
    if (drop) {
      const row = drop.closest("[data-bank-row]");
      if (row && row.dataset.kind !== "carry") {
        row.remove();
        refreshPlaytikaBankTiles();
        savePlaytikaBankQuiet().catch(() => toast("Could not save hour bank"));
      }
      return;
    }
    if (e.target.closest("#ptBankSave")) {
      savePlaytikaBankQuiet().catch(() => toast("Could not save hour bank"));
    }
  });
}

function bindPlaytikaBankInputs(box) {
  box.querySelectorAll(".pt-bank-tile-input, .pt-bank-note, .pt-bank-kind, #ptBankWarn").forEach((input) => {
    if (input.dataset.boundBank === "1") return;
    input.dataset.boundBank = "1";
    input.addEventListener("input", refreshPlaytikaBankTiles);
    input.addEventListener("change", () => {
      refreshPlaytikaBankTiles();
      savePlaytikaBankQuiet().catch(() => toast("Could not save hour bank"));
    });
    if (input.matches("input")) {
      input.addEventListener("blur", () => {
        if (input.classList.contains("pt-bank-hours") || input.id === "ptBankWarn") normalizeBankHoursInput(input);
        refreshPlaytikaBankTiles();
        savePlaytikaBankQuiet().catch(() => toast("Could not save hour bank"));
      });
    }
  });
}

function clientBankHtml(bank) {
  if (!bank) return "";
  const num = (v) => fmtReportNum(Number(v) || 0, 1);
  const left = Number(bank.left) || 0;
  const warn = Number(bank.warnBelow) || 40;
  const mon = monthLabel(state.month).split(" ")[0] || "";
  const cell = (label, value, note, cls = "") =>
    `<div${cls ? ` class="${cls}"` : ""}><span>${escapeHtml(label)}</span><b>${value}</b><small>${escapeHtml(note)}</small></div>`;
  const low = left <= warn;
  return `<div class="door-bank">
    <div class="is-hero${low ? " is-low" : ""}"><span>Left${low ? "<em> · order more</em>" : ""}</span><b>${num(left)} h</b><small>order more below ${warn} h</small></div>
    ${cell("Carry", num(bank.carry), "previous order")}
    ${cell("Orders", num(bank.orderHours), "new credits")}
    ${cell("Paid", num(bank.paidHours), "paid hours")}
    ${cell("Used", num(bank.used), "all months")}
    ${cell("This month", num(bank.usedMonth), mon)}
  </div>`;
}

function renderClientReport() {
  if (isPhone() && isFinance() && !isClient()) {
    renderPhoneHours();
    return;
  }
  if (isFinance() && !isClient() && state.hoursClient === "all") {
    $("board").innerHTML = hoursPageChrome({
      body: `${hoursSummaryStripHtml()}${hoursAllBodyHtml()}`,
      actions: `<button type="button" class="btn" id="btnHoursXlsx">Download Excel</button>`,
    });
    bindHoursClientSwitch();
    bindHoursDownload();
    const hoursPage = $("board")?.querySelector(".hours-page");
    const savedHoursW = savedHoursNameWidthOrZero();
    if (hoursPage && savedHoursW) {
      hoursPage.classList.add("has-name-width");
      hoursPage.style.setProperty("--sp-name-width", `${savedHoursW}px`);
    }
    bindHoursNameSplitters(hoursPage);
    return;
  }
  // Hours = projects + hours for client invoice / bank check. Not a second Money calculator.
  // SuperPlay / Slotomania clients see names only. Playtika sees hours + prepaid bank.
  const ptClient = isClient() && activeClientId() === "playtika";
  const hideHours = isClient() && !ptClient;
  const bank = activeClientId() === "playtika" ? playtikaBankSnap() : null;
  const all = monthTasks({ all: true });
  const doneCount = all.filter((t) => isDoneKpiStatus(t)).length;
  // DL Hours still drops Done when the month has none. The client door keeps Done selected so an empty Done list can show.
  if (isClient() && !isClientDoor() && state.hoursDone && !doneCount) state.hoursDone = false;
  const scoped = isClient() && state.hoursDone ? all.filter((t) => isDoneKpiStatus(t)) : all;
  const q = isClientDoor() ? searchQuery() : "";
  // Client doors keep the LIVE search. DL Hours stays the full month list.
  const tasks = reportSortedTasks(
    q ? scoped.filter((t) => String(t.name || "").toLowerCase().includes(q)) : scoped,
  );
  const year = String(state.month || "").slice(0, 4) || "2026";
  const hoursDownload = `<button type="button" class="btn" id="btnHoursXlsx">Download Excel</button>`;
  const wrapDlHours = (inner, chrome = {}) => {
    if (!(isFinance() && !isClient())) return inner;
    const strip =
      activeClientId() === "playtika" ? playtikaHoursStripHtml(playtikaBankSnap()) : hoursClientStripHtml();
    return hoursPageChrome({
      body: `${strip}${inner}`,
      actions: chrome.actions || "",
    });
  };
  const clientDoorChrome = (body) => {
    const mgxN = all.filter((t) => directionOf(t) === "mgx").length;
    const playN = all.filter((t) => directionOf(t) === "playables").length;
    const both = Boolean(mgxN && playN);
    const segBtn = (label, count, on, attr) =>
      `<button type="button" class="${on ? "on" : ""}" ${attr} aria-pressed="${on ? "true" : "false"}">${label}<i>${count}</i></button>`;
    // One direction: its name stands for the whole list. "All" appears only when there are two.
    const allLabel = both ? "All" : mgxN ? "MGX" : playN ? "Playable" : "All";
    const seg = [
      segBtn(allLabel, all.length, !state.hoursDone && !(both && state.hoursDir), `data-hours-all="1"`),
      both ? segBtn("MGX", mgxN, !state.hoursDone && state.hoursDir === "mgx", `data-door-dir="mgx"`) : "",
      both ? segBtn("Playable", playN, !state.hoursDone && state.hoursDir === "playables", `data-door-dir="playables"`) : "",
      segBtn("Done", doneCount, Boolean(state.hoursDone), `data-door-done="1"`),
    ].join("");
    return `<section class="door client-door">
      <div class="door-in">
        ${clientBankHtml(bank)}
        <div class="client-door-toolbar">
          <div class="door-seg" role="group" aria-label="Filter projects">${seg}</div>
          <div class="client-door-spacer" aria-hidden="true"></div>
          <label class="door-search">
            <svg class="door-search-ico" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="M16.5 16.5L21 21"/></svg>
            <input class="search" placeholder="Search project" aria-label="Search project" />
            <button type="button" class="search-clear" ${searchQuery() ? "" : "hidden"} aria-label="Clear search">×</button>
          </label>
          <div class="sp-download">${hoursDownload}</div>
        </div>
        ${body}
      </div>
    </section>`;
  };
  if (!all.length) {
    const emptyMonth = emptyStateHtml(`No projects in ${monthLabel(state.month)}.`, "");
    $("board").innerHTML = isClientDoor()
      ? clientDoorChrome(emptyMonth)
      : wrapDlHours(
      `
      ${bank ? (isFinance() && !isClient() ? playtikaBankEditHtml(bank) : isClient() ? playtikaHoursStripHtml(bank) : playtikaBankBlockHtml(bank)) : ""}
      ${emptyMonth}`,
      { actions: hoursDownload }
    );
    if (isFinance() && !isClient()) {
      bindHoursClientSwitch();
    }
    bindHoursDownload();
    if (isClientDoor()) {
      bindClientDoorChrome();
      startHoursStamp();
    }
    if (canEditPlaytikaBank() && bank) bindPlaytikaBankEdit();
    return;
  }
  if (!tasks.length) {
    const emptyList = emptyStateHtml(state.hoursDone ? "No Done or Closed projects." : "No projects match.", "");
    $("board").innerHTML = isClientDoor()
      ? clientDoorChrome(emptyList)
      : wrapDlHours(
      `
      ${bank ? (isFinance() && !isClient() ? playtikaBankEditHtml(bank) : isClient() ? playtikaHoursStripHtml(bank) : playtikaBankBlockHtml(bank)) : ""}
      ${emptyList}`,
      { actions: hoursDownload }
    );
    if (isFinance() && !isClient()) {
      bindHoursClientSwitch();
    }
    bindHoursDownload();
    if (isClientDoor()) {
      bindClientDoorChrome();
      startHoursStamp();
    }
    if (canEditPlaytikaBank() && bank) bindPlaytikaBankEdit();
    return;
  }
  const sections = reportSections(tasks);
  const mgx = reportDirBlock(sections, "mgx");
  const play = reportDirBlock(sections, "playables");
  if (state.hoursDir === "mgx" && !mgx.rows.length) state.hoursDir = null;
  if (state.hoursDir === "playables" && !play.rows.length) state.hoursDir = null;
  const showMgx = (!state.hoursDir || state.hoursDir === "mgx") && mgx.rows.length;
  const showPlay = (!state.hoursDir || state.hoursDir === "playables") && play.rows.length;
  const totalProjects = sections.reduce((s, sec) => s + sec.rows.length, 0);
  const mgxCount = reportProjectCount(mgx);
  const playCount = reportProjectCount(play);
  // Playtika / Slotomania bill hours, not shifts — drop the Shifts column there.
  const hideShifts =
    !hideHours && (activeClientId() === "playtika" || activeClientId() === "slotomania");
  const dlHours = isFinance() && !isClient();
  const hoursProjectName = (t) => (dlHours ? (isPhone() ? phoneListNameHtml(t) : listNameHtml(t)) : escapeHtml(t.name));
  const hoursProjectLabel = dlHours ? "Project" : `${year} project`;
  const sectionHtml = (sec) => {
    const rows = sec.rows
      .map((t) =>
        hideHours
          ? `<tr class="sp-row${isClosedTask(t) ? " is-closed" : ""}">
            <td class="sp-name">${escapeHtml(t.name)}</td>
            <td class="sp-st">${statusChip(t)}</td>
          </tr>`
          : hideShifts
            ? `<tr class="sp-row${isClosedTask(t) ? " is-closed" : ""}">
            <td class="sp-name" data-tip="${escapeHtml(t.name)}">${hoursProjectName(t)}</td>
            <td class="sp-st">${statusChip(t)}</td>
            <td class="sp-num sp-hours" data-tip="${escapeHtml(lengthHoursHint(t))}">${fmtHour(hoursOf(t))}${
                lengthHoursEntries(t).length
                  ? `<div class="sp-length-hint">${escapeHtml(lengthHoursHint(t))}</div>`
                  : ""
              }</td>
            <td class="sp-num"></td>
          </tr>`
            : `<tr class="sp-row${isClosedTask(t) ? " is-closed" : ""}">
            <td class="sp-name" data-tip="${escapeHtml(t.name)}">${hoursProjectName(t)}</td>
            <td class="sp-st">${statusChip(t)}</td>
            <td class="sp-num sp-shifts">${fmtReportNum(t.shifts, 3)}</td>
            <td class="sp-num sp-hours">${fmtHour(hoursOf(t))}</td>
            <td class="sp-num"></td>
          </tr>`
      )
      .join("");
    return hideHours
      ? `<tr class="sp-sec">
          <th class="sp-name">${escapeHtml(sec.label)}</th>
          <th class="sp-st sp-sec-sum">${sec.rows.length}</th>
        </tr>${rows}`
      : hideShifts
        ? `<tr class="sp-sec">
          <th class="sp-name">${escapeHtml(sec.label)}</th>
          <th class="sp-st"></th>
          <th class="sp-num"></th>
          <th class="sp-num sp-sec-sum">${fmtHour(sec.hours)}</th>
        </tr>${rows}`
        : `<tr class="sp-sec">
          <th class="sp-name">${escapeHtml(sec.label)}</th>
          <th class="sp-st"></th>
          <th class="sp-num"></th>
          <th class="sp-num"></th>
          <th class="sp-num sp-sec-sum">${fmtHour(sec.hours)}</th>
        </tr>${rows}`;
  };
  const dirTotalRow = (label, block) =>
    hideHours
      ? `<tr class="sp-dir-total">
            <td class="sp-name">${escapeHtml(label.replace(/ TOTAL$/i, " total"))}</td>
            <td class="sp-st sp-hours">${reportProjectCount(block)}</td>
          </tr>`
      : hideShifts
        ? `<tr class="sp-dir-total">
            <td class="sp-name">${escapeHtml(label.replace(/ TOTAL$/i, " total"))}</td>
            <td class="sp-st"></td>
            <td class="sp-num sp-hours">${fmtHour(block.hours)}</td>
            <td class="sp-num sp-hours">${fmtHour(block.hours)}</td>
          </tr>`
        : `<tr class="sp-dir-total">
            <td class="sp-name">${escapeHtml(label.replace(/ TOTAL$/i, " total"))}</td>
            <td class="sp-st"></td>
            <td class="sp-num sp-shifts">${fmtReportNum(block.shifts, 1)}</td>
            <td class="sp-num sp-hours">${fmtHour(block.hours)}</td>
            <td class="sp-num sp-hours">${fmtHour(block.hours)}</td>
          </tr>`;
  // One Hours table construct for every client — only the numeric columns change:
  // client view (name+status) · Playtika/Slotomania (hours, no shifts) · SuperPlay (shifts+hours).
  const hoursCols = hideHours
    ? [
        { sort: "name", label: `${year} project`, cls: "sp-name", col: "sp-col-name" },
        { sort: "status", label: "Status", cls: "sp-st", col: "sp-col-st" },
      ]
    : hideShifts
      ? [
        { sort: "name", label: hoursProjectLabel, cls: "sp-name", col: "sp-col-name" },
        { sort: "status", label: "Status", cls: "sp-st", col: "sp-col-st" },
        { sort: "hours", label: "Hours", cls: "sp-num", col: "sp-col-num" },
          { sort: "", label: "", cls: "sp-num sp-sum-h", col: "sp-col-num" },
        ]
      : [
        { sort: "name", label: hoursProjectLabel, cls: "sp-name", col: "sp-col-name" },
        { sort: "status", label: "Status", cls: "sp-st", col: "sp-col-st" },
        { sort: "shifts", label: "Shifts", cls: "sp-num", col: "sp-col-num" },
          { sort: "hours", label: "Hours", cls: "sp-num", col: "sp-col-num" },
          { sort: "", label: "", cls: "sp-num sp-sum-h", col: "sp-col-num" },
        ];
  const sheetHtml = (kind, label, block) => {
    const cols = hoursCols.map((c) => `<col class="${escapeHtml(c.col)}" />`).join("");
    const heads = hoursCols
      .map((c) =>
        c.sort
          ? reportSortTh(c.sort, c.label, c.cls)
          : `<th class="${escapeHtml(c.cls)}"></th>`
      )
      .join("");
    return `<div class="sp-sheet sp-sheet-${kind}">
        <div class="sp-scroll">
          <table class="sp-table">
            <colgroup>${cols}</colgroup>
            <thead><tr>${heads}</tr></thead>
            <tbody>
              ${block.rows.map(sectionHtml).join("")}
              ${dirTotalRow(label, block)}
            </tbody>
          </table>
        </div>
        <span class="sp-col-splitter" data-tip="Drag to resize · double-click to fit longest name" role="separator" aria-orientation="vertical"></span>
      </div>`;
  };
  const doorSectionHtml = (sec) => {
    const rows = sec.rows
      .map(
        (t) =>
          `<div class="door-row" role="listitem"><b>${escapeHtml(t.name)}</b>${statusChip(t)}</div>`,
      )
      .join("");
    return `<div class="door-grp"><span>${escapeHtml(sec.label)}</span><span>${sec.rows.length}</span></div>${rows}`;
  };
  // DL Hours SuperPlay / Slotomania keep the previous name · status list.
  const doorListHtml = () => {
    const parts = [`<div class="door-head"><span>${escapeHtml(year)} project name</span><span>Status</span></div>`];
    let totN = 0;
    for (const sec of sections) {
      if (state.hoursDir === "mgx" && String(sec.dir || sec.direction || "").toLowerCase() === "playables") continue;
      if (state.hoursDir === "playables" && String(sec.dir || sec.direction || "").toLowerCase() === "mgx") continue;
      totN += sec.rows.length;
      parts.push(doorSectionHtml(sec));
    }
    const totLabel =
      state.hoursDir === "mgx" ? "MGX total" : state.hoursDir === "playables" ? "Playable total" : "Total";
    parts.push(`<div class="door-tot"><span>${escapeHtml(totLabel)}</span><span>${totN}</span></div>`);
    return `<div class="door-list" role="list">${parts.join("")}</div>`;
  };
  const clientDoor = isClientDoor();
  const doorHours = ptClient && clientDoor;
  const plural = (n) => `${n} project${n === 1 ? "" : "s"}`;
  const doorSort = reportSortState();
  const doorTh = (key, label, cls) => {
    const on = doorSort.key === key;
    const aria = on ? (doorSort.dir === "desc" ? "descending" : "ascending") : "none";
    const mark = on ? (doorSort.dir === "desc" ? " ↓" : " ↑") : "";
    return `<th scope="col" class="${cls}" data-report-sort="${key}" aria-sort="${aria}" data-tip="Sort by ${escapeHtml(label)}">${escapeHtml(label)}${mark}</th>`;
  };
  const doorNumTd = (value, hint = "") =>
    doorHours ? `<td class="cell-num"${hint ? ` data-tip="${escapeHtml(hint)}"` : ""}>${fmtReportNum(value, 1)}</td>` : "";
  const clientDoorSectionHtml = (sec) =>
    `<tr class="d-grp"><th scope="row">${escapeHtml(sec.label)}</th><td>${sec.rows.length}</td>${doorNumTd(sec.hours)}</tr>` +
    sec.rows
      .map(
        (t) =>
          `<tr class="d-row"><th scope="row">${escapeHtml(t.name)}</th><td class="cell-st">${statusChip(t)}</td>${doorNumTd(hoursOf(t), lengthHoursHint(t))}</tr>`,
      )
      .join("");
  const clientDoorListHtml = () => {
    const shown = sections.filter((sec) => !state.hoursDir || !sec.dir || sec.dir === state.hoursDir);
    const n = shown.reduce((s, sec) => s + sec.rows.length, 0);
    const h = shown.reduce((s, sec) => s + (Number(sec.hours) || 0), 0);
    const dirs = new Set(shown.map((sec) => sec.dir));
    const totLabel = dirs.size > 1 ? "Total" : dirs.has("mgx") ? "MGX total" : "Playable total";
    return `<table class="door-table">
    <thead><tr>${doorTh("name", `${year} project name`, "c-name")}${doorTh("status", "Status", "c-st")}${doorHours ? doorTh("hours", "Hours", "c-num") : ""}</tr></thead>
    <tbody>${shown.map(clientDoorSectionHtml).join("")}</tbody>
    <tfoot><tr class="d-tot"><td>${totLabel}</td><td>${n}</td>${doorNumTd(h)}</tr></tfoot>
  </table>`;
  };
  const sheets = clientDoor
    ? clientDoorListHtml()
    : hideHours && isClient()
      ? doorListHtml()
      : [
        showMgx ? sheetHtml("mgx", "MGX total", mgx) : "",
        showPlay ? sheetHtml("play", "Playable total", play) : "",
      ]
        .filter(Boolean)
        .join("");
  const dirKpis = isClient()
    ? `${mgx.rows.length && play.rows.length ? `${hoursKpiHtml("", "MGX", "mgx")}${hoursKpiHtml("", "Playables", "playables")}` : ""}`
    : hideHours
      ? `${mgx.rows.length ? hoursKpiHtml(mgxCount, "MGX", "mgx") : ""}
        ${play.rows.length ? hoursKpiHtml(playCount, "Playables", "playables") : ""}`
      : `${mgx.rows.length ? hoursKpiHtml(`${fmtReportNum(mgx.hours, 1)} h`, "MGX", "mgx") : ""}
        ${play.rows.length ? hoursKpiHtml(`${fmtReportNum(play.hours, 1)} h`, "Playable", "playables") : ""}`;
  const clientAllKpi = isClient()
    ? `<button type="button" class="kpi${!state.hoursDone && !state.hoursDir ? " on" : ""}" data-hours-all="1" aria-pressed="${!state.hoursDone && !state.hoursDir ? "true" : "false"}"><span>All · ${all.length}</span></button>`
    : "";
  const clientDoneKpi = isClient()
    ? `<button type="button" class="kpi${state.hoursDone ? " on" : ""}" id="kpiClientDone" aria-pressed="${state.hoursDone ? "true" : "false"}"><span>Done · ${doneCount}</span></button>`
    : "";
  // Client Playtika sees the hour-bank strip; DL Hours keeps the editor.
  const bankBlock = bank
    ? isFinance() && !isClient()
      ? playtikaBankEditHtml(bank)
      : isClient()
        ? playtikaHoursStripHtml(bank)
        : playtikaBankBlockHtml(bank)
    : "";
  const topKpis = isClient()
    ? `${dirKpis}${clientAllKpi}${clientDoneKpi}`
    : hideHours
      ? `${dirKpis}${clientDoneKpi}`
      : `${hoursKpiHtml(totalProjects, totalProjects === 1 ? "project" : "projects")}${dirKpis}`;
  const nameW = savedHoursNameWidth();
  const hoursSized = savedHoursNameWidthOrZero() ? " has-name-width" : "";
  const hoursModeClass = hideHours ? "is-projects" : hideShifts ? "is-no-shifts" : "is-with-shifts";
  const clientStatusNote = "";
  const reportBody = `
    <section class="sp-report ${hoursModeClass}${hoursSized}${bank ? " has-pt-bank" : ""}" style="--sp-name-width:${nameW}px">
      ${isFinance() && !isClient() ? "" : bankBlock}
      <div class="sp-blocks">${sheets}</div>
      ${isFinance() && !isClient() ? bankBlock : ""}
      ${clientStatusNote}
    </section>`;
  $("board").innerHTML =
    isFinance() && !isClient()
      ? wrapDlHours(reportBody, { actions: hoursDownload })
      : clientDoor
        ? clientDoorChrome(`${sheets}${clientStatusNote.replace("client-status-note", "door-legend client-status-note")}`)
      : hideHours && isClient()
        ? `<section class="door client-door">
      <div class="door-in">
        <div class="door-bar client-door-toolbar">
          <div class="sp-kpis">${topKpis}</div>
          <div class="client-door-spacer" aria-hidden="true"></div>
          <div class="sp-download">${hoursDownload}</div>
        </div>
        ${bankBlock}
        ${sheets}
        ${clientStatusNote.replace("client-status-note", "door-legend client-status-note")}
      </div>
    </section>`
      : `<section class="sp-report ${hoursModeClass}${bank ? " has-pt-bank" : ""}" style="--sp-name-width:${nameW}px">
      <div class="client-door-toolbar">
        <div class="sp-kpis">${topKpis}</div>
        <div class="client-door-spacer" aria-hidden="true"></div>
        <div class="sp-download">${hoursDownload}</div>
      </div>
      ${bankBlock}
      <div class="sp-blocks">${sheets}</div>
      ${clientStatusNote}
    </section>`;
  if (isFinance() && !isClient()) {
    bindHoursClientSwitch();
  }
  $("board").querySelectorAll("[data-hours-dir]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const next = btn.dataset.hoursDir || "";
      state.hoursDir = !next || state.hoursDir === next ? null : next;
      render();
    });
  });
  $("board").querySelectorAll("[data-report-sort]").forEach((th) => {
    th.addEventListener("click", (e) => {
      if (e.target.closest(".sp-col-splitter")) return;
      const report = $("board")?.querySelector(".sp-report");
      if (report?.dataset.hoursSplitDrag === "1") {
        delete report.dataset.hoursSplitDrag;
        return;
      }
      setReportSort(th.dataset.reportSort);
      render();
    });
  });
  $("kpiClientDone")?.addEventListener("click", () => {
    state.hoursDone = !state.hoursDone;
    render();
  });
  if (!clientDoor) {
    $("board").querySelector("[data-hours-all]")?.addEventListener("click", () => {
      state.hoursDone = false;
      state.hoursDir = null;
      render();
    });
  }
  bindHoursNameSplitters($("board")?.querySelector(".sp-report"));
  bindHoursDownload();
  if (clientDoor) {
    bindClientDoorChrome();
    startHoursStamp();
  }
  if (canEditPlaytikaBank() && bank) bindPlaytikaBankEdit();
}

function bindClientDoorChrome() {
  const root = $("board");
  const box = root?.querySelector(".door-search .search");
  const clear = root?.querySelector(".door-search .search-clear");
  if (box) {
    box.value = state.search || "";
    box.addEventListener("input", () => {
      state.search = box.value;
      state.searchFocus = true;
      state.searchCaret = box.selectionStart;
      render();
    });
    if (state.searchFocus) {
      const pos = typeof state.searchCaret === "number" ? state.searchCaret : box.value.length;
      box.focus();
      try {
        box.setSelectionRange(pos, pos);
      } catch {
        /* ignore */
      }
      state.searchFocus = false;
    }
  }
  clear?.addEventListener("click", () => {
    state.search = "";
    state.searchFocus = false;
    state.searchCaret = 0;
    render();
  });
  root?.querySelector("[data-hours-all]")?.addEventListener("click", () => {
    state.hoursDone = false;
    state.hoursDir = null;
    render();
  });
  root?.querySelectorAll("[data-door-dir]").forEach((btn) =>
    btn.addEventListener("click", () => {
      state.hoursDone = false;
      state.hoursDir = btn.dataset.doorDir;
      render();
    }),
  );
  root?.querySelector("[data-door-done]")?.addEventListener("click", () => {
    state.hoursDone = true;
    state.hoursDir = null;
    render();
  });
}

function excelProjectHours(t) {
  if (state.direction === "playables") return isFinance() ? playableDeskTotal(t) : playableCrewTotal(t);
  return Number(t.hours) || 0;
}
function excelVisibleTasks() {
  const q = searchQuery();
  const f = state.designerFilter;
  return monthTasks()
    .filter((t) => !q || `${t.name} ${t.brief}`.toLowerCase().includes(q))
    .filter((t) => {
      if (!f || f === "open") return true;
      if (f === "late") return pipelineDueBucket(t) === "late";
      if (f === "lpCheck") return ["tlcheck", "check"].includes(t.studioStatus);
      if (f === "backClient") return t.studioStatus === "revision";
      if (f === "withClient") return isClientWaitStatus(t.studioStatus);
      return true;
    })
    .slice()
    .sort((a, b) => String(a.line).localeCompare(String(b.line)) || String(a.name).localeCompare(String(b.name)));
}
function excelCountHtml() {
  const tasks = excelVisibleTasks();
  const hours = tasks.reduce((s, t) => s + excelProjectHours(t), 0);
  return `<span class="xl-count"><b>${tasks.length}</b> tasks · <b>${fmtHour(hours)} h</b></span>`;
}

function renderExcelSheet() {
  const play = state.direction === "playables";
  const people = excelPeople();
  const monthRows = monthTasks();
  if (!monthRows.length) {
    $("board").innerHTML = emptyStateHtml(`No projects in ${monthLabel(state.month)}.`, "");
    return;
  }
  const tasks = excelVisibleTasks();
  const hoursOfPerson = (personId) =>
    tasks.reduce((s, t) => s + hoursForPerson(t, personId), 0);
  const projectHours = excelProjectHours;
  const allHours = tasks.reduce((s, t) => s + projectHours(t), 0);
  const allShifts = tasks.reduce((s, t) => s + (Number(t.shifts) || 0), 0);
  const usedSeats = {};
  const personHeads = people.map((p) => {
    const seat = excelSeatLabel(p, usedSeats);
    return { p, seat };
  });
  const nameHeads = personHeads
    .map(
      ({ p, seat }) =>
        `<th class="xl-person" data-tip="${escapeHtml(p.name)} · ${escapeHtml(seat)}"><b>${escapeHtml(p.name)}</b><span>${escapeHtml(seat)}</span></th>`,
    )
    .join("");
  const emplHeads = personHeads.map(() => `<th class="xl-seat-empty"></th>`).join("");
  const freezeCols = `<colgroup>
            <col class="xl-c-st" />
            <col class="xl-c-name" />
          </colgroup>`;
  const scrollCols = `<colgroup>
            ${play ? `<col class="xl-c-num" />` : `<col class="xl-c-num" /><col class="xl-c-num" /><col class="xl-c-date" />`}
            ${people.map(() => `<col class="xl-c-person" />`).join("")}
          </colgroup>`;

  const rowClass = (t) =>
    `xl-row${t.studioStatus === "closed" ? " is-closed" : ""}${isUrgent(t) ? " is-urgent" : ""}`;

  const freezeRow = (t) => {
    const mark = statusMark(t);
    return `<tr class="${rowClass(t)}" data-id="${t.id}">
      <td class="xl-st" data-tip="${escapeHtml(mark.title)}"><span class="pill ${statusTonePill(mark.cls)}">${escapeHtml(mark.label)}</span></td>
      <td class="xl-name${isUrgent(t) ? " is-urgent" : ""}" data-tip="${escapeHtml((isUrgent(t) ? "URGENT · " : "") + t.name)}">${urgentMark(t)}${escapeHtml(t.name)}</td>
    </tr>`;
  };

  const scrollRow = (t) => {
    const cells = people
      .map((p) => {
        const share = hoursForPerson(t, p.id);
        const mine = share > 0;
        const h = mine ? fmtHours(share) : "";
        const style = mine ? `style="background:${p.color || "var(--lg-avatar-fallback)"}"` : "";
        return `<td class="${mine ? "xl-fill" : ""}" ${style}>${h}</td>`;
      })
      .join("");
    const meta = play
      ? `<td class="xl-num">${fmtHours(projectHours(t))}</td>`
      : `<td class="xl-num">${t.shifts ?? ""}</td>
      <td class="xl-num">${fmtHours(t.hours)}</td>
      <td class="xl-num">${escapeHtml(excelDate(t.deadline))}</td>`;
    return `<tr class="${rowClass(t)}" data-id="${t.id}">
      ${meta}
      ${cells}
    </tr>`;
  };

  const sl = activeClientId() === "slotomania";
  const xlLabel = sl ? "PlayableADs" : play ? "Playable" : "MGX";
  const metaHeads = play
    ? `<th>Hours</th>`
    : `<th>Shifts</th><th>Hours</th><th>Dead line</th>`;
  const lines = boardLines(tasks).filter((line) => tasks.some((t) => taskLine(t) === line));
  const freezeSection = (line) => {
    const rows = tasks.filter((t) => taskLine(t) === line);
    return `<tbody>
      <tr class="xl-sec">
        <th class="xl-line">${line}</th><th class="xl-name-h">${xlLabel}</th>
      </tr>
      ${rows.map(freezeRow).join("")}
    </tbody>`;
  };
  const scrollSection = (line) => {
    const rows = tasks.filter((t) => taskLine(t) === line);
    return `<tbody>
      <tr class="xl-sec">
        ${metaHeads}${emplHeads}
      </tr>
      ${rows.map(scrollRow).join("")}
    </tbody>`;
  };

  const totals = people.map((p) => `<td class="xl-num"><b>${fmtHours(hoursOfPerson(p.id))}</b></td>`).join("");
  const footMeta = play
    ? `<td class="xl-num"><b>${fmtHours(allHours)}</b></td>`
    : `<td class="xl-num"><b>${fmtHours(allShifts)}</b></td>
              <td class="xl-num"><b>${fmtHours(allHours)}</b></td>
              <td></td>`;
  const headPad = play ? `<th></th>` : `<th></th><th></th><th></th>`;
  const nameW = savedXlNameWidth();
  const xlSized = savedXlNameWidthOrZero() ? " has-name-width" : "";
  const numCols = play ? 1 : 2;
  const dateCols = play ? 0 : 1;
  const scrollMin = numCols * 80 + dateCols * 96 + people.length * 96;

  $("board").innerHTML = `
    <section class="xl-wrap${xlSized}" style="--xl-name-width:${nameW}px;--xl-scroll-min:${scrollMin}px">
      <div class="xl-freeze">
        <table class="xl-table xl-table-freeze">
          ${freezeCols}
          <thead>
            <tr>
              <th class="xl-st-h"></th>
              <th class="xl-proj-h">${state.month.slice(0, 4)} project</th>
            </tr>
          </thead>
          ${lines.map(freezeSection).join("")}
          <tfoot>
            <tr>
              <td></td>
              <td class="xl-name-f">total</td>
            </tr>
          </tfoot>
        </table>
      </div>
      <div class="xl-scroll">
        <table class="xl-table xl-table-scroll">
          ${scrollCols}
          <thead>
            <tr>
              ${headPad}
              ${nameHeads}
            </tr>
          </thead>
          ${lines.map(scrollSection).join("")}
          <tfoot>
            <tr>
              ${footMeta}
              ${totals}
            </tr>
          </tfoot>
        </table>
      </div>
      <span class="xl-col-splitter" data-tip="Drag to resize · double-click to reset" role="separator" aria-orientation="vertical"></span>
    </section>`;

  bindXlSplitter($("board").querySelector(".xl-wrap"));
  $("board").querySelectorAll(".xl-row").forEach((row) => {
    row.addEventListener("click", (e) => {
      if (e.target.closest(".xl-col-splitter")) return;
      const t = state.db.tasks.find((x) => x.id === row.dataset.id);
      if (!t) return;
      if (isPerformer() && !onMyPlayable(t) && t.assigneeId !== me().id && !helpedOn(t, me().id)) {
        toast("Open your own projects from My projects");
        return;
      }
      openTask(t.id);
    });
  });
}

function excelIngestNote(out, n, folders) {
  const src = out.fromDrive ? "Drive Excel" : "Excel";
  const sheet = out.sheet ? ` ${out.sheet}` : "";
  if (n) {
    let note = `${src}${sheet}: ${n} new`;
    if (folders) note += ` · ${folders} Drive folder${folders === 1 ? "" : "s"} + brief`;
    if (out.drive?.errors?.length) note += ` · ${out.drive.errors[0].error || out.drive.errors[0]}`;
    return note;
  }
  const last = (out.lastNames || []).filter(Boolean).slice(-2).join(" · ");
  return `${src}${sheet}: ${out.parsed || 0} rows, 0 new${last ? ` · last ${last}` : ""}`;
}
async function pullExcel() {
  const out = await api("/api/excel/pull", { month: state.month });
  if (out.busy) {
    toast("Already reading Excel…");
    return;
  }
  if (out.error && !out.state) {
    toast(out.error);
    return;
  }
  if (!out.state) {
    toast(out.error || "Could not read SP_MGX_check");
    return;
  }
  applyState(out.state);
  const n = Number(out.added || 0);
  const folders = Number(out.drive?.created || 0);
  toast(excelIngestNote(out, n, folders));
}

function ui(name) {
  return `<b class="ui">${escapeHtml(name)}</b>`;
}
function renderGuide() {
  const role = me()?.role;
  const card = (id, badge, title, who, steps) => `
    <article class="guide-card${role === id ? " is-you" : ""}">
      <header>
        <span class="job-badge job-${escapeHtml(badge.toLowerCase())}">${escapeHtml(badge)}</span>
        <div>
          <h3>${escapeHtml(title)}</h3>
          <p>${escapeHtml(who)}</p>
        </div>
        ${role === id ? `<em>You are here</em>` : ""}
      </header>
      <ol>${steps.map((s) => `<li>${s}</li>`).join("")}</ol>
    </article>`;
  const chip = (cls, label) => `<span class="pill ${statusTonePill(cls)}">${label}</span>`;
  const statusCard = (cls, short, full, who, meaning) => `
    <article class="guide-status">
      ${chip(cls, short)}
      <strong>${escapeHtml(full)}</strong>
      <p>${meaning}</p>
      <small>${who}</small>
    </article>`;
  const pipeStep = (n, badge, who, title, body, cls, short) => `
    <li class="guide-pipe-step">
      <span class="guide-pipe-n">${n}</span>
      <div class="guide-pipe-body">
        <header>
          <span class="job-badge job-${escapeHtml(badge.toLowerCase())}">${escapeHtml(badge)}</span>
          <b>${escapeHtml(who)}</b>
          <span>${escapeHtml(title)}</span>
        </header>
        <p>${body}</p>
      </div>
      <div class="guide-pipe-out">
        <small>status becomes</small>
        ${chip(cls, short)}
      </div>
    </li>`;
  const mgxStatuses = `
        <div class="guide-status-grid">
          ${statusCard("ready", "Ready to Start", "Ready to Start", "Who: LP creates · TL assigns · MD has not started", `A new MGX task. After ${ui("Who works this")} the chip stays Ready — MD sets WIP. Everyone in the studio sees the same chip.`)}
          ${statusCard("wip", "WIP · MD", "WIP · MD", "Who: MD is working · ball is with MD", "The person is drawing. The file is not handed in yet. TL / LP do not set Done without a link and a hand-in.")}
          ${statusCard("fix", "Need Fixing", "Need Fixing", "Who: TL / LP set it · MD fixes", "A reject from TL, LP, or the client. MD fixes and hands in again through TL Check.")}
          ${statusCard("tlcheck", "TL Check", "TL Check", "Who: MD handed in · ball is with TL", "The link is on the card. MD does not set Done. TL: Need Fixing or Done.")}
          ${statusCard("done", "Ready to send", "Ready to send", "Who: TL accepted · ball is with LP", "Studio is OK. Next LP: Send to client → Client, or Mark Closed. Do not mix this with Playtika Sent to LP.")}
          ${statusCard("appr", "Client", "Client", "Who: already with the client", "LP pressed Send to client. Not Closed yet. Reject → Need Fixing; approve → Closed.")}
          ${statusCard("closed", "Closed", "Closed", "Who: LP / DL after the client reply", "The client accepted. Hours stay. Reopen → Ready to Start.")}
          ${statusCard("paused", "On Pause", "On Pause", "Who: LP / DL only", "Parked. Resume → Ready to Start or WIP. Other roles do not set this chip.")}
          ${statusCard("cancelled", "Cancelled", "Cancelled", "Who: LP / DL only", "Stopped. Hours stay. Reopen → Ready to Start.")}
        </div>`;
  const playtikaStatuses = `
        <div class="guide-status-grid">
          ${statusCard("ready", "Ready to Start", "Ready to Start", "Who: LP creates · MD has not started", "Short chain: client · LP · MD. No TL.")}
          ${statusCard("wip", "WIP · MD", "WIP · MD", "Who: MD is working · ball is with MD", "Serhii (or whoever is on the card) is drawing. The link is not handed in yet. After Finalize · MD, MD sets this chip.")}
          ${statusCard("done", "Sent to LP", "Sent to LP", "Who: MD handed in · ball is with LP", `MD presses ${ui("Send to LP")}. Next LP: ${ui("Send preview")} or ${ui("Send to client")} / Need Fixing / Closed. MD can also set ${ui("Preview · Client")} directly.`)}
          ${statusCard("preview", "Preview · Client", "Preview · Client", "Who: MD or LP · one pass with the client", `MD or LP sets ${ui("Preview · Client")} (link required). Client OK → ${ui("Finalize · MD")}. Reject → Need Fixing. Nothing else needed → Closed.`)}
          ${statusCard("final", "Finalize · MD", "Finalize · MD", "Who: LP after preview approve · then MD", "Preview is OK. LP does not set WIP. MD sets WIP · MD, finishes, then Send to LP again.")}
          ${statusCard("fix", "Need Fixing", "Need Fixing", "Who: LP sets it · MD fixes", "A reject from LP or the client. MD fixes → Send to LP again.")}
          ${statusCard("appr", "Client", "Client", "Who: already with the client · final", "LP pressed Send to client. Reject → Need Fixing; approve → Closed.")}
          ${statusCard("closed", "Closed", "Closed", "Who: LP / DL", "The client accepted. Hours stay.")}
          ${statusCard("paused", "On Pause", "On Pause", "Who: LP / DL only", "Parked.")}
          ${statusCard("cancelled", "Cancelled", "Cancelled", "Who: LP / DL only", "Stopped. Hours stay.")}
        </div>`;
  const playStatuses = `
        <div class="guide-status-grid">
          ${statusCard("ready", "Ready to Start", "Ready to Start", "Who: LP created · AD can take art · DEV can sit for hours", "The project is just on the board. AD can already set WIP · Art. DEV can be seated from Ready for hours, but HTML starts only after to DEV.")}
          ${statusCard("wip", "WIP · Art", "WIP · Art", "Who: AD is drawing · ball is with AD", "Storyboard in progress. Board link on the card, then Send to LP → Art · LP.")}
          ${statusCard("mdwip", "WIP · MD", "WIP · MD", "Who: MD (sequence) · then DEV", "A sequence from the client video is needed. MD pastes Sequence and Send to DEV.")}
          ${statusCard("htmlwip", "WIP · DEV", "WIP · DEV", "Who: DEV is building · ball is with DEV", "HTML build after to DEV. Link in HTML, then Send to LP → HTML · LP.")}
          ${statusCard("check", "Art · LP", "Art · LP", "Who: AD handed in · ball is with LP", "Storyboard handed in. LP on the chip: Art · Client, or Need Fixing · Art.")}
          ${statusCard("check", "HTML · LP", "HTML · LP", "Who: DEV handed in · ball is with LP", "HTML handed in. LP on the chip: Send · HTML / HTML · Client, or Need Fixing · HTML.")}
          ${statusCard("sentart", "Art · Client", "Art · Client", "Who: already with the client for art", "Rejected → Need Fixing · Art. Accepted → to DEV.")}
          ${statusCard("senthtml", "HTML · Client", "HTML · Client", "Who: already with the client for HTML", "Rejected → Need Fixing · HTML. SuperPlay: accepted with sound → Closed; without sound → Add SFX (Anna).")}
          ${statusCard("sfx", "Add SFX", "Add SFX", "Who: SuperPlay only · LP sets it · AD does it (Anna)", "Client OK on HTML. Anna puts sound in Sounds → SFX in (signal to DEV). Slotomania has no this chip.")}
          ${statusCard("sfxin", "SFX in", "SFX in", "Who: AD sets it · DEV takes it", "Sound in the Sounds folder is ready. DEV puts it into HTML → Send to LP.")}
          ${statusCard("fix", "Need Fixing · Art", "Need Fixing · Art", "Who: LP sets it · AD fixes", "Board rejected. AD new link → Art · LP again. Do not mix with Need Fixing · HTML.")}
          ${statusCard("htmlfix", "Need Fixing · HTML", "Need Fixing · HTML", "Who: LP sets it · DEV fixes (or MD)", "HTML rejected. DEV fixes the build; sequence goes to MD first → Send to DEV.")}
          ${statusCard("artok", "to DEV", "to DEV", "Who: LP only after art approve · then DEV", "Board accepted. DEV sets WIP · DEV → Send to LP.")}
          ${statusCard("done", "Send · HTML", "Send · HTML", "Who: LP only · HTML accepted inside", "Studio is OK. Next on the chip HTML · Client, or Closed. AD / DEV do not set this.")}
          ${statusCard("closed", "Closed", "Closed", "Who: LP / DL", "The client accepted. Hours stay. Reopen to Ready gives art back to AD, not HTML.")}
          ${statusCard("paused", "On Pause", "On Pause", "Who: LP / DL only", "Parked. Resume — Ready to Start or WIP of the round where it stopped.")}
          ${statusCard("cancelled", "Cancelled", "Cancelled", "Who: LP / DL only", "Stopped midway. Hours stay. Back to work — Ready to Start.")}
        </div>`;
  const cid = activeClientId();
  const clientLabel = clientMeta(cid).label;
  let body = "";
  if (cid === "playtika") {
    body = `
      <div class="guide-intro">
        <h2>How Playtika works</h2>
        ${surfaceNoteHtml(`Short chain: client · LP · MD. No TL. One chip per project — everyone sees the same status. Hours per person live in Who · hours. Bank: Carry (old leftover) + Orders (new) − Used = Left. Click a KPI to open Hour bank. An empty calendar month does not open if the previous month has tasks.`)}
      </div>
      <div class="guide-block">
        <h3>Statuses</h3>
        ${surfaceNoteHtml(`Ready → WIP · MD → Sent to LP → (Preview · Client → Finalize · MD → WIP · MD → Sent to LP) → Client → Closed. A reject is Need Fixing. The last word on the chip is who has the ball.`)}
        ${playtikaStatuses}
      </div>
      <div class="guide-block">
        <h3>Pipeline</h3>
        ${surfaceNoteHtml(`MD hands in with Send to LP. LP chooses Send preview (one pass) or Send to client (final).`)}
        <ol class="guide-pipe">
          ${pipeStep("1", "LP", "Line Producer", "Task comes in", `${ui("Create task")}. Monday id as the name. Status ${ui("Ready to Start")}. Seats MD in Who · hours. If there are different lengths — + length under that MD (60/30/15…). Another MD — Add MD. Billed = the sum of all.`, "ready", "Ready to Start")}
          ${pipeStep("2", "MD", "Motion design", "Works and hands in", `${ui("WIP · MD")} → link → ${ui("Send to LP")} or ${ui("Preview · Client")} at once if this is one approve pass.`, "done", "Sent to LP")}
          ${pipeStep("3", "LP / MD", "Line Producer / MD", "Preview to the client", `${ui("Preview · Client")}: MD sets it, or LP via ${ui("Send preview")}. OK → ${ui("Finalize · MD")}. Reject → Need Fixing.`, "preview", "Preview · Client")}
          ${pipeStep("4", "MD", "Motion design", "Finishes after preview", `After ${ui("Finalize · MD")} MD sets ${ui("WIP · MD")}, finishes, then ${ui("Send to LP")} again.`, "final", "Finalize · MD")}
          ${pipeStep("5", "LP", "Line Producer", "Final to the client", `From ${ui("Sent to LP")}: ${ui("Send to client")} → ${ui("Client")}, or ${ui("Need Fixing")} / ${ui("Closed")}.`, "appr", "Client")}
          ${pipeStep("6", "LP", "Line Producer", "Client accepted", `${ui("Closed")}. Reject → ${ui("Need Fixing")}, MD ${ui("Send to LP")} again.`, "closed", "Closed")}
        </ol>
      </div>
      <div class="guide-block">
        <h3>Roles on this board</h3>
        ${surfaceNoteHtml(`Only LP and MD. Playtika has no TL / AD / DEV.`)}
        <div class="guide-grid">
          ${card("manager", "LP", "Line Producer", "Anastasiia · Playtika", [
            `${ui("Create task")}, Who · hours (MD + optional lengths), bank.`,
            `From ${ui("Sent to LP")} — ${ui("Send preview")} / ${ui("Send to client")} / Need Fixing / Closed.`,
            `After preview OK — ${ui("Finalize · MD")} (not WIP · MD).`,
            `SGH folders on Playtika Drive — no SuperPlay and no 10_October.`,
          ])}
          ${card("designer", "MD", "Motion design", "Serhii · Playtika", [
            `${ui("WIP · MD")} → link → ${ui("Send to LP")} or ${ui("Preview · Client")}.`,
            `After ${ui("Finalize · MD")} — set ${ui("WIP · MD")}, finish, Send to LP again.`,
            `After Need Fixing — new link and Send to LP / Preview · Client again.`,
          ])}
        </div>
      </div>
      <div class="guide-notes">
        <div>
          <h3>Hours</h3>
          ${surfaceNoteHtml(`LP sets hours on the person in Who · hours → Used in the bank (all months). KPIs: Carry, Orders, Used, Left. The top-up form opens from a KPI click.`)}
        </div>
        <div>
          <h3>Drive</h3>
          ${surfaceNoteHtml(`SGH projects land in SGH_RD. If a folder with the Monday id already exists, the board picks up the folder and the existing brief Doc (it does not create a second one or overwrite the text). A file already in the folder is only linked on the card — no second copy on disk.`)}
        </div>
        <div>
          <h3>Rules</h3>
          <ol>
            <li>${ui("Send to LP")} without a result link is not possible.</li>
            <li>${ui("Preview · Client")} is set by MD or LP (${ui("Send preview")}); ${ui("Client")} — only ${ui("Send to client")}.</li>
            <li>After preview OK, LP sets ${ui("Finalize · MD")}; MD sets WIP · MD.</li>
            <li>There is no TL Check and no Done on this board — after MD it is always ${ui("Sent to LP")}.</li>
          </ol>
        </div>
      </div>`;
  } else if (cid === "slotomania") {
    body = `
      <div class="guide-intro">
        <h2>How Slotomania works</h2>
        ${surfaceNoteHtml(`A separate board — Playables only. No MGX and no TL Check. Quote / PO on the card after hours are approved. LP pastes the Drive folder by hand — the board does not create it in SuperPlay Projects.`)}
      </div>
      <div class="guide-block">
        <h3>Statuses · Playables</h3>
        ${surfaceNoteHtml(`Two rounds: · Art and · HTML. The last word on the chip is who has the ball. Same chip words as SuperPlay Playables.`)}
        ${playStatuses}
      </div>
      <div class="guide-block">
        <h3>Pipeline</h3>
        ${surfaceNoteHtml(`Ready → WIP · Art → Art · LP → Art · Client → to DEV → WIP · DEV → HTML · LP → Send · HTML → HTML · Client → Closed. No Add SFX — that chip is SuperPlay only.`)}
        <ol class="guide-pipe">
          ${pipeStep("1", "LP", "Line Producer", "Card comes in", `${ui("Create task")} after approve. Quote / PO on the card. Seats AD and DEV. Pastes the Drive folder.`, "ready", "Ready to Start")}
          ${pipeStep("2", "AD", "Art Director", "Storyboard", `${ui("WIP · Art")} → link → ${ui("Send to LP")} → ${ui("Art · LP")}.`, "check", "Art · LP")}
          ${pipeStep("3", "LP", "Line Producer", "Sends the board", `Chip → ${ui("Art · Client")}. Reject → ${ui("Need Fixing · Art")}. Approve → ${ui("to DEV")}.`, "sentart", "Art · Client")}
          ${pipeStep("4", "DEV", "Programmer", "HTML", `${ui("WIP · DEV")} → link → ${ui("Send to LP")} → ${ui("HTML · LP")}.`, "htmlwip", "WIP · DEV")}
          ${pipeStep("5", "LP", "Line Producer", "Client / Closed", `${ui("HTML · Client")} or ${ui("Closed")}. Reject → Need Fixing · HTML.`, "closed", "Closed")}
        </ol>
      </div>
      <div class="guide-block">
        <h3>Roles on this board</h3>
        <div class="guide-grid">
          ${card("manager", "LP", "Line Producer", "Anastasiia · Slotomania", [
            `Create task, Quote / PO, Drive folder by hand.`,
            `Seats AD / DEV / MD. ${ui("to DEV")}, Need Fixing, Client, Closed.`,
          ])}
          ${card("art_director", "AD", "Art Director", "Anna, Yulia", [
            `${ui("WIP · Art")} → link → ${ui("Send to LP")}.`,
          ])}
          ${card("programmer", "DEV", "Programmer", "Bohdan", [
            `After to DEV: ${ui("WIP · DEV")} → link → ${ui("Send to LP")}.`,
          ])}
          ${card("designer", "MD", "Motion design", "Sequence", [
            `Sequence → Send to DEV, when LP set WIP · MD.`,
          ])}
        </div>
      </div>
      <div class="guide-notes">
        <div>
          <h3>Quote / PO</h3>
          ${surfaceNoteHtml(`After hours are approved, LP sees Quote and PO on the card. Without them the card is not live for the client flow.`)}
        </div>
        <div>
          <h3>Drive</h3>
          ${surfaceNoteHtml(`The board does not create the folder in SuperPlay Projects — LP pastes the link.`)}
        </div>
        <div>
          <h3>Rules</h3>
          <ol>
            <li>Send to LP without a link is not possible.</li>
            <li>No MGX / TL Check on this board.</li>
            <li>Do not mix Need Fixing · Art with · HTML.</li>
          </ol>
        </div>
      </div>`;
  } else {
    const onMgx = state.direction === "mgx";
    const playBlocks = `
      <div class="guide-block">
        <h3>Statuses · Playables</h3>
        ${surfaceNoteHtml(`Two rounds on one card: · Art and · HTML. The last word on the chip is who has the ball.`)}
        ${playStatuses}
      </div>
      <div class="guide-block">
        <h3>Pipeline · Playables</h3>
        ${surfaceNoteHtml(`Ready → WIP · Art → Art · LP → Art · Client → to DEV → WIP · DEV → HTML · LP → Send · HTML → HTML · Client → (Add SFX → WIP · SFX → SFX in → DEV → HTML · LP) → Closed.`)}
        <ol class="guide-pipe">
          ${pipeStep("1", "LP", "Line Producer", "Card comes in", `${ui("Create task")} after hours are approved. Seats AD and DEV.`, "ready", "Ready to Start")}
          ${pipeStep("2", "AD", "Art Director", "Storyboard", `${ui("WIP · Art")} → link → ${ui("Send to LP")} → ${ui("Art · LP")}.`, "check", "Art · LP")}
          ${pipeStep("3", "LP", "Line Producer", "Sends the board", `Chip → ${ui("Art · Client")}. Reject → ${ui("Need Fixing · Art")}. Approve → ${ui("to DEV")}.`, "sentart", "Art · Client")}
          ${pipeStep("4", "LP", "Line Producer", "Opens HTML", `${ui("to DEV")} — DEV takes the card.`, "artok", "to DEV")}
          ${pipeStep("5", "DEV", "Programmer", "Builds HTML", `${ui("WIP · DEV")} → link → ${ui("Send to LP")} → ${ui("HTML · LP")}.`, "htmlwip", "WIP · DEV")}
          ${pipeStep("6", "LP", "Line Producer", "Accepts / sends HTML", `From HTML · LP: ${ui("Send · HTML")}, ${ui("Need Fixing · HTML")}, or ${ui("HTML · Client")}.`, "done", "Send · HTML")}
          ${pipeStep("7", "LP", "Line Producer", "SFX or Closed", `If sound is needed — ${ui("Add SFX")} (Anna). Otherwise ${ui("Closed")}. After ${ui("SFX in")} DEV puts the sound in → Send to LP.`, "sfx", "Add SFX")}
        </ol>
      </div>`;
    const mgxBlocks = `
      <div class="guide-block">
        <h3>Statuses · MGX</h3>
        ${surfaceNoteHtml(`One chip per project. There is TL Check. The whole team reads it the same way. Do not mix with Playtika: there is no TL, and after MD it is Sent to LP, not Ready to send.`)}
        ${mgxStatuses}
      </div>
      <div class="guide-block">
        <h3>Pipeline · MGX</h3>
        ${surfaceNoteHtml(`Ready → WIP · MD → TL Check → Ready to send → Client → Closed. A reject is Need Fixing.`)}
        <ol class="guide-pipe">
          ${pipeStep("1", "LP", "Line Producer", "Task comes in", `${ui("Create task")} or ${ui("Shift email")}. Status ${ui("Ready to Start")}.`, "ready", "Ready to Start")}
          ${pipeStep("2", "TL", "Team Lead", "Assigns the person", `${ui("Who works this")}. Status stays Ready.`, "ready", "Ready to Start")}
          ${pipeStep("3", "MD", "Motion design", "Starts and hands in", `${ui("WIP · MD")} → link → ${ui("TL Check")}. Not Ready to send.`, "tlcheck", "TL Check")}
          ${pipeStep("4", "TL", "Team Lead", "Checks", `${ui("Ready to send")} or ${ui("Need Fixing")}.`, "done", "Ready to send")}
          ${pipeStep("5", "LP", "Line Producer", "Sends to the client", `${ui("Send to client")} (Ready to send + link) → ${ui("Client")}.`, "appr", "Client")}
          ${pipeStep("6", "LP", "Line Producer", "Client accepted", `${ui("Closed")}.`, "closed", "Closed")}
        </ol>
      </div>`;
    body = `
      <div class="guide-intro">
        <h2>How SuperPlay works</h2>
        ${surfaceNoteHtml(`${onMgx
          ? "MGX is open — MGX pipeline with TL Check first. Playables below. Do not mix with Playtika: that chain is short and has no TL."
          : "Playables are open — the main direction. MGX with TL Check is below. Chip words are shared by LP, TL, MD, AD, DEV, DL."}`)}
      </div>
      ${onMgx ? mgxBlocks + playBlocks : playBlocks + mgxBlocks}
      <div class="guide-block">
        <h3>Roles · SuperPlay</h3>
        <div class="guide-grid">
          ${card("manager", "LP", "Line Producer", "Anastasiia", [
            `Playables: seats AD / DEV / MD, ${ui("to DEV")}, Need Fixing, Client, Closed.`,
            `MGX: Create task / Shift email, hours, Send to client.`,
          ])}
          ${card("teamlead", "TL", "Team Lead", "Nastia · MGX", [
            `Who works this. On TL Check — Ready to send or Need Fixing.`,
          ])}
          ${card("designer", "MD", "Motion design", "MGX + Playables sequence", [
            `MGX: WIP → link → TL Check.`,
            `Playables: Sequence → Send to DEV.`,
          ])}
          ${card("art_director", "AD", "Art Director", "Anna (SFX) · Yulia (art)", [
            `${ui("WIP · Art")} → Send to LP → Art · LP.`,
            `After ${ui("Add SFX")}: sound in Sounds → ${ui("SFX in")} for DEV (Anna).`,
          ])}
          ${card("programmer", "DEV", "Programmer", "Bohdan", [
            `WIP · DEV → Send to LP → HTML · LP.`,
          ])}
        </div>
      </div>
      <div class="guide-notes">
        <div>
          <h3>Bell</h3>
          ${surfaceNoteHtml(`${ui("New")} · ${ui("On you")} · ${ui("Fix")} · ${ui("Send")}. Open the card and the mark goes away.`)}
        </div>
        <div>
          <h3>Rules</h3>
          <ol>
            <li>${ui("Ready to send")} / Send to LP without a link is not possible (except an LP override).</li>
            <li>Chip ${ui("Client")}: better through Send to client; LP/DL can set it by hand.</li>
            <li>Do not mix Need Fixing · Art with · HTML. Ready to send ≠ Sent to LP ≠ Send · HTML.</li>
          </ol>
        </div>
      </div>`;
  }
  const guideDir = cid === "superplay" ? state.direction : cid === "playtika" ? "mgx" : "playables";
  // One guide page per client board — no cross-client tabs/filters inside.
  $("board").innerHTML = `<section class="guide" data-guide-page="${escapeHtml(cid)}" data-guide-client="${escapeHtml(cid)}" data-guide-dir="${escapeHtml(guideDir)}" data-guide-label="${escapeHtml(clientLabel)}" aria-label="How it works · ${escapeHtml(clientLabel)}">${body}</section>`;
}

function renderBoard() {
  closeWhoPop();
  // Legacy Overview tab → merged Money · Month (All clients + period).
  if (state.view === "overview") state.view = "close";
  if (state.view === "close") {
    renderClose();
    return;
  }
  if (state.view === "ownerFinance") {
    renderOwnerFinance();
    return;
  }
  if (state.view === "payouts") {
    renderPayouts();
    return;
  }
  if (state.view === "team") {
    renderTeam();
    return;
  }
  if (state.view === "crew") {
    renderCrew();
    return;
  }
  if (state.view === "cabinets") {
    renderCabinets();
    return;
  }
  if (state.view === "excel") {
    renderExcelSheet();
    return;
  }
  if (state.view === "timeline") {
    if (isPhone()) {
      state.view = "board";
    } else {
      renderTimeline();
      return;
    }
  }
  if (state.view === "guide") {
    renderGuide();
    return;
  }
  if (state.view === "report") {
    renderClientReport();
    return;
  }
  if (isPhone() && state.view === "inbox") {
    renderPhoneInbox();
    return;
  }
  if (isPhone()) {
    renderPhoneQueue();
    return;
  }
  const exec = isExecView();
  let tasks = sortedTasks(visibleTasks());
  const mode = exec ? "exec" : "ops";
  const moneyCols = showBoardMoneyCols();
  const moneyCls = moneyCols ? " sl-money-cols" : "";
  // Hide Hours column when every visible row is empty (FIX2 §2 optional).
  const anyHours = tasks.some((t) => {
    if (isPlayables(t)) return Boolean(isPerformer() ? hoursForPerson(t, me().id) : isFinance() ? playableDeskTotal(t) : playableCrewTotal(t));
    if (isPlaytika(t)) return Boolean(hoursOf(t));
    return Boolean(t.shifts || t.hours || hoursFromShifts(t.shifts || 0));
  });
  const hoursCls = anyHours ? "" : " no-hours";
  state._pipeShowHours = anyHours;
  const moneyHead = moneyCols
    ? `<div>Quote</div><div>Invoiced</div><div>Paid</div>`
    : "";
  const playBoard = state.direction === "playables" || activeClientId() === "slotomania";
  const hoursHead = playBoard ? "" : activeClientId() === "playtika" ? `<div>Hours</div>` : `<div>Shifts / h</div>`;
  const colKind = moneyCols ? "sl" : activeClientId() === "playtika" ? "pt" : playBoard ? "" : "mgx";
  const waitHead = seesClientWait() ? `<div>Client wait</div>` : "";
  const head = `<div class="pipe-cols ${colKind}">
        <div>Project</div><div>Status</div><div>Dead line</div>${waitHead}<div>Who</div>${hoursHead}<div>Result</div>${moneyHead}<div class="cell-fill" aria-hidden="true"></div>
      </div>`;
  const nameW = savedPipeNameWidth();
  const sheetKind = `${moneyCls}${colKind ? ` ${colKind}` : ""}`;

  const buckets = [
    { id: "late", label: "Late", tone: "late" },
    { id: "week", label: "Due this week", tone: "week" },
    { id: "later", label: "Later", tone: "later" },
    { id: "closed", label: "Closed", tone: "closed" },
  ];
  const grouped = Object.fromEntries(buckets.map((b) => [b.id, []]));
  for (const t of tasks) grouped[pipelineDueBucket(t)].push(t);

  const groupHead = (b, n) =>
    `<div class="pipe-group-head"><span class="pipe-group-title">${escapeHtml(b.label)} · ${n}</span></div>`;

  const htmlBody = tasks.length
    ? buckets
        .map((b) => {
          const rows = b.id === "closed" ? sortClosedNewest(grouped[b.id]) : grouped[b.id];
          if (!rows.length) return "";
          const body = rows.map((t) => rowHtml(t, mode, false)).join("");
          if (b.id === "closed") {
            return `<section class="pipe-group pipe-${b.tone}" data-pipe-group="${b.id}">
              <div class="group sheet calm-pipe${sheetKind}${hoursCls}"${nameW ? ` style="--name-width:${nameW}px"` : ""}>
                ${body}
              </div>
            </section>`;
          }
          return `<section class="pipe-group pipe-${b.tone}" data-pipe-group="${b.id}">
            ${groupHead(b, rows.length)}
            <div class="group sheet calm-pipe${sheetKind}${hoursCls}"${nameW ? ` style="--name-width:${nameW}px"` : ""}>
              ${body}
            </div>
          </section>`;
        })
        .join("")
    : emptyStateHtml(
        isPerformer()
          ? `Nothing assigned in ${monthLabel(state.month)}`
          : state.designerFilter === "done"
            ? `No Closed projects in ${monthLabel(state.month)}`
            : `No projects in ${monthLabel(state.month)}`,
        "",
      );

  const pipeStyle = nameW ? ` style="--name-width:${nameW}px"` : "";
  const pipeSized = nameW ? " has-name-width" : "";
  const pipeSplit = tasks.length
    ? `<span class="pipe-col-splitter" data-tip="Drag to resize · double-click to reset" role="separator" aria-orientation="vertical"></span>`
    : "";
  const tableCls = tasks.length ? ` is-table${colKind ? ` k-${colKind}` : ""}${seesClientWait() ? "" : " no-wait"}` : "";
  $("board").innerHTML = `<div class="pipe-page${tableCls}${pipeSized}"${pipeStyle}>${tasks.length ? head : ""}${pipeSplit}${htmlBody}</div>`;

  $("board").querySelectorAll(".row").forEach((el) => {
    el.addEventListener("click", (e) => {
      // Status / who chips never open the card — even when the role has no next step.
      if (e.target.closest("input,select,a,button,.num-step,.col-splitter,[data-status-pop],[data-who-pop],.cell-status,.phone-status")) return;
      openTask(el.dataset.id);
    });
  });
  bindStatusPop($("board"));
  bindWhoPop($("board"));
  $("board").querySelectorAll(".group.sheet").forEach((g) => bindSplitter(g));
  const pipePage = $("board").querySelector(".pipe-page");
  bindPipeSplitter(pipePage);
  syncPipeSplitter(pipePage);
  bindTimeEdits();
}

const TL_SHEET_START = new Date(2026, 10, 1, 0, 0, 0, 0);
let tlSheetMonth = "";
let tlSheetScroll = 0;
const TL_ZOOM_STEPS = ["compact", "normal", "wide"];
const TL_ZOOM_DAY = { compact: 16, normal: 34, wide: 60 };
let tlZoomAnchor = null;
function tlZoomStep() {
  try {
    const saved = localStorage.getItem("lg-tl-zoom");
    if (TL_ZOOM_STEPS.includes(saved)) return saved;
  } catch (err) {}
  return "normal";
}
function tlSaveZoom(step) {
  try {
    localStorage.setItem("lg-tl-zoom", step);
  } catch (err) {}
}
function tlDayWidth() {
  const card = document.querySelector(".tl-card");
  const host = card || document.documentElement;
  const raw = getComputedStyle(host).getPropertyValue("--lg-tl-day").trim();
  const n = parseFloat(raw);
  if (Number.isFinite(n) && n > 0) return n;
  return TL_ZOOM_DAY[tlZoomStep()] || 34;
}
function tlZoomCentreDay() {
  const scroll = document.querySelector(".tl-scroll");
  if (!scroll) return null;
  const dayW = tlDayWidth();
  if (!(dayW > 0)) return null;
  return (scroll.scrollLeft + scroll.clientWidth / 2) / dayW;
}
function tlApplyZoom(step) {
  if (!TL_ZOOM_STEPS.includes(step)) return;
  if (step === tlZoomStep() && step !== "normal") return;
  tlZoomAnchor = tlZoomCentreDay();
  tlSaveZoom(step);
  renderTimeline();
}
function tlPlaceMonthLabels() {
  const scroll = document.querySelector(".tl-scroll");
  const tag = document.querySelector(".tl-today-tag");
  const tagBox = tag ? tag.getBoundingClientRect() : null;
  const edge = scroll ? scroll.getBoundingClientRect().left + 8 : 0;
  const labs = [...document.querySelectorAll(".tl-month-sticky")];
  labs.forEach((lab) => {
    lab.style.marginLeft = "";
    lab.style.transform = "";
    lab.style.visibility = "";
  });
  labs.forEach((lab) => {
    if (!tagBox) return;
    const box = lab.getBoundingClientRect();
    const overlap =
      box.width > 0 &&
      box.left < tagBox.right &&
      tagBox.left < box.right &&
      box.top < tagBox.bottom &&
      tagBox.top < box.bottom;
    if (overlap) lab.style.marginLeft = `${Math.ceil(tagBox.width)}px`;
  });
  labs.forEach((lab, i) => {
    const box = lab.getBoundingClientRect();
    if (!(box.width > 0) || box.right <= edge) return;
    if (box.left + 0.5 < edge) {
      lab.style.transform = `translateX(${Math.ceil(edge - box.left)}px)`;
    }
    const next = labs[i + 1];
    if (!next) return;
    const moved = lab.getBoundingClientRect();
    const nextBox = next.getBoundingClientRect();
    if (moved.left < nextBox.right && nextBox.left < moved.right) lab.style.visibility = "hidden";
  });
}
function tlLocalDay(d) {
  return new Date(d.getFullYear(), d.getMonth(), d.getDate());
}
function tlSheetDays(ym) {
  const [y, m] = String(ym || state.month).split("-").map(Number);
  const monthEnd = new Date(y, m, 0);
  const today = tlLocalDay(new Date());
  const anchor = today > monthEnd ? today : monthEnd;
  const end = new Date(anchor);
  end.setDate(end.getDate() + 7);
  const days = [];
  for (let d = new Date(TL_SHEET_START); d <= end; d.setDate(d.getDate() + 1)) {
    days.push(new Date(d));
  }
  return days;
}
function tlMsToX(ms, dayW) {
  return ((ms - TL_SHEET_START.getTime()) / 86400000) * dayW;
}
function tlMonthScrollLeft(ym, dayW) {
  const first = new Date(`${ym}-01T00:00:00`).getTime();
  const days = (first - TL_SHEET_START.getTime()) / 86400000;
  // Day scroller starts to the right of the name column, so this offset is already in day space.
  return Math.max(0, (days - 3) * dayW);
}
function tlTodayScrollLeft(todayX, viewW, todayIn, ym, dayW) {
  if (!todayIn || !viewW) return tlMonthScrollLeft(ym, dayW);
  return Math.max(0, todayX - viewW * 0.75);
}
function tlAfterHtml(t, hist) {
  const closed = t.studioStatus === "closed" || t.studioStatus === "cancelled";
  const limit = clientWaitLimitDays(t);
  const over = limit > 0 && hist.client > limit;
  const bits = [];
  if (closed) bits.push(`<span class="is-closed">Closed</span>`);
  else if (hist.overdue > 0) bits.push(`<span class="is-alarm">${Math.round(hist.overdue)}d late</span>`);
  else if (isClientWaitStatus(t.studioStatus)) bits.push(`<span>Waiting on client</span>`);
  if (over) bits.push(`<span class="is-alarm">Over client limit</span>`);
  if (!bits.length) return "";
  return bits.join(`<span> · </span>`);
}
function renderTimeline() {
  const tasks = sortedTasks(visibleTasks());
  const ym = state.month;
  const zoom = tlZoomStep();
  const dayW = TL_ZOOM_DAY[zoom] || tlDayWidth();
  const days = tlSheetDays(ym);
  const span = Math.max(1, days.length);
  const sheetStart = TL_SHEET_START.getTime();
  const sheetEnd = days[days.length - 1].getTime() + 86400000;
  const today = tlLocalDay(new Date());
  const todayMs = today.getTime();
  const todayIn = todayMs >= sheetStart && todayMs < sheetEnd;
  const todayX = tlMsToX(todayMs, dayW) + dayW / 2;
  const prevScroll = $("board")?.querySelector(".tl-scroll");
  const keepScroll = prevScroll && tlSheetMonth === ym ? prevScroll.scrollLeft : null;
  const monthChanged = Boolean(tlSheetMonth && tlSheetMonth !== ym);
  const dayCells = days
    .map((d) => {
      const we = d.getDay() === 0 || d.getDay() === 6;
      return `<i class="tl-day${we ? " is-we" : ""}"></i>`;
    })
    .join("");
  const dayHead = days
    .map((d, i) => {
      const we = d.getDay() === 0 || d.getDay() === 6;
      const isToday = todayIn && d.getTime() === todayMs;
      const monday = d.getDay() === 1;
      const first = d.getDate() === 1;
      return `<span class="tl-d${we ? " is-we" : ""}${isToday ? " is-today" : ""}${monday ? " is-monday" : ""}${first ? " is-first" : ""}" style="left:${i * dayW}px;width:${dayW}px">${d.getDate()}</span>`;
    })
    .join("");
  const monthBands = [];
  let bandFrom = 0;
  days.forEach((d, i) => {
    const last = i === days.length - 1;
    if (last || days[i + 1].getMonth() !== d.getMonth() || days[i + 1].getFullYear() !== d.getFullYear()) {
      const text = monthLabel(`${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}`);
      monthBands.push(
        `<span class="tl-month-band" style="left:${bandFrom * dayW}px;width:${(i - bandFrom + 1) * dayW}px"><em class="tl-month-sticky">${escapeHtml(text)}</em></span>`,
      );
      bandFrom = i + 1;
    }
  });
  const openRows = [];
  const closedRows = [];
  for (const t of tasks) {
    if (pipelineDueBucket(t) === "closed") closedRows.push(t);
    else openRows.push(t);
  }
  const nameHtml = (t) => {
    const names = pipeTaskParts(t);
    const hist = statusHistorySummary(t);
    const limit = clientWaitLimitDays(t);
    const over = limit > 0 && hist.client > limit;
    const clientName = clientMeta(clientOf(t)).label || "";
    return `<div class="tl-name-col${isClosedTask(t) ? " is-closed" : ""}" data-id="${escapeHtml(t.id)}">
        ${urgentMark(t)}${whoCell(t)}
        <span class="tl-nm"><span class="tl-title">${listNameHtml(t)}</span><small>${escapeHtml(clientName)}</small></span>
        <span class="tl-h"><b>${escapeHtml(waitDayLabel(hist.studio))}</b> · <b class="${over ? "is-over" : ""}">${escapeHtml(waitDayLabel(hist.client))}</b></span>
      </div>`;
  };
  const laneHtml = (t) => {
    const hist = statusHistorySummary(t);
    const due = deadlineMark(t).iso;
    let dueX = NaN;
    if (due) {
      dueX = tlMsToX(new Date(`${due}T12:00:00`).getTime(), dayW);
    }
    let barEnd = 0;
    const partsHtml = hist.parts
      .map((part) => {
        const rawLeft = tlMsToX(part.from, dayW);
        const rawRight = tlMsToX(part.to, dayW);
        const left = Math.max(0, rawLeft);
        const right = Math.min(span * dayW, rawRight);
        const width = Math.max(0, right - left);
        if (width <= 0) return "";
        barEnd = Math.max(barEnd, right);
        const clipped = rawLeft < 0;
        const label =
          width >= 30 || zoom === "wide"
            ? clipped
              ? `← ${historyBarDayText(part.days)}`
              : historyBarDayText(part.days)
            : "";
        return `<span class="${historyPartClass(part)}" style="left:${left}px;width:${width}px" data-tip="${escapeHtml(historyPartTip(part))}">${escapeHtml(label)}</span>`;
      })
      .join("");
    const after = tlAfterHtml(t, hist);
    const afterLeft = Math.max(barEnd, Number.isFinite(dueX) ? dueX + 10 : 0) + 8;
    return `<div class="tl-lane${isClosedTask(t) ? " is-closed" : ""}" data-id="${escapeHtml(t.id)}">
        <div class="tl-days-bg">${dayCells}</div>
        ${partsHtml}
        ${due ? `<i class="tl-diamond" style="left:${dueX}px"></i>` : ""}
        ${after ? `<span class="tl-after" style="left:${afterLeft}px">${after}</span>` : ""}
      </div>`;
  };
  const closedSorted = sortClosedNewest(closedRows);
  const closedNames = closedSorted.map(nameHtml).join("");
  const closedLanes = closedSorted.map(laneHtml).join("");
  const namesBody = openRows.map(nameHtml).join("") + closedNames;
  const lanesBody = openRows.map(laneHtml).join("") + closedLanes;
  const empty = `<p class="io-empty" style="padding:16px">No projects in ${escapeHtml(monthLabel(state.month))}</p>`;
  const todayLine = todayIn ? `<i class="tl-today" style="left:${todayX}px"><b class="tl-today-tag">TODAY</b></i>` : "";
  const zoomOutOff = zoom === "compact" ? " disabled" : "";
  const zoomInOff = zoom === "wide" ? " disabled" : "";
  const zoomLabel = zoom === "compact" ? "Compact" : zoom === "wide" ? "Wide" : "Normal";
  $("board").innerHTML = `<div class="tl-card" data-zoom="${zoom}" style="--tl-days:${span}">
      <div class="tl-legend">
        <span><i class="is-studio"></i>Studio working</span>
        <span><i class="is-wait"></i>Waiting on client</span>
        <span><i class="is-overdue"></i><i class="is-overdue-wait"></i>Overdue</span>
        <span>◆ Dead line</span>
        <span>Number = days in this part</span>
        <div class="tl-zoom">
          <button type="button" data-z="-" data-tip="Zoom out"${zoomOutOff}>−</button>
          <button type="button" class="tl-zoom-label" data-tip="Back to Normal">${zoomLabel}</button>
          <button type="button" data-z="+" data-tip="Zoom in"${zoomInOff}>+</button>
        </div>
      </div>
      <div class="tl-names">
        <div class="tl-name-col tl-name-head"><span>Project</span><span class="tl-h-lab">Studio · Client, d</span></div>
        ${namesBody || empty}
      </div>
      <div class="tl-scroll">
        <div class="tl-sheet" style="--tl-days:${span}">
          <div class="tl-scale">${monthBands.join("")}${dayHead}</div>
          ${lanesBody}
          ${todayLine}
        </div>
      </div>
    </div>`;
  const scroll = $("board").querySelector(".tl-scroll");
  if (scroll) {
    const zoomAnchor = tlZoomAnchor;
    tlZoomAnchor = null;
    const opening = keepScroll == null || monthChanged;
    let target = opening
      ? tlTodayScrollLeft(todayX, scroll.clientWidth, todayIn, ym, dayW)
      : keepScroll;
    if (zoomAnchor != null) {
      target = Math.max(0, zoomAnchor * dayW - scroll.clientWidth / 2);
    }
    const applyScroll = () => {
      if (opening && zoomAnchor == null && !scroll.clientWidth) {
        requestAnimationFrame(() => {
          scroll.scrollLeft = tlTodayScrollLeft(todayX, scroll.clientWidth, todayIn, ym, dayW);
          tlSheetScroll = scroll.scrollLeft;
        });
        return;
      }
      if (monthChanged && zoomAnchor == null) scroll.scrollTo({ left: target, behavior: "smooth" });
      else scroll.scrollLeft = target;
    };
    applyScroll();
    tlSheetMonth = ym;
    if (!(opening && zoomAnchor == null && !scroll.clientWidth)) tlSheetScroll = scroll.scrollLeft;
    tlPlaceMonthLabels();
    scroll.addEventListener("scroll", () => {
      tlSheetScroll = scroll.scrollLeft;
      tlPlaceMonthLabels();
    });
    scroll.addEventListener(
      "wheel",
      (e) => {
        if (!e.shiftKey && Math.abs(e.deltaX) > Math.abs(e.deltaY)) return;
        const delta = e.shiftKey ? e.deltaY || e.deltaX : e.deltaY;
        if (!delta) return;
        const max = scroll.scrollWidth - scroll.clientWidth;
        const atStart = scroll.scrollLeft <= 0 && delta < 0;
        const atEnd = scroll.scrollLeft >= max - 1 && delta > 0;
        if (atStart || atEnd) return;
        e.preventDefault();
        scroll.scrollLeft += delta;
      },
      { passive: false },
    );
  }
  $("board").querySelectorAll(".tl-name-col[data-id], .tl-lane[data-id]").forEach((el) => {
    el.addEventListener("click", (e) => {
      if (e.target.closest("[data-who-pop]")) return;
      openTask(el.dataset.id);
    });
  });
  bindWhoPop($("board"));
  const zoomBox = $("board").querySelector(".tl-zoom");
  if (zoomBox) {
    zoomBox.addEventListener("click", (e) => {
      const btn = e.target.closest("button");
      if (!btn || btn.disabled) return;
      if (btn.classList.contains("tl-zoom-label")) {
        tlApplyZoom("normal");
        return;
      }
      const dir = btn.getAttribute("data-z");
      const at = TL_ZOOM_STEPS.indexOf(tlZoomStep());
      if (dir === "-" && at > 0) tlApplyZoom(TL_ZOOM_STEPS[at - 1]);
      if (dir === "+" && at >= 0 && at < TL_ZOOM_STEPS.length - 1) tlApplyZoom(TL_ZOOM_STEPS[at + 1]);
    });
  }
}

function bindNumStep(el, commit, step = 1) {
  const wrap = el.closest(".num-step");
  const bump = (dir) => stepDeskNum(el, dir, step);
  const hold = (btn, dir) => {
    if (!btn) return;
    let delay = 0;
    let repeat = 0;
    let held = false;
    const stop = () => {
      window.clearTimeout(delay);
      window.clearInterval(repeat);
      delay = 0;
      repeat = 0;
    };
    const start = (e) => {
      if (e.pointerType === "mouse" && e.button !== 0) return;
      e.preventDefault();
      e.stopPropagation();
      stop();
      held = true;
      bump(dir);
      try {
        btn.setPointerCapture(e.pointerId);
      } catch (_) {}
      delay = window.setTimeout(() => {
        repeat = window.setInterval(() => bump(dir), 80);
      }, 380);
    };
    const end = (e) => {
      e.preventDefault();
      e.stopPropagation();
      if (!held) return;
      held = false;
      stop();
      commit();
    };
    btn.addEventListener("pointerdown", start);
    btn.addEventListener("pointerup", end);
    btn.addEventListener("pointercancel", end);
    btn.addEventListener("click", (e) => {
      e.preventDefault();
      e.stopPropagation();
    });
  };
  hold(wrap?.querySelector(".num-step-up"), 1);
  hold(wrap?.querySelector(".num-step-down"), -1);
  wrap?.addEventListener("pointerdown", (e) => e.stopPropagation());
  wrap?.addEventListener("click", (e) => e.stopPropagation());
  el.addEventListener("click", (e) => e.stopPropagation());
  el.addEventListener("keydown", (e) => {
    if (e.key === "ArrowUp") {
      e.preventDefault();
      bump(1);
    } else if (e.key === "ArrowDown") {
      e.preventDefault();
      bump(-1);
    } else if (e.key === "Enter") {
      e.preventDefault();
      el.blur();
    }
  });
  el.addEventListener("change", commit);
}

function bindTimeEdits() {
  $("board").querySelectorAll(".shift-in").forEach((el) => {
    const commit = () => {
      const t = state.db.tasks.find((x) => x.id === el.dataset.id);
      if (!t) return;
      const shifts = parseShifts(el.value);
      if (shifts === null) {
        el.value = fmtDeskNum(t.shifts);
        toast("Shifts must be 0 or more");
        return;
      }
      if (shifts === Number(t.shifts)) return;
      const hours = hoursFromShifts(shifts);
      const hint = el.closest(".time-edit")?.querySelector("small");
      if (hint) hint.textContent = hours ? hours + "h" : "—";
      updateTask(
        t.id,
        {
          shifts,
          role: me().role,
          note: `${me().name} set ${shifts} shifts → ${hours} h`,
        },
        { quiet: true }
      );
    };
    bindNumStep(el, commit, 0.1);
  });
  $("board").querySelectorAll(".hours-in").forEach((el) => {
    const commit = () => {
      const t = state.db.tasks.find((x) => x.id === el.dataset.id);
      if (!t) return;
      const hours = parseShifts(el.value);
      if (hours === null) {
        el.value = fmtDeskNum(t.hours);
        toast("Hours must be 0 or more");
        return;
      }
      if (hours === Number(t.hours)) return;
      updateTask(
        t.id,
        {
          hours,
          role: me().role,
          note: `${me().name} set ${hours} billed hours`,
        },
        { quiet: true }
      );
    };
    bindNumStep(el, commit, 1);
  });
}

/** Client door display layer — internal keys unchanged; 6 labels only. */
function clientDoorPhase(t) {
  const key = isPlayables(t) ? playableStatusKey(t) : t.studioStatus || "new";
  if (key === "paused") return "paused";
  if (key === "cancelled") return "cancelled";
  if (key === "closed") return "done";
  if (key === "new" || key === "quote") return "start";
  if (key === "approve" || key === "clientart" || key === "preview") return "client";
  // Studio loops + Need Fixing (+ studio review) → WIP for the client.
  return "work";
}
function clientDoorMark(t) {
  const ph = clientDoorPhase(t);
  const map = {
    start: { cls: "ready", label: "Ready to Start" },
    work: { cls: "wip", label: "WIP" },
    client: { cls: "appr", label: "Client review" },
    done: { cls: "closed", label: "Closed" },
    paused: { cls: "paused", label: "On Pause" },
    cancelled: { cls: "cancelled", label: "Cancelled" },
  };
  const hit = map[ph] || map.work;
  return { cls: hit.cls, label: hit.label, title: hit.label };
}
const CLIENT_PHASE_ORDER = ["start", "work", "client", "done", "paused", "cancelled"];
function clientPhaseRank(t) {
  return CLIENT_PHASE_ORDER.indexOf(clientDoorPhase(t));
}
function statusMark(t) {
  // Clients and DL Hours see the six door labels. The studio board keeps the exact statuses.
  if (isClient()) return clientDoorMark(t);
  const key = isPlayables(t) ? playableStatusKey(t) : t.studioStatus || "new";
  const html = isPlayables(t) && playableInHtml(t);
  const title = statusText(key, t);
  return (
    {
      quote: { cls: "quote", label: "Quote", title },
      new: { cls: "ready", label: "Ready to Start", title },
      wip: {
        cls:
          isPlayables(t) && playableMdPending(t)
            ? "mdwip"
            : isPlayables(t) && playableStatusFrom(t) === "sfx"
              ? "sfx"
              : html
                ? "htmlwip"
                : "wip",
        label: isPlayables(t)
          ? playableMdPending(t)
            ? "WIP · MD"
            : playableStatusFrom(t) === "sfx"
              ? "WIP · SFX"
              : html
                ? "WIP · DEV"
                : "WIP · Art"
          : "WIP · MD",
        title,
      },
      revision: {
        cls: playableBothFix(t) ? "bothfix" : html ? "htmlfix" : "fix",
        label: isPlayables(t)
          ? playableBothFix(t)
            ? "Need Fixing · Art/HTML"
            : html
              ? "Need Fixing · HTML"
              : "Need Fixing · Art"
          : "Need Fixing",
        title,
      },
      tlcheck: { cls: "tlcheck", label: "TL Check", title },
      check: {
        cls:
          isPlayables(t) && html && playableStatusFrom(t) === "sfx"
            ? "check"
            : isPlayables(t) && html && String(t.programmerId || "").trim() && !playableDevDelivered(t)
              ? "htmlwip"
              : isPlayables(t) && !html && playableAdId(t) && !playableAdDelivered(t)
                ? "wip"
                : "check",
        label: isPlayables(t)
          ? html
            ? playableStatusFrom(t) === "sfx"
              ? "HTML · LP"
              : String(t.programmerId || "").trim() && !playableDevDelivered(t)
                ? "WIP · DEV"
                : "HTML · LP"
            : playableAdId(t) && !playableAdDelivered(t)
              ? "WIP · Art"
              : "Art · LP"
          : "Check",
        title,
      },
      done: {
        cls: "done",
        label: isPlayables(t) ? "Send · HTML" : isPlaytika(t) ? "Sent to LP" : "Ready to send",
        title,
      },
      approve: { cls: isPlayables(t) ? "senthtml" : "appr", label: isPlayables(t) ? "HTML · Client" : "Client", title },
      preview: { cls: "preview", label: "Preview · Client", title },
      finalize: { cls: "finalize", label: "Finalize · MD", title },
      sfx: { cls: "sfx", label: "Add SFX", title },
      sfxin: { cls: "sfxin", label: "SFX in", title },
      closed: { cls: "closed", label: "Closed", title },
      paused: { cls: "paused", label: "On Pause", title },
      cancelled: { cls: "cancelled", label: "Cancelled", title },
      clientart: { cls: "sentart", label: "Art · Client", title },
      finalart: { cls: "artok", label: "to DEV", title },
      artready: { cls: "artok", label: "to DEV", title },
      storyboard: { cls: "check", label: "Check", title },
      build: { cls: "artok", label: "to DEV", title },
      htmlready: { cls: "done", label: "Send · HTML", title },
    }[key] || { cls: "ready", label: "Ready to Start", title: STATUS.new.label }
  );
}
function excelStatus(t) {
  return statusMark(t);
}
function statusTonePill(tone) {
  // One visual language with Pipeline row pills (`.pill.status-*`).
  const map = {
    ready: "status-new",
    quote: "status-new",
    wip: "status-wip",
    htmlwip: "status-htmlwip",
    mdwip: "status-mdwip",
    fix: "status-revision",
    htmlfix: "status-htmlfix",
    bothfix: "status-bothfix",
    revision: "status-revision",
    tlcheck: "status-tlcheck",
    check: "status-check",
    done: "status-done",
    artok: "status-todev",
    final: "status-todev",
    todev: "status-todev",
    sentart: "status-sentart",
    senthtml: "status-senthtml",
    send: "status-senthtml",
    sent: "status-senthtml",
    appr: "status-approve",
    approve: "status-approve",
    preview: "status-preview",
    final: "status-finalize",
    finalize: "status-finalize",
    sfx: "status-sfx",
    sfxin: "status-sfxin",
    closed: "status-closed",
    paused: "status-paused",
    cancelled: "status-cancelled",
  };
  const key = String(tone || "");
  if (key.startsWith("status-")) return key;
  return map[key] || "status-new";
}
function statusChip(t) {
  const spec = statusMark(t);
  return `<span class="pill ${statusTonePill(spec.cls)}" data-tip="${escapeHtml(spec.title)}">${escapeHtml(spec.label)}</span>`;
}
function statusPillClass(t) {
  const key = isPlayables(t) ? playableStatusKey(t) : t.studioStatus || "new";
  if (isPlayables(t) && key === "approve") return "status-senthtml";
  if (isPlayables(t) && key === "clientart") return "status-sentart";
  if (isPlayables(t) && key === "wip" && playableMdPending(t)) return "status-mdwip";
  if (isPlayables(t) && key === "wip" && playableStatusFrom(t) === "sfx") return "status-sfx";
  if (isPlayables(t) && playableInHtml(t) && key === "wip") return "status-htmlwip";
  if (isPlayables(t) && playableBothFix(t) && key === "revision") return "status-bothfix";
  if (isPlayables(t) && playableInHtml(t) && key === "revision") return "status-htmlfix";
  return (STATUS[key] || STATUS.new).cls;
}
function rowHtml(t, mode, gap) {
  const gapCls = gap ? " status-gap" : "";
  const fixTint = (t.studioStatus || "") === "revision" ? " tint-fix" : "";
  const brief = t.docUrl
    ? `<a class="linkish pipe-link" href="${escapeHtml(t.docUrl)}" target="_blank" rel="noreferrer">Brief</a>`
    : t.brief
      ? `<span class="linkish pipe-link">text</span>`
      : "";
  const resultHref = taskLinkUrl(t);
  const result = resultHref
    ? `<a class="linkish pipe-link" href="${escapeHtml(resultHref)}" target="_blank" rel="noreferrer">Result</a>`
    : "";
  const links = [brief, result].filter(Boolean).join(" ");
  const flag = urgentMark(t);
  const nameTitle = escapeHtml((isUrgent(t) ? "URGENT · " : "") + t.name);
  const line = taskLine(t) || t.line || "";
  const lineBadge = line
    ? `<span class="line-badge line-${escapeHtml(line)}">${escapeHtml(line)}</span>`
    : "";
  const moneyCols = showBoardMoneyCols();
  const moneyCls = moneyCols ? " sl-money-cols" : "";
  const moneyCells = moneyCols
    ? `<div class="cell cell-quote">${quoteCellHtml(t)}</div><div class="cell cell-invoiced">${invoiceCellHtml(t)}</div><div class="cell cell-paid">${crewPayCellHtml(t)}</div>`
    : "";
    const hoursBit = (() => {
    if (isPlayables(t)) {
      const shown = isPerformer()
        ? hoursForPerson(t, me().id)
        : isFinance()
          ? playableDeskTotal(t)
          : playableCrewTotal(t);
      return shown ? `${fmtHour(shown)} h` : "";
    }
    if (isPlaytika(t)) {
      const people = hoursOf(t);
      return people ? `${fmtHour(people)} h` : "";
    }
    const hours = t.hours || hoursFromShifts(t.shifts || 0);
    if (canEditTime()) {
      return `<span class="time-edit">${deskNumInput("shift-in", t.id, t.shifts, `Shifts · hours = shifts × ${shiftHours()}`)}<small>${hours ? fmtHour(hours) + " h" : ""}</small></span>`;
    }
    return hours ? `${fmtHour(hours)} h` : "";
  })();
  const extraHours = !isPlayables(t);
  const parts = pipeTaskParts(t);
  const frozen = `<div class="frozen">
          <div class="cell name" data-tip="${nameTitle}">${flag}${state.view === "excel" ? `<span class="name-text">${escapeHtml(t.name)}</span>` : listNameHtml(t)}</div>
        </div>`;
  const statusMoney = moneyCols ? "" : moneyChipHtml(t);
  return `
    <div class="row ${mode}${moneyCls}${gapCls}${fixTint}${isUrgent(t) ? " is-urgent" : ""}${turnClass(t)}${isClosedTask(t) ? " is-closed" : ""}" data-id="${t.id}">
      ${frozen}
      <div class="meta">
        <div class="cell cell-status"><button type="button" class="pill ${statusPillClass(t)} status-pop-btn" data-id="${t.id}" data-status-pop="1">${statusText(t.studioStatus || "new", t)}</button>${statusMoney}</div>
        <div class="cell cell-due">${dueCell(t)}</div>
        ${seesClientWait() ? `<div class="cell cell-wait">${clientWaitCell(t)}</div>` : ""}
        <div class="cell cell-who">${whoCell(t)}</div>
        ${extraHours ? `<div class="cell cell-hours">${hoursBit}</div>` : ""}
        <div class="cell cell-links">${pipeResultHtml(t)}</div>
        ${moneyCells}
        <div class="cell cell-fill" aria-hidden="true"></div>
      </div>
    </div>`;
}

function statusChoices(task) {
  return statusActions(task);
}

function playableStatusKey(t) {
  const st = t?.studioStatus || "new";
  if (st === "finalart" || st === "build") return "artready";
  if (
    [
      "new",
      "wip",
      "check",
      "revision",
      "clientart",
      "artready",
      "done",
      "approve",
      "sfx",
      "sfxin",
      "closed",
      "paused",
      "cancelled",
    ].includes(st)
  )
    return st;
  if (st === "storyboard" || st === "tlcheck") return "check";
  if (st === "htmlready") return "done";
  return "new";
}
function playableStatusFrom(t) {
  const st = playableStatusKey(t);
  const log = [...(t?.statusLog || [])].reverse();
  for (const row of log) {
    if (!row || !row.to) continue;
    if (playableStatusKey({ studioStatus: row.to }) === st) {
      return playableStatusKey({ studioStatus: row.from || "new" });
    }
  }
  return "";
}
function playableStoryboardUrl(t) {
  return String(t?.storyboardUrl || "").trim();
}
function samePlayableLink(a, b) {
  const one = String(a || "").trim().replace(/\/+$/, "");
  const two = String(b || "").trim().replace(/\/+$/, "");
  return Boolean(one) && one === two;
}
function playableArtUrl(t) {
  const board = playableStoryboardUrl(t);
  if (board) return board;
  if (!playableInHtml(t)) return String(t?.resultUrl || "").trim();
  const result = String(t?.resultUrl || "").trim();
  const html = String(t?.htmlUrl || "").trim();
  if (result && !samePlayableLink(result, html)) return result;
  return "";
}
function playableHtmlUrl(t) {
  const board = playableStoryboardUrl(t);
  const draft = String(t?.htmlUrl || "").trim();
  if (!playableInHtml(t)) return draft;
  const result = String(t?.resultUrl || "").trim();
  if (result && !samePlayableLink(result, board)) return result;
  if (draft && !samePlayableLink(draft, board)) return draft;
  // Shared pack folder: art and HTML are the same URL — still show it under HTML.
  if (result || draft) return result || draft;
  return "";
}
function playableInHtml(t) {
  const st = playableStatusKey(t);
  const devOnly = !playableAdId(t) && String(t?.programmerId || "").trim();
  if (st === "closed" || st === "cancelled") return false;
  if (st === "paused") return Boolean(t?.playableHtml);
  if (st === "check") {
    if (t?.playableHtml || devOnly) return true;
    const handed = String(t?.handedBy || "").trim();
    const dev = String(t?.programmerId || "").trim();
    return Boolean(handed && dev && handed === dev);
  }
  if (devOnly && st !== "clientart") return true;
  if (["new", "clientart"].includes(st)) return false;
  // Add SFX / SFX in stay in the HTML loop (Sounds → DEV puts into build).
  if (["artready", "done", "approve", "sfx", "sfxin"].includes(st)) return true;
  if (st === "wip" || st === "revision") {
    // Explicit LP/DL chip (htmlWip / artBounce) wins over status-log history.
    if (t?.playableHtml === false) return false;
    if (t?.playableHtml === true) return true;
    const prev = playableStatusFrom(t);
    if (prev === "check") return Boolean(devOnly);
    if (["new", "clientart", "closed"].includes(prev)) return false;
    if (["artready", "done", "approve", "sfx", "sfxin"].includes(prev)) return true;
  }
  if (t?.playableHtml) return true;
  return false;
}
function playableSequenceUrl(t) {
  return String(t?.sequenceUrl || "").trim();
}
function playableSequenceReady(t) {
  return Boolean(t?.sequenceReady);
}
function playableMdPending(t) {
  // Pure gate: MD owns the card only while sequenceReady is false.
  // WIP · MD clears ready; Need Fixing · HTML must leave it true.
  if (!isPlayables(t) || !playableInHtml(t)) return false;
  if (!String(t?.motionId || "").trim()) return false;
  if (playableSequenceReady(t)) return false;
  const st = playableStatusKey(t);
  return ["revision", "wip", "new"].includes(st);
}
function playableAdDelivered(t) {
  if (!t?.handedToLp) return false;
  const ad = playableAdId(t);
  if (!ad) return true;
  return String(t.handedBy || "") === ad;
}
function playableDevDelivered(t) {
  if (!t?.handedToLp) return false;
  const dev = String(t.programmerId || "").trim();
  if (!dev) return true;
  return String(t.handedBy || "") === dev;
}
function playableTurnRole(t) {
  if (!isPlayables(t)) return "";
  const st = playableStatusKey(t);
  const html = playableInHtml(t);
  const ad = playableAdId(t);
  const dev = String(t.programmerId || "").trim();
  if (st === "closed" || st === "approve" || st === "clientart" || st === "paused" || st === "cancelled") return "";
  if (st === "sfx" || (st === "wip" && playableStatusFrom(t) === "sfx")) return ad ? "art_director" : "manager";
  if (st === "sfxin") return dev ? "programmer" : "manager";
  if (html) {
    if (playableMdPending(t)) return "designer";
    if (st === "done") return "manager";
    if (playableBothFix(t) && ad && !playableAdDelivered(t) && ["revision", "wip", "check"].includes(st)) {
      return "art_director";
    }
    if (st === "revision") return dev ? "programmer" : "manager";
    if (st === "artready" || st === "wip" || st === "new" || st === "check") {
      if (playableDevDelivered(t)) return "manager";
      return dev ? "programmer" : "manager";
    }
    return "";
  }
  if (!ad && dev) {
    if (st === "revision") return "programmer";
    if (["new", "wip"].includes(st)) return playableDevDelivered(t) ? "manager" : "programmer";
    if (st === "done" || st === "check") return "manager";
    return "";
  }
  if (st === "new" || st === "wip" || st === "revision") return ad ? "art_director" : "manager";
  if (st === "check") return ad && !playableAdDelivered(t) ? "art_director" : "manager";
  return "";
}
function playablePartOpen(t, role, personId) {
  if (!t) return false;
  const st = playableStatusKey(t);
  if (st === "closed" || st === "cancelled" || st === "paused") return false;
  if (role === "manager" || role === "finance") return true;
  const actor = String(personId || "");
  if (role === "art_director") {
    if (playableSfxWork(t)) return playableSfxActor(t, actor);
    if (String(playableAdId(t) || "") !== actor) return false;
    if (playableBothFix(t) && !playableAdDelivered(t) && ["revision", "wip", "check"].includes(st)) return true;
    if (playableInHtml(t) || ["approve", "clientart", "artready", "done", "sfxin"].includes(st)) return false;
    return ["new", "wip", "revision", "check"].includes(st);
  }
  if (role === "designer") {
    if (String(t.motionId || "") !== actor) return false;
    return playableMdPending(t);
  }
  if (role === "programmer") {
    if (String(t.programmerId || "") !== actor) return false;
    if (["approve", "closed", "cancelled", "paused", "clientart", "done"].includes(st)) return false;
    if (playableMdPending(t)) return false;
    if (playableInHtml(t)) return ["new", "wip", "revision", "artready", "check", "sfxin"].includes(st);
    return false;
  }
  return false;
}
function isBoardActive(t) {
  // Pipeline dimming: only Closed is inactive. Preview / Client / Pause / etc. stay active.
  if (!t) return false;
  const st = isPlayables(t) ? playableStatusKey(t) : String(t.studioStatus || "new");
  return st !== "closed";
}
function isActiveForMe(t) {
  // Kept for seat-open checks; board active/inactive uses isBoardActive (Closed only).
  if (!t || isClient()) return false;
  if (!isBoardActive(t)) return false;
  const role = me().role;
  const id = String(me().id || "");
  if (isPlayables(t)) return playablePartOpen(t, role, id);
  if (role === "manager" || role === "finance") return true;
  const mine = String(t.assigneeId || "") === id;
  const st = t.studioStatus || "new";
  if (role === "designer") return mine;
  if (role === "teamlead") {
    if (st === "tlcheck") return true;
    return mine;
  }
  return false;
}
function turnClass(t) {
  return isBoardActive(t) ? " is-turn" : " is-wait";
}
function playableDevUnlocked(t) {
  const st = playableStatusKey(t);
  if (!playableAdId(t)) return true;
  if (String(t?.programmerId || "").trim()) return true;
  return ["artready", "done", "approve", "closed"].includes(st);
}
function playableHandoffStatus(role, t) {
  const st = playableStatusKey(t);
  const html = playableInHtml(t);
  if (role === "art_director") {
    // Sounds in Drive · Sounds — AD signals DEV with SFX in (no link paste).
    if (st === "sfx" || (st === "wip" && playableStatusFrom(t) === "sfx")) return "sfxin";
    if (html && !playableBothFix(t)) return "";
    if (["new", "wip", "revision"].includes(st)) return "check";
    if (playableAdDelivered(t)) return "";
    return "";
  }
  if (role === "designer") {
    if (playableMdPending(t) && ["new", "wip", "revision"].includes(st)) return "check";
    return "";
  }
  if (role === "programmer") {
    if (playableMdPending(t)) return "";
    if (st === "sfxin") return "check";
    if (st === "wip" && playableStatusFrom(t) === "sfxin") return "check";
    if (["artready", "wip", "revision"].includes(st) && html) return "check";
    // After MD Send to DEV the card sits on check — DEV still Send to LP (handed).
    if (st === "check" && html && !playableDevDelivered(t)) return "check";
    if (!playableAdId(t) && ["new", "wip", "revision"].includes(st)) return "check";
    return "";
  }
  return "";
}
function playableNextStatuses(role, t) {
  const st = playableStatusKey(t);
  const hasAd = Boolean(playableAdId(t));
  const html = playableInHtml(t);
  if (role === "manager" || role === "finance") {
    return PLAY_OPS_STATUSES.slice();
  }
  if (role === "art_director") {
    if (st === "sfx") return ["wip"];
    if (st === "wip" && playableStatusFrom(t) === "sfx") return [];
    if (playableBothFix(t) && !playableAdDelivered(t) && ["revision", "check", "wip"].includes(st)) {
      return st === "wip" ? [] : ["wip"];
    }
    if (html || !hasAd) return [];
    if (st === "check" && !playableAdDelivered(t)) return ["wip"];
    return (
      {
        new: ["wip"],
        revision: ["wip"],
      }[st] || []
    );
  }
  if (role === "designer") {
    if (!playableMdPending(t)) return [];
    if (st === "revision" || st === "new") return ["wip"];
    return [];
  }
  if (role === "programmer") {
    if (playableMdPending(t)) return [];
    if (st === "sfxin") return ["wip"];
    if (st === "artready") return ["wip"];
    if (st === "check" && (html || !hasAd || playableDevDelivered(t))) return ["wip"];
    if (!hasAd && st === "new") return ["wip"];
    if (st === "revision" && (html || !hasAd)) return ["wip"];
    return [];
  }
  return [];
}
function playableLpChoices(t) {
  // LP / DL ops override: full Playables grid (order is fixed in openStatusPop).
  // Add SFX / SFX in are SuperPlay-only — Slotomania keeps HTML · Client → Closed.
  return PLAY_OPS_STATUSES.filter((key) => (key !== "sfx" && key !== "sfxin") || clientOf(t) === "superplay");
}
function playableLpPopLayout() {
  // Pipeline order, Art|HTML pairs side by side. Fixed-size chips — no stretch.
  // Labels: WIP stays; wait states = WHAT · WHO (LP / Client).
  return [
    [
      { key: "new", label: "Ready to Start" },
      { key: "wip", label: "WIP · Art", artBounce: true },
    ],
    [
      { key: "wip", label: "WIP · MD", mdWip: true },
      { key: "wip", label: "WIP · DEV", htmlWip: true },
    ],
    [
      { key: "check", label: "Art · LP", artBounce: true },
      { key: "check", label: "HTML · LP", htmlWip: true },
    ],
    [
      { key: "clientart", label: "Art · Client" },
      { key: "approve", label: "HTML · Client" },
    ],
    [
      { key: "sfx", label: "Add SFX" },
      { key: "sfxin", label: "SFX in" },
    ],
    [
      { key: "revision", label: "Need Fixing · Art", artBounce: true },
      { key: "revision", label: "Need Fixing · HTML", htmlWip: true },
    ],
    [{ key: "revision", label: "Need Fixing · Art/HTML", bothFix: true }],
    [
      { key: "artready", label: "to DEV" },
      { key: "done", label: "Send · HTML" },
    ],
    [
      { key: "closed", label: "Closed" },
      { key: "paused", label: "On Pause" },
    ],
    [{ key: "cancelled", label: "Cancelled" }],
  ];
}
function playableStatusActions(task) {
  // Seated AD / DEV / MD get in-card status chips (same as status pop) so the
  // next step is obvious — especially Add SFX → WIP · SFX / SFX in.
  if (!task || canOps()) return [];
  const role = me().role;
  if (role === "art_director" && !playableAdMaySetStatus(task)) return [];
  if (role === "programmer" && String(task.programmerId || "") !== String(me().id)) return [];
  if (role === "designer" && String(task.motionId || "") !== String(me().id)) return [];
  if (!["art_director", "programmer", "designer"].includes(role)) return [];
  const keys = [];
  const add = (key) => {
    if (!key || keys.includes(key)) return;
    keys.push(key);
  };
  playableNextStatuses(role, task).forEach(add);
  const hand = playableHandoffStatus(role, task);
  if (hand && (hand === "notify" || hand !== playableStatusKey(task) || handoffLeavesStatus(task, hand))) add(hand);
  return keys;
}
function statusPopChoices(t) {
  if (!t) return [];
  const keys = [];
  const add = (key) => {
    if (!key || keys.includes(key)) return;
    keys.push(key);
  };
  if (isPlayables(t)) {
    if (canOps()) {
      // Parity with MGX: Send to client on the pop when the card is actually sendable.
      if (isSendable(t)) add(SEND_CLIENT);
      playableLpChoices(t).forEach(add);
      return keys;
    }
    const role = me().role;
    if (role === "art_director" && !playableAdMaySetStatus(t)) {
      return [];
    }
    if (role === "programmer" && String(t.programmerId || "") !== String(me().id)) return [];
    if (role === "designer" && String(t.motionId || "") !== String(me().id)) return [];
    playableNextStatuses(role, t).forEach(add);
    const hand = playableHandoffStatus(role, t);
    // Same-key handoff (DEV Send to LP while already on check after MD) still needs the action.
    if (hand && (hand === "notify" || hand !== playableStatusKey(t) || handoffLeavesStatus(t, hand))) add(hand);
    return keys;
  }
  // Playtika Preview · Client → LP next step is Finalize · MD (put it first so the pop is obvious).
  if (canOps() && isPlaytika(t) && (t.studioStatus || "") === "preview") {
    add("finalize");
  }
  // LP/DL: full board vocabulary (override), plus Send preview / Send to client when ball is with LP.
  if (canOps() && (t.studioStatus || "new") === "done") {
    if (isPlaytika(t) && !isPlayables(t)) add(SEND_PREVIEW);
    add(SEND_CLIENT);
  }
  statusActions(t)
    .filter((key) => key !== (t.studioStatus || "new"))
    .forEach(add);
  add(handoffStatus(t));
  return keys;
}
function statusPopWaitReason(t) {
  if (!t || canOps()) return "";
  if (!isPlayables(t)) return "";
  const role = me().role;
  const id = String(me().id || "");
  if (role === "programmer" && String(t.programmerId || "") === id) {
    if (playableMdPending(t)) {
      const md = person(t.motionId);
      return `Waiting for ${md ? displayName(md) : "MD"} — sequence, then Send to DEV`;
    }
    if (!playableInHtml(t)) return "Art is still in progress. HTML starts after LP taps to DEV.";
    const st = playableStatusKey(t);
    if (st === "done") return "Waiting for LP — Send · HTML or Need Fixing.";
    if (st === "approve") return "Already with the client. LP sets Need Fixing if they bounce.";
    if (st === "clientart") return "Art · Client — waiting on the client / LP.";
    if (["closed", "paused", "cancelled"].includes(st)) return "Only LP / DL can leave this status.";
  }
  if (role === "art_director" && (playableAdMaySetStatus(t) || String(playableAdId(t) || "") === id || playableSfxActor(t, id))) {
    const st = playableStatusKey(t);
    if (playableSfxWork(t)) return "";
    if (st === "sfxin") return "SFX in — DEV puts sound into HTML.";
    // AD help on art loop: only the lead AD moves art status.
    if (String(playableAdId(t) || "") !== id) {
      return "Art status is with the lead AD on this card. On Add SFX you can move sound.";
    }
    if (playableInHtml(t) && !playableBothFix(t)) return "HTML loop — AD status is with LP / DEV.";
    if (["approve", "clientart", "closed", "paused", "cancelled", "done", "artready"].includes(st)) {
      return "Only LP / DL moves this status from here.";
    }
  }
  if (role === "designer" && String(t.motionId || "") === id) {
    if (playableMdPending(t)) return "";
    const st = playableStatusKey(t);
    // Only when MD was explicitly parked (WIP · MD) and then cleared — not every seated card.
    if (playableInHtml(t) && st === "wip" && !playableSequenceReady(t) && String(t.sequenceUrl || "").trim()) {
      return "Sequence already with DEV. LP taps WIP · MD if you must redo it.";
    }
  }
  return "";
}
function canUseStatusPop(t) {
  // Always a status control. Empty next-step still opens the sheet (wait / no-step),
  // never falls through to open the task card.
  return Boolean(t);
}
function statusActionLabel(t, key) {
  // Handoff action = Send to LP; board state after that = Sent to LP (never bare Done on Playtika).
  if (key === SEND_CLIENT) return "Send to client";
  if (key === SEND_PREVIEW) return "Send preview";
  const hand = handoffStatus(t);
  if (hand && key === hand && handoffLabel(t)) return handoffLabel(t);
  if (key === "notify") return handoffLabel(t) || "Send to LP";
  if (key === "check" && !canOps() && hand === "check") return handoffLabel(t) || "Send to LP";
  if (key === "tlcheck" && !canOps()) return "Send to TL";
  if (key === "done" && isPlaytika(t) && !isPlayables(t) && !canOps()) return "Send to LP";
  // Probe label for WIP · SFX when AD leaves Add SFX (statusText needs from=sfx on the card).
  if (key === "wip" && isPlayables(t) && playableStatusKey(t) === "sfx") return "WIP · SFX";
  if (key === "sfxin") return "SFX in";
  return statusText(key, t);
}
function statusPopLabel(t, key) {
  return statusActionLabel(t, key);
}
function popHasLink(t) {
  if (state.openId === t?.id) {
    const typed = $("stResult")?.value || $("stHtml")?.value || "";
    if (hrefOf(typed || (isPlayables(t) && playableInHtml(t) ? playableHtmlUrl(t) : t.resultUrl || t.htmlUrl || ""))) return true;
  }
  return Boolean(taskLinkUrl(t));
}
function statusActions(task) {
  const role = me().role;
  const cur = task?.studioStatus || "new";
  if (isPlayables(task)) return playableStatusActions(task);
  const mine = String(task?.assigneeId || "") === String(me().id);
  const pt = isPlaytika(task);
  if (role === "designer") {
    // Waiting on LP / client / pause — MD does not leave these alone.
    if (!mine || ["approve", "preview", "closed", "paused", "cancelled"].includes(cur)) return [];
    // Playtika: no TL — WIP · MD, Send to LP, or Preview · Client (MD may set preview himself).
    // From Finalize · MD Sergey starts with WIP · MD himself (LP never sets WIP).
    // From Sent to LP he can still flip to Preview · Client if that pass is the preview.
    if (pt) {
      if (cur === "finalize") return ["wip"];
      if (cur === "done") return ["wip", "preview"];
      return ["wip", "done", "preview"];
    }
    // MGX: MD may pull TL Check back to WIP if they spotted a fix before TL acts.
    if (cur === "tlcheck") return ["wip", "tlcheck"];
    return ["wip", "tlcheck"];
  }
  if (role === "teamlead") {
    // Playtika has no TL seat — Team Lead actions stay SuperPlay-only.
    if (pt) return [];
    // Only LP/DL leave Pause / Cancelled / Client / Closed.
    if (["approve", "closed", "paused", "cancelled"].includes(cur)) return [];
    const out = [];
    if (mine && !["done", "tlcheck"].includes(cur)) {
      out.push("wip", "tlcheck");
    }
    if (cur === "tlcheck") {
      out.push("revision", "tlcheck", "done");
    }
    return out;
  }
  if (role === "manager" || role === "finance") {
    // LP/DL override: every status on this board. Playtika has no TL Check.
    return pt ? PT_OPS_STATUSES.slice() : MGX_OPS_STATUSES.slice();
  }
  return [];
}

function statusButtonDisabled(task, key, opts) {
  const on = (task.studioStatus || "new") === key;
  if (opts.locked) return true;
  if (!opts.canEdit) return true;
  if (on) return true;
  // LP/DL override: any status, any month, link optional.
  if (canOps()) return !canSetStatus(key, task);
  if (isPlayables(task)) {
    if ((key === "done" || key === "check") && !hasResultLink(task, opts.typedResult)) return true;
    return !canSetStatus(key, task);
  }
  if (isPlaytika(task)) {
    if ((key === "done" || key === "preview") && !hasResultLink(task, opts.typedResult)) return true;
    return !canSetStatus(key, task);
  }
  if (key === "tlcheck" && !hasResultLink(task, opts.typedResult)) return true;
  if (key === "done" && !hasResultLink(task, opts.typedResult)) return true;
  if (key === "done" && task.studioStatus !== "tlcheck") return true;
  return !canSetStatus(key, task);
}

function statusButtonsHtml(t, canEdit, lockedStatus) {
  const current = t.studioStatus || "new";
  const opts = { canEdit, locked: lockedStatus };
  let keys = statusActions(t);
  // Playtika Preview · Client: surface Finalize · MD first in the chip row.
  if (isPlaytika(t) && !isPlayables(t) && current === "preview" && keys.includes("finalize")) {
    keys = ["finalize", ...keys.filter((k) => k !== "finalize")];
  }
  if (!keys.length) {
    return `<input type="hidden" id="stStatus" value="${escapeHtml(current)}" />
    <p class="status-hint" id="stDoneHint"></p>`;
  }
  const htmlLoop = isPlayables(t) && playableInHtml(t);
  const paintBtn = (key, label, { artBounce = false, htmlWip = false, bothFix = false, on = false } = {}) => {
    const probe = {
      ...t,
      studioStatus: key,
      playableHtml: artBounce && !bothFix ? false : htmlWip || bothFix ? true : t.playableHtml,
      playableBothFix: bothFix && key === "revision",
    };
    const mark = statusMark(probe);
    const disabled = on || (!(artBounce || htmlWip || bothFix) && statusButtonDisabled(t, key, opts));
    const bounce = artBounce ? ` data-art-bounce="1"` : "";
    const htmlFlag = htmlWip ? ` data-html-wip="1"` : "";
    const bothFlag = bothFix ? ` data-both-fix="1"` : "";
    return `<button type="button" class="status-btn st-${mark.cls} ${on ? "is-on" : "is-off"}" data-status="${key}"${bounce}${htmlFlag}${bothFlag} aria-pressed="${on ? "true" : "false"}" ${disabled ? "disabled" : ""}>${escapeHtml(label)}</button>`;
  };
  const buttons = keys
    .map((key) => {
      if (key === "revision" && isPlayables(t) && canOps()) {
        const curRev = current === "revision";
        const bothOn = curRev && playableBothFix(t);
        const htmlOn = curRev && htmlLoop && !bothOn;
        const artOn = curRev && !htmlLoop && !bothOn;
        return (
          paintBtn("revision", "Need Fixing · HTML", { htmlWip: true, on: htmlOn }) +
          paintBtn("revision", "Need Fixing · Art", { artBounce: true, on: artOn }) +
          paintBtn("revision", "Need Fixing · Art/HTML", { bothFix: true, on: bothOn })
        );
      }
      const on = current === key;
      return paintBtn(key, statusActionLabel(t, key), { on });
    })
    .join("");
  return `<div class="status-btns" role="group" aria-label="Status">${buttons}</div>
    <input type="hidden" id="stStatus" value="${escapeHtml(current)}" />
    <p class="status-hint" id="stDoneHint"></p>`;
}

let whoPopTimer = 0;
let whoPopId = "";
let whoPopPinned = false;
let namePopId = "";
function closeNamePop() {
  namePopId = "";
  $("namePop")?.classList.remove("show");
}
function openNamePop(t, anchor) {
  const pop = $("namePop");
  if (!pop || !t || !anchor) return;
  closeWhoPop();
  closeStatusPop();
  namePopId = t.id;
  pop.textContent = t.name || "";
  pop.classList.add("show");
  const r = anchor.getBoundingClientRect();
  const w = pop.offsetWidth || 200;
  const h = pop.offsetHeight || 40;
  let left = r.left;
  let top = r.bottom + 6;
  if (left + w > window.innerWidth - 8) left = Math.max(8, window.innerWidth - w - 8);
  if (left < 8) left = 8;
  if (top + h > window.innerHeight - 8) top = Math.max(8, r.top - h - 6);
  pop.style.left = `${Math.round(left)}px`;
  pop.style.top = `${Math.round(top)}px`;
}
function bindNamePop(root) {
  (root || document).querySelectorAll("[data-name-pop]").forEach((el) => {
    if (el.dataset.nameBound === "1") return;
    el.dataset.nameBound = "1";
    el.addEventListener("click", (e) => {
      e.preventDefault();
      e.stopPropagation();
      const t = state.db?.tasks?.find((row) => row.id === el.dataset.namePop);
      if (!t) return;
      if (namePopId === t.id && $("namePop")?.classList.contains("show")) {
        closeNamePop();
        return;
      }
      openNamePop(t, el);
    });
  });
}
function closeWhoPop() {
  clearTimeout(whoPopTimer);
  whoPopPinned = false;
  whoPopId = "";
  $("whoPop")?.classList.remove("show");
}
function fillWhoPop(t) {
  const box = $("whoPopList");
  if (!box) return;
  const title = $("whoPopTitle");
  if (title) title.textContent = `People on ${pipeTaskParts(t).title}`;
  box.replaceChildren();
  whoIds(t).forEach((id) => {
    const p = person(id);
    const name = p ? displayName(p) : id;
    const role = p ? jobMeta(p).title : "";
    const row = document.createElement("div");
    row.className = "who-pop-row";
    row.innerHTML = `${avatarHtml(p, name)}<span class="who-pop-copy"><strong>${escapeHtml(name)}</strong>${role ? `<small>${escapeHtml(role)}</small>` : ""}</span>`;
    box.appendChild(row);
  });
}
function placeWhoPop(anchor) {
  const pop = $("whoPop");
  if (!pop || !anchor) return;
  pop.classList.add("show");
  const r = anchor.getBoundingClientRect();
  const w = pop.offsetWidth;
  const h = pop.offsetHeight;
  const gap = 6;
  // Under the avatars, right edge aligned with the avatars.
  let left = r.right - w;
  let top = r.bottom + gap;
  if (left < 8) left = 8;
  if (left + w > window.innerWidth - 8) left = Math.max(8, window.innerWidth - w - 8);
  if (top + h > window.innerHeight - 8) top = Math.max(8, r.top - h - gap);
  if (top < 8) top = 8;
  pop.style.left = `${Math.round(left)}px`;
  pop.style.top = `${Math.round(top)}px`;
}
function openWhoPop(t, anchor, pinned) {
  if (!t || !whoIds(t).length) return;
  closeStatusPop();
  closeNamePop();
  whoPopId = t.id;
  whoPopPinned = Boolean(pinned);
  fillWhoPop(t);
  placeWhoPop(anchor);
}
function bindWhoPop(root) {
  (root || document).querySelectorAll("[data-who-pop]").forEach((el) => {
    if (el.dataset.whoBound === "1") return;
    el.dataset.whoBound = "1";
    const taskOf = () => state.db?.tasks?.find((row) => row.id === el.dataset.whoPop);
    el.addEventListener("mouseenter", () => {
      if (isPhone() || whoPopPinned) return;
      clearTimeout(whoPopTimer);
      whoPopTimer = setTimeout(() => {
        const t = taskOf();
        if (t) openWhoPop(t, el, false);
      }, 220);
    });
    el.addEventListener("mouseleave", (e) => {
      if (whoPopPinned) return;
      if (e.relatedTarget && $("whoPop")?.contains(e.relatedTarget)) return;
      clearTimeout(whoPopTimer);
      whoPopTimer = setTimeout(closeWhoPop, 80);
    });
    el.addEventListener("click", (e) => {
      e.preventDefault();
      e.stopPropagation();
      const t = taskOf();
      if (!t) return;
      if (whoPopPinned && whoPopId === t.id) {
        closeWhoPop();
        return;
      }
      openWhoPop(t, el, true);
    });
  });
}

let statusPopFromEl = null;
let statusPopSkipPillClick = false;
function clearStatusPopAnchor() {
  const bg = $("statusPopBg");
  const pop = bg?.querySelector(".status-pop");
  bg?.classList.remove("is-anchored", "is-sheet", "is-next-step");
  if (pop) {
    pop.style.left = "";
    pop.style.top = "";
  }
}
function statusPopNodeFromEvent(e) {
  const bg = $("statusPopBg");
  const pop = bg?.querySelector(".status-pop");
  let node = e.target;
  if (!bg || !(node instanceof Node)) return null;
  // Anchored backdrop lets the click through; the sheet backdrop is the target.
  // Pierce the sheet so a second click on the same pill can stay closed.
  if (node === bg || (bg.contains(node) && !(pop && pop.contains(node)))) {
    const prev = bg.style.pointerEvents;
    bg.style.pointerEvents = "none";
    node = document.elementFromPoint(e.clientX, e.clientY) || node;
    bg.style.pointerEvents = prev;
  }
  return node instanceof Element ? node : node?.parentElement || null;
}
function onStatusPopOutsidePointerDown(e) {
  const bg = $("statusPopBg");
  if (!bg || !bg.classList.contains("show")) return;
  if (e.pointerType === "mouse" && e.button !== 0) return;
  const pop = bg.querySelector(".status-pop");
  if (pop && e.target instanceof Node && pop.contains(e.target)) return;
  const under = statusPopNodeFromEvent(e);
  const pill = under?.closest?.("[data-status-pop]");
  statusPopSkipPillClick = Boolean(pill && statusPopFromEl && pill === statusPopFromEl);
  closeStatusPop();
}
function closeStatusPop(opts = {}) {
  const bg = $("statusPopBg");
  if (!bg) return;
  const pop = bg.querySelector(".status-pop");
  const hide = () => {
    releaseChromePointer();
    if (window.Feel) {
      const done = Feel.close(bg, false);
      if (done && typeof done.then === "function") done.finally(clearStatusPopAnchor);
      else clearStatusPopAnchor();
    } else {
      bg.classList.remove("show");
      clearStatusPopAnchor();
    }
  };
  if (!opts.fromSheet && isPhone() && pop?.classList.contains("is-open") && window.LG?.sheet) {
    LG.sheet.close(pop, hide);
    return;
  }
  hide();
}
function placeStatusPop(anchor) {
  const bg = $("statusPopBg");
  const pop = bg?.querySelector(".status-pop");
  if (!bg || !pop || !anchor) return;
  bg.classList.add("is-anchored");
  const r = anchor.getBoundingClientRect();
  const w = pop.offsetWidth || 400;
  const h = pop.offsetHeight || 200;
  const gap = 8;
  let left = r.left; // left edge = pill left edge
  let top = r.bottom + gap;
  if (left + w > window.innerWidth - 8) left = Math.max(8, window.innerWidth - w - 8);
  if (left < 8) left = 8;
  if (top + h > window.innerHeight - 8) top = Math.max(8, r.top - h - gap);
  pop.style.left = `${Math.round(left)}px`;
  pop.style.top = `${Math.round(top)}px`;
}
function handoffLeavesStatus(t, key) {
  if (!key || key === "notify") return true;
  const cur = isPlayables(t) ? playableStatusKey(t) : t.studioStatus || "new";
  return key === cur;
}
async function pickStatusFromPop(t, key, opts) {
  if (window.Feel) Feel.select();
  closeStatusPop();
  const sameProbe = {
    ...t,
    studioStatus: key === SEND_CLIENT ? "approve" : key === SEND_PREVIEW ? "preview" : key === "notify" ? "check" : key,
    playableHtml: opts?.artBounce && !opts?.bothFix ? false : opts?.mdWip || opts?.htmlWip || opts?.bothFix ? true : t.playableHtml,
    playableBothFix: Boolean(opts?.bothFix && key === "revision"),
    sequenceReady: opts?.mdWip || opts?.bothFix ? false : opts?.htmlWip && key === "wip" ? true : t.sequenceReady,
    motionId: opts?.mdWip ? t.motionId || "__md__" : t.motionId,
  };
  if (isPhone() && statusMark(sameProbe).label === statusMark(t).label) return;
  if (key === SEND_CLIENT || key === SEND_PREVIEW) {
    if (!canOps()) {
      toast("Only Line Producer can send to the client");
      return;
    }
    if (!isSendable(t)) {
      toast(
        isPlayables(t)
          ? "Send to client needs Art · LP / HTML · LP / Send · HTML and the right link"
          : isPlaytika(t)
            ? "Send needs Sent to LP and a result link"
            : "Send to client needs Ready to send and a result link",
      );
      return;
    }
    if (key === SEND_PREVIEW && !(isPlaytika(t) && !isPlayables(t))) {
      toast("Send preview is Playtika only");
      return;
    }
    await sendToClient([t.id], { preview: key === SEND_PREVIEW });
    return;
  }
  const flags = opts && typeof opts === "object" ? opts : { artBounce: Boolean(opts) };
  const artBounce = Boolean(flags.artBounce);
  const mdWip = Boolean(flags.mdWip);
  const htmlWip = Boolean(flags.htmlWip);
  const bothFix = Boolean(flags.bothFix);
  // Prefer the live Who · hours select — MD is not autosaved until change/writeAssign.
  const liveMotion = String(($("stMotion")?.value || t.motionId || "")).trim();
  if (mdWip && !liveMotion) {
    toast("Assign MD in Who · hours first");
    return;
  }
  const hand = handoffStatus(t);
  const isHand = key === "notify" || (Boolean(hand) && key === hand);
  const toDev = isHand && handoffLabel(t) === "Send to DEV";
  const toSfxIn = isHand && handoffLabel(t) === "SFX in";
  if (toDev) {
    const seq = hrefOf($("stSequence")?.value || t.sequenceUrl || "");
    if (!seq) {
      toast("Paste the sequence link, then Send to DEV");
      return;
    }
    if (state.openId === t.id && typeof state.commitCard === "function") {
      state.commitCard({ fromChip: true, status: key, handed: false, sequenceUrl: seq });
      return;
    }
    await updateTask(
      t.id,
      {
        studioStatus: key,
        sequenceUrl: seq,
        role: me().role,
        fromStatus: t.studioStatus || "new",
        note: `${me().name} sent the sequence to DEV`,
      },
      { quiet: true },
    );
    return;
  }
  if (toSfxIn) {
    // Sounds folder — no link paste. Signal DEV, not LP handoff.
    if (state.openId === t.id && typeof state.commitCard === "function") {
      paintStatusButtons(key);
      state.commitCard({ fromChip: true, status: key, handed: false });
      return;
    }
    await updateTask(
      t.id,
      {
        studioStatus: key,
        role: me().role,
        fromStatus: t.studioStatus || "new",
        note: `${me().name} marked SFX in`,
      },
      { toast: "SFX in" },
    );
    return;
  }
  if (isHand && !popHasLink(t)) {
    toast(handoffLabel(t) === "Send to TL" ? "Paste the link, then Send to TL" : "Paste the link, then Send to LP");
    return;
  }
  // Link gates on the board pop (same as drawer chips). Without these the chip paints
  // optimistically, server 400s, and long-poll snaps the status back.
  if (
    key === "preview" &&
    isPlaytika(t) &&
    !isPlayables(t) &&
    !canOps() &&
    !popHasLink(t)
  ) {
    toast("Paste the result link before Preview · Client");
    return;
  }
  if (key === "done" && isPlaytika(t) && !isPlayables(t) && !canOps() && !popHasLink(t)) {
    toast("Paste the result link, then Send to LP");
    return;
  }
  if (key === "tlcheck" && !isPlaytika(t) && !isPlayables(t) && !canOps() && !popHasLink(t)) {
    toast("Paste the result link before TL Check");
    return;
  }
  if (state.openId === t.id && typeof state.commitCard === "function") {
    if (isHand && handoffLeavesStatus(t, key)) {
      await state.commitCard({ fromChip: true, handed: true, notifyLp: true });
      return;
    }
    if (isHand) {
      paintStatusButtons(key === "notify" ? t.studioStatus || "new" : key);
      await state.commitCard({ fromChip: true, status: key, handed: true });
      return;
    }
    paintStatusButtons(key);
    await state.commitCard({ fromChip: true, status: key, artBounce, mdWip, htmlWip, bothFix });
    return;
  }
  if (isHand) {
    const toTl = handoffLabel(t) === "Send to TL";
    const patch = { role: me().role, handed: true, fromStatus: t.studioStatus || "new" };
    if (!handoffLeavesStatus(t, key)) patch.studioStatus = key;
    await updateTask(
      t.id,
      {
        ...patch,
        note: toTl ? `${me().name} handed the file to TL` : `${me().name} handed the link to LP`,
      },
      { quiet: true },
    );
    return;
  }
  const patch = { studioStatus: key, role: me().role, fromStatus: t.studioStatus || "new" };
  if (artBounce) patch.artBounce = true;
  if (mdWip) patch.mdWip = true;
  if (htmlWip) patch.htmlWip = true;
  if (bothFix) patch.bothFix = true;
  // Carry a freshly typed result link from the open card so Preview · Client does not
  // race the autosave and bounce back to WIP · MD.
  if (state.openId === t.id && $("stResult")) {
    const typed = String($("stResult").value || "").trim();
    if (typed) patch.resultUrl = typed;
  }
  const probe = {
    ...t,
    studioStatus: key,
    playableHtml: artBounce && !bothFix ? false : htmlWip || mdWip || bothFix ? true : t.playableHtml,
    playableBothFix: bothFix && key === "revision",
    sequenceReady: mdWip || bothFix ? false : htmlWip && key === "wip" ? true : t.sequenceReady,
    motionId: mdWip ? t.motionId || "__md__" : t.motionId,
  };
  const label = bothFix && key === "revision"
    ? "Need Fixing · Art/HTML"
    : mdWip
    ? "WIP · MD"
    : htmlWip && key === "wip"
      ? "WIP · DEV"
      : htmlWip && key === "check"
        ? "HTML · LP"
        : htmlWip && key === "revision"
          ? "Need Fixing · HTML"
          : artBounce && key === "wip"
            ? "WIP · Art"
            : artBounce && key === "check"
              ? "Art · LP"
              : artBounce && key === "revision"
                ? "Need Fixing · Art"
                : key === "done" && isPlayables(t)
                  ? "Send · HTML"
                  : key === "approve" && isPlayables(t)
                    ? "HTML · Client"
                    : key === "clientart"
                      ? "Art · Client"
                      : statusText(key, probe);
  // Optimistic board pill so a slow desk round-trip cannot look like a no-op.
  const row = state.db?.tasks?.find((x) => x.id === t.id);
  const prevStatus = row ? row.studioStatus : null;
  const prevHtml = row ? row.playableHtml : null;
  const prevSeq = row ? row.sequenceReady : null;
  const prevBoth = row ? row.playableBothFix : null;
  if (row) {
    row.studioStatus = key;
    if (bothFix && key === "revision") {
      row.playableHtml = true;
      row.playableBothFix = true;
      if (String(row.motionId || "").trim()) row.sequenceReady = true;
    } else if (artBounce) {
      row.playableHtml = false;
      row.playableBothFix = false;
    }
    if (htmlWip) {
      row.playableHtml = true;
      row.playableBothFix = false;
      if (key === "wip") row.sequenceReady = true;
    }
    if (mdWip) {
      row.playableHtml = true;
      row.playableBothFix = false;
      row.sequenceReady = false;
    }
    render();
  }
  const ok = await updateTask(
    t.id,
    { ...patch, note: `${me().name} set ${label}` },
    { quiet: true },
  );
  if (ok !== false) {
    toastStatusSaved(label, async () => {
      const back = {
        studioStatus: prevStatus,
        fromStatus: key,
        role: me().role,
      };
      if (prevHtml != null) back.playableHtml = prevHtml;
      if (prevSeq != null) back.sequenceReady = prevSeq;
      if (prevBoth != null) back.playableBothFix = prevBoth;
      await updateTask(t.id, back, { quiet: true });
    });
  }
  // Failed save with no state in the body left the optimistic Preview · Client chip up
  // until the next poll restored WIP · MD — felt like the status "auto-changed".
  if (ok === false && row && prevStatus != null) {
    const live = state.db?.tasks?.find((x) => x.id === t.id);
    if (live && live.studioStatus === key) {
      live.studioStatus = prevStatus;
      if (prevHtml != null) live.playableHtml = prevHtml;
      if (prevSeq != null) live.sequenceReady = prevSeq;
      if (prevBoth != null) live.playableBothFix = prevBoth;
      render();
    }
  }
}
const STATUS_PHASES = ["start", "work", "review", "client", "fix", "done", "paused", "cancelled"];
const STATUS_PHASE_LABEL = {
  start: "Start",
  work: "Work",
  review: "Studio check",
  client: "Client",
  fix: "Fix",
  done: "Done",
  paused: "Hold · LP / DL",
  cancelled: "Hold · LP / DL",
};
function statusPhaseOfKey(key, label = "") {
  const lab = String(label || "");
  // Prefer explicit LP labels so Art · LP / HTML · LP stay in Studio check.
  if (/Art · LP|HTML · LP|TL Check|Ready to send|Sent to LP|Send · HTML/i.test(lab)) return "review";
  if (/Need Fixing/i.test(lab)) return "fix";
  if (/Client review|Art · Client|HTML · Client|Preview · Client|^Client$/i.test(lab)) return "client";
  if (/Ready to Start/i.test(lab)) return "start";
  if (/On Pause/i.test(lab)) return "paused";
  if (/Cancelled/i.test(lab)) return "cancelled";
  if (/^Closed$/i.test(lab)) return "done";
  const map = {
    new: "start",
    wip: "work",
    finalize: "work",
    artready: "work",
    sfx: "work",
    sfxin: "work",
    check: "review",
    tlcheck: "review",
    done: "review",
    approve: "client",
    preview: "client",
    clientart: "client",
    revision: "fix",
    closed: "done",
    paused: "paused",
    cancelled: "cancelled",
  };
  return map[key] || "work";
}
function statusPopForceCheck(label) {
  return /^(Art · LP|HTML · LP|TL Check|Ready to send|Sent to LP|Send to LP|Send · HTML)$/.test(String(label || ""));
}

function openStatusPop(t, anchor) {
  if (!t) return;
  closeWhoPop();
  closeNamePop();
  const bg = $("statusPopBg");
  const grid = $("statusPopGrid");
  const now = $("statusPopNow");
  const currentEl = $("statusPopCurrent");
  const title = $("statusPopTitle");
  if (!bg || !grid) return;
  const ops = canOps();
  bg.classList.toggle("is-next-step", !ops);
  bg.classList.toggle("is-sheet", ops && !isPhone());
  const keys = statusPopChoices(t);
  const wait =
    statusPopWaitReason(t) ||
    (keys.length ? "" : "No next step from this status for your role.");
  const currentLabel = statusMark(t).label;
  // Current status is the HEADER of the popup, not one of the choices.
  const head = bg.querySelector(".status-pop-head");
  const shortName = pipeTaskParts(t).title || t.name || "";
  if (title) title.textContent = "Change status";
  if (currentEl) {
    currentEl.hidden = false;
    currentEl.textContent = isPhone() ? `now ${currentLabel} · ${shortName}` : shortName;
  }
  if (head) {
    head.classList.add("is-now");
    head.dataset.hint = ops ? "Current status · tap a new one below" : "Current status · your next step below";
    // take the exact capsule colour of the current status
    const probe = document.createElement("span");
    probe.className = `status-btn is-on st-${statusPopForceCheck(currentLabel) ? "check" : statusMark(t).cls}`;
    probe.style.cssText = "position:absolute;visibility:hidden;pointer-events:none";
    grid.appendChild(probe); // colour rules live under the grid
    head.style.setProperty("--now-bg", getComputedStyle(probe).backgroundColor);
    head.style.setProperty("--now-fg", getComputedStyle(probe).color);
    probe.remove();
    let chip = head.querySelector(".status-pop-now-chip");
    if (!chip) {
      chip = document.createElement("span");
      chip.className = "status-pop-now-chip";
      const nowWord = document.createElement("small");
      nowWord.textContent = "now";
      chip.appendChild(nowWord);
      chip.appendChild(document.createElement("label"));
    }
    const chipLabel = chip.querySelector("label");
    if (chipLabel) chipLabel.textContent = currentLabel;
    if (title) head.insertBefore(chip, title);
    else if (!chip.parentNode) head.appendChild(chip);
    chip.hidden = isPhone();
    let closeBtn = head.querySelector(".status-pop-x");
    if (isPhone()) {
      closeBtn?.remove();
    } else {
      if (!closeBtn) {
        closeBtn = document.createElement("button");
        closeBtn.type = "button";
        closeBtn.className = "status-pop-x";
        closeBtn.setAttribute("aria-label", "Close");
        closeBtn.textContent = "×";
        closeBtn.addEventListener("click", closeStatusPop);
      }
      head.appendChild(closeBtn);
    }
  }
  if (now) {
    if (wait) {
      now.hidden = false;
      now.textContent = wait;
    } else {
      now.hidden = true;
      now.textContent = "";
    }
  }
  grid.replaceChildren();
  grid.classList.toggle("is-phased", Boolean(ops));
  const paintInto = (parent, key, label, flags = {}) => {
    const opts = flags && typeof flags === "object" ? flags : { artBounce: Boolean(flags) };
    const probe = {
      ...t,
      studioStatus:
        key === SEND_CLIENT ? "approve" : key === SEND_PREVIEW ? "preview" : key === "notify" ? "check" : key,
      playableHtml: opts.artBounce && !opts.bothFix ? false : opts.mdWip || opts.htmlWip || opts.bothFix ? true : t.playableHtml,
      playableBothFix: Boolean(opts.bothFix && key === "revision"),
      sequenceReady: opts.mdWip || opts.bothFix ? false : opts.htmlWip && key === "wip" ? true : t.sequenceReady,
      motionId: opts.mdWip ? t.motionId || "__md__" : t.motionId,
    };
    const mark = statusMark(probe);
    const forceCheck = statusPopForceCheck(label);
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = `status-btn st-${forceCheck ? "check" : mark.cls} is-on`;
    if (label === currentLabel) btn.classList.add("is-current");
    btn.textContent = label === currentLabel && isPhone() ? `${label} ✓` : label;
    btn.addEventListener("click", (e) => {
      e.stopPropagation();
      pickStatusFromPop(t, key, opts);
    });
    parent.appendChild(btn);
  };
  const paintFlat = (key, label, flags) => paintInto(grid, key, label, flags);
  if (ops) {
    const actionKeys = keys.filter((k) => k === SEND_CLIENT || k === SEND_PREVIEW);
    if (actionKeys.length) {
      const actions = document.createElement("div");
      actions.className = "status-pop-actions";
      actionKeys.forEach((key) => {
        paintInto(actions, key, key === SEND_PREVIEW ? "Send preview" : "Send to client");
      });
      grid.appendChild(actions);
    }
    const items = [];
    if (isPlayables(t)) {
      const allowed = new Set(keys);
      // PNG sheet order inside WORK: Art | to DEV / DEV | MD / Add SFX | SFX in
      const sheetOrder = [
        { key: "new", label: "Ready to Start" },
        { key: "wip", label: "WIP · Art", artBounce: true },
        { key: "artready", label: "to DEV" },
        { key: "wip", label: "WIP · DEV", htmlWip: true },
        { key: "wip", label: "WIP · MD", mdWip: true },
        { key: "sfx", label: "Add SFX" },
        { key: "sfxin", label: "SFX in" },
        { key: "check", label: "Art · LP", artBounce: true },
        { key: "check", label: "HTML · LP", htmlWip: true },
        { key: "done", label: "Send · HTML" },
        { key: "clientart", label: "Art · Client" },
        { key: "approve", label: "HTML · Client" },
        { key: "revision", label: "Need Fixing · Art", artBounce: true },
        { key: "revision", label: "Need Fixing · HTML", htmlWip: true },
        { key: "revision", label: "Need Fixing · Art/HTML", bothFix: true },
        { key: "closed", label: "Closed" },
        { key: "paused", label: "On Pause" },
        { key: "cancelled", label: "Cancelled" },
      ];
      sheetOrder.forEach((cell) => {
        if (!allowed.has(cell.key)) return;
        items.push({
          key: cell.key,
          label: cell.label,
          flags: {
            artBounce: Boolean(cell.artBounce),
            mdWip: Boolean(cell.mdWip),
            htmlWip: Boolean(cell.htmlWip),
            bothFix: Boolean(cell.bothFix),
          },
        });
      });
    } else {
      keys
        .filter((k) => k !== SEND_CLIENT && k !== SEND_PREVIEW)
        .forEach((key) => items.push({ key, label: statusPopLabel(t, key), flags: {} }));
    }
    const rest = isPhone() ? items : items.filter((it) => it.label !== currentLabel);
    const popPhases = ["start", "work", "review", "client", "fix", "done", "hold"];
    popPhases.forEach((ph) => {
      const groupItems = rest.filter((it) => {
        const phase = statusPhaseOfKey(it.key, it.label);
        return ph === "hold" ? phase === "paused" || phase === "cancelled" : phase === ph;
      });
      if (!groupItems.length) return;
      const group = document.createElement("div");
      group.className = `status-pop-group is-${ph}`;
      const lab = document.createElement("span");
      lab.className = "status-pop-phase";
      lab.textContent = ph === "hold" ? "Hold · LP / DL" : STATUS_PHASE_LABEL[ph] || ph;
      const wrap = document.createElement("div");
      wrap.className = "status-pop-items";
      groupItems.forEach((it) => paintInto(wrap, it.key, it.label, it.flags));
      group.appendChild(lab);
      group.appendChild(wrap);
      grid.appendChild(group);
    });
  } else {
    keys
      .filter((key) => statusPopLabel(t, key) !== currentLabel)
      .forEach((key) => paintFlat(key, statusPopLabel(t, key)));
  }
  clearStatusPopAnchor();
  statusPopFromEl = anchor || null;
  statusPopSkipPillClick = false;
  // Always open the status sheet (choices and/or wait text) — never open the card from a status click.
  const foot = bg.querySelector(".status-pop-actions-foot");
  if (foot) foot.hidden = false;
  if (isPhone()) {
    const pop = bg.querySelector(".status-pop");
    if (pop) {
      pop.classList.add("lg-sheet");
      if (!pop.querySelector(".lg-sheet-grab")) {
        const grab = document.createElement("div");
        grab.className = "lg-sheet-grab";
        grab.innerHTML = `<i class="lg-sheet-bar"></i>`;
        pop.insertBefore(grab, pop.firstChild);
      }
      if (head) {
        head.classList.add("lg-sheet-head");
        if (!head.querySelector(".lg-sheet-hint")) {
          const hint = document.createElement("span");
          hint.className = "lg-sheet-hint";
          hint.textContent = "swipe down to close";
          head.appendChild(hint);
        }
      }
      grid.classList.add("lg-sheet-body");
    }
  }
  if (window.Feel) Feel.open(bg);
  else bg.classList.add("show");
  if (isPhone() && window.LG?.sheet) {
    const pop = bg.querySelector(".status-pop");
    LG.sheet.open(pop, {
      scroll: bg.querySelector(".status-pop-grid"),
      onClose: () => closeStatusPop({ fromSheet: true }),
    });
  }
  // Claude PNG: DL/LP sheet is centred. Performer Next step stays under the pill.
  if (anchor && !isPhone() && !ops) {
    requestAnimationFrame(() => placeStatusPop(anchor));
  }
}
function bindStatusPop(root) {
  (root || document).querySelectorAll("[data-status-pop]").forEach((el) => {
    if (el.dataset.popBound === "1") return;
    el.dataset.popBound = "1";
    el.addEventListener("click", (e) => {
      e.preventDefault();
      e.stopPropagation();
      if (statusPopSkipPillClick && el === statusPopFromEl) {
        statusPopSkipPillClick = false;
        return;
      }
      statusPopSkipPillClick = false;
      const t = state.db?.tasks?.find((row) => row.id === el.dataset.id);
      if (t) openStatusPop(t, el);
    });
  });
}
function paintStatusButtons(key) {
  const input = $("stStatus");
  if (input) input.value = key;
  $("drawer")
    ?.querySelectorAll(".status-btn")
    .forEach((btn) => {
      const on = btn.dataset.status === key;
      btn.classList.toggle("is-on", on);
      btn.classList.toggle("is-off", !on);
      btn.setAttribute("aria-pressed", on ? "true" : "false");
    });
  const pill = $("stMetaStatus");
  if (pill && STATUS[key]) {
    const t = state.db?.tasks?.find((x) => x.id === state.openId);
    const live = t ? { ...t, studioStatus: key } : { studioStatus: key };
    const pop = pill.hasAttribute("data-status-pop");
    if (isPhone() && pill.closest(".phone-card-bar")) {
      pill.className = `pill ${statusPillClass(live)} phone-card-status-btn`;
      pill.textContent = `${statusMark(live).label} ▾`;
    } else {
      pill.className = `pill ${statusPillClass(live)}${pop ? " status-pop-btn" : ""}`;
      pill.textContent = statusText(key, live);
    }
  }
}

function canSetStatus(next, task) {
  const t = task || state.db?.tasks?.find((x) => x.id === state.openId);
  if (next === SEND_CLIENT || next === SEND_PREVIEW) return canOps();
  if (t && isPlayables(t)) {
    if (next === (t.studioStatus || "new")) return true;
    if (next === "closed") return canOps();
    // LP/DL: any Playables status (full override), not only pipeline next steps.
    if (canOps() && playableLpChoices(t).includes(next)) return true;
    if (handoffStatus(t) === next) return true;
    return playableNextStatuses(me().role, t).includes(next);
  }
  // LP/DL: any MGX / Playtika status on that board.
  if (canOps()) {
    const allowed = isPlaytika(t) ? PT_OPS_STATUSES : MGX_OPS_STATUSES;
    return allowed.includes(next);
  }
  if (t && isPlaytika(t) && handoffStatus(t) === next) return true;
  if (
    t &&
    isPlaytika(t) &&
    me().role === "designer" &&
    (next === "done" || next === "wip" || next === "preview") &&
    String(t.assigneeId || "") === String(me().id)
  ) {
    return true;
  }
  return (STATUS_BY_ROLE[me().role] || []).includes(next);
}

function hasResultLink(task, typedResult) {
  const typed =
    typedResult !== undefined ? String(typedResult || "").trim() : "";
  if (typed) return true;
  if (isPlayables(task) && playableInHtml(task)) return Boolean(playableHtmlUrl(task));
  return Boolean(String(task?.resultUrl || "").trim());
}

function savedNameWidth() {
  const n = Number(localStorage.getItem(NAME_WIDTH_KEY));
  if (!Number.isFinite(n)) return NAME_WIDTH_DEFAULT;
  const w = n === 520 ? NAME_WIDTH_DEFAULT : n;
  return w >= NAME_WIDTH_MIN ? w : NAME_WIDTH_DEFAULT;
}

const PIPE_NAME_WIDTH_KEY = "lg-pipe-name-width";
const PIPE_NAME_WIDTH_MIN = 240;

function savedPipeNameWidth() {
  const n = Number(localStorage.getItem(PIPE_NAME_WIDTH_KEY));
  if (!Number.isFinite(n) || n < PIPE_NAME_WIDTH_MIN) return 0;
  return Math.round(n);
}

function pipeFixedColsWidth(page) {
  const wait = page?.classList.contains("no-wait") ? 0 : 112;
  let fixed = 173 + 156 + wait + 88 + 64;
  if (page?.classList.contains("k-mgx") || page?.classList.contains("k-pt")) fixed += 64;
  if (page?.classList.contains("k-sl")) fixed += 88 + 96 + 80;
  return fixed;
}

function pipeNameWidthMax(page) {
  const visible = page?.clientWidth || page?.closest(".board")?.clientWidth || 0;
  return Math.max(PIPE_NAME_WIDTH_MIN, visible - pipeFixedColsWidth(page));
}

function applyPipeNameWidth(page, px) {
  if (!page) return;
  const max = pipeNameWidthMax(page);
  const w = Math.round(Math.min(Math.max(PIPE_NAME_WIDTH_MIN, px), max));
  page.classList.add("has-name-width");
  page.style.setProperty("--name-width", `${w}px`);
  page.querySelectorAll(".group.sheet").forEach((sheet) => sheet.style.setProperty("--name-width", `${w}px`));
  localStorage.setItem(PIPE_NAME_WIDTH_KEY, String(w));
  syncPipeSplitter(page);
}

function syncPipeSplitter(page) {
  const host = page || $("board")?.querySelector(".pipe-page");
  const handle = host?.querySelector(".pipe-col-splitter");
  const col = host?.querySelector(".pipe-cols > div:first-child");
  if (!host || !handle || !col) return;
  const left = col.getBoundingClientRect().right - host.getBoundingClientRect().left;
  handle.style.left = `${Math.round(left)}px`;
}

function bindPipeSplitter(page) {
  const handle = page?.querySelector(".pipe-col-splitter");
  if (!handle || handle.dataset.bound) return;
  handle.dataset.bound = "1";
  const resetWidth = () => {
    localStorage.removeItem(PIPE_NAME_WIDTH_KEY);
    page.classList.remove("has-name-width");
    page.style.removeProperty("--name-width");
    page.querySelectorAll(".group.sheet").forEach((sheet) => sheet.style.removeProperty("--name-width"));
    syncPipeSplitter(page);
  };
  handle.addEventListener("pointerdown", (e) => {
    if (e.button !== 0) return;
    e.preventDefault();
    e.stopPropagation();
    const startX = e.clientX;
    const col = page.querySelector(".pipe-cols > div:first-child");
    const startW = col?.getBoundingClientRect().width || savedPipeNameWidth() || 330;
    let dragging = false;
    const onMove = (ev) => {
      if (!dragging) {
        if (Math.abs(ev.clientX - startX) < 3) return;
        dragging = true;
        page.classList.add("is-resizing");
        document.body.classList.add("col-resizing");
      }
      applyPipeNameWidth(page, startW + (ev.clientX - startX));
    };
    const onUp = () => {
      window.removeEventListener("pointermove", onMove);
      window.removeEventListener("pointerup", onUp);
      window.removeEventListener("pointercancel", onUp);
      page.classList.remove("is-resizing");
      document.body.classList.remove("col-resizing");
    };
    window.addEventListener("pointermove", onMove);
    window.addEventListener("pointerup", onUp);
    window.addEventListener("pointercancel", onUp);
  });
  handle.addEventListener("dblclick", (e) => {
    e.preventDefault();
    e.stopPropagation();
    resetWidth();
  });
  if (!window._pipeSplitResize) {
    window._pipeSplitResize = true;
    window.addEventListener("resize", () => syncPipeSplitter());
  }
}

function nameWidthMax(group) {
  const board = group?.closest(".board");
  const visible = board?.clientWidth || group?.clientWidth || 0;
  return Math.max(NAME_WIDTH_MIN, visible - 280);
}

function applyNameWidth(group, px) {
  if (!group) return;
  const max = nameWidthMax(group);
  const w = Math.round(Math.min(Math.max(NAME_WIDTH_MIN, px), max));
  group.style.setProperty("--name-width", `${w}px`);
  localStorage.setItem(NAME_WIDTH_KEY, String(w));
}

function bindSplitter(group) {
  const handle = group?.querySelector(":scope > .col-splitter");
  if (!handle) return;
  handle.addEventListener("pointerdown", (e) => {
    if (e.button !== 0) return;
    e.preventDefault();
    e.stopPropagation();
    handle.setPointerCapture(e.pointerId);
    group.classList.add("is-resizing");
    document.body.classList.add("col-resizing");
    const startX = e.clientX;
    const startLeft = group.getBoundingClientRect().left;
    const startW = parseFloat(getComputedStyle(group).getPropertyValue("--name-width")) || NAME_WIDTH_DEFAULT;
    const onMove = (ev) => {
      const shift = group.getBoundingClientRect().left - startLeft;
      applyNameWidth(group, startW + (ev.clientX - startX) - shift);
    };
    const onUp = () => {
      group.classList.remove("is-resizing");
      document.body.classList.remove("col-resizing");
      handle.removeEventListener("pointermove", onMove);
      handle.removeEventListener("pointerup", onUp);
      handle.removeEventListener("pointercancel", onUp);
    };
    handle.addEventListener("pointermove", onMove);
    handle.addEventListener("pointerup", onUp);
    handle.addEventListener("pointercancel", onUp);
  });
  handle.addEventListener("dblclick", () => applyNameWidth(group, NAME_WIDTH_DEFAULT));
}

function savedXlNameWidthOrZero() {
  const n = Number(localStorage.getItem(XL_NAME_WIDTH_KEY));
  if (!Number.isFinite(n) || n < XL_NAME_WIDTH_MIN) return 0;
  return Math.round(Math.min(n, XL_NAME_WIDTH_MAX));
}

function savedXlNameWidth() {
  return savedXlNameWidthOrZero() || XL_NAME_WIDTH_DEFAULT;
}

function xlNameWidthMax() {
  return XL_NAME_WIDTH_MAX;
}

function applyXlNameWidth(wrap, px) {
  if (!wrap) return;
  const max = xlNameWidthMax(wrap);
  const w = Math.round(Math.min(Math.max(XL_NAME_WIDTH_MIN, px), max));
  wrap.style.setProperty("--xl-name-width", `${w}px`);
  wrap.classList.add("has-name-width");
  localStorage.setItem(XL_NAME_WIDTH_KEY, String(w));
  syncXlSplitter(wrap);
}

function syncColSplitter(host, handle, edgeEl, tableEl) {
  if (!host || !handle || !edgeEl || !tableEl) return;
  const hostBox = host.getBoundingClientRect();
  const edge = edgeEl.getBoundingClientRect();
  const table = tableEl.getBoundingClientRect();
  handle.style.left = `${Math.round(edge.right - hostBox.left)}px`;
  handle.style.top = `${Math.round(table.top - hostBox.top)}px`;
  handle.style.height = `${Math.max(0, Math.round(table.height))}px`;
}

function syncXlSplitter(wrap) {
  const host = wrap || $("board")?.querySelector(".xl-wrap");
  if (!host) return;
  syncColSplitter(
    host,
    host.querySelector(".xl-col-splitter"),
    host.querySelector("th.xl-proj-h, td.xl-name"),
    host.querySelector(".xl-table-freeze, .xl-table"),
  );
}

function syncHoursSplitters(report) {
  const host = report || $("board")?.querySelector(".sp-report");
  if (!host) return;
  host.querySelectorAll(".sp-sheet").forEach((sheet) => {
    syncColSplitter(
      sheet,
      sheet.querySelector(".sp-col-splitter"),
      sheet.querySelector("th.sp-name, td.sp-name"),
      sheet.querySelector(".sp-table"),
    );
  });
}

function bindXlSplitter(wrap) {
  const handle = wrap?.querySelector(".xl-col-splitter");
  if (!handle || handle.dataset.bound) return;
  handle.dataset.bound = "1";
  let lastTapAt = 0;
  const resetWidth = () => applyXlNameWidth(wrap, XL_NAME_WIDTH_DEFAULT);
  handle.addEventListener("pointerdown", (e) => {
    if (e.button !== 0) return;
    // Do not preventDefault here — it kills dblclick. Start drag only after a move.
    e.stopPropagation();
    const startX = e.clientX;
    const startW = parseFloat(getComputedStyle(wrap).getPropertyValue("--xl-name-width")) || XL_NAME_WIDTH_DEFAULT;
    let dragging = false;
    const onMove = (ev) => {
      if (!dragging) {
        if (Math.abs(ev.clientX - startX) < 4) return;
        dragging = true;
        lastTapAt = 0;
        try {
          handle.setPointerCapture(e.pointerId);
        } catch (_) {}
        wrap.classList.add("is-resizing");
        document.body.classList.add("col-resizing");
      }
      applyXlNameWidth(wrap, startW + (ev.clientX - startX));
    };
    const onUp = () => {
      window.removeEventListener("pointermove", onMove);
      window.removeEventListener("pointerup", onUp);
      window.removeEventListener("pointercancel", onUp);
      if (dragging) {
        wrap.classList.remove("is-resizing");
        document.body.classList.remove("col-resizing");
        return;
      }
      // Fallback when the browser still suppresses dblclick after a capture.
      const now = Date.now();
      if (now - lastTapAt < 450) {
        resetWidth();
        lastTapAt = 0;
      } else {
        lastTapAt = now;
      }
    };
    window.addEventListener("pointermove", onMove);
    window.addEventListener("pointerup", onUp);
    window.addEventListener("pointercancel", onUp);
  });
  handle.addEventListener("dblclick", (e) => {
    e.preventDefault();
    e.stopPropagation();
    lastTapAt = 0;
    resetWidth();
  });
  wrap.querySelector(".xl-scroll")?.addEventListener("scroll", () => syncXlSplitter(wrap), { passive: true });
  syncXlSplitter(wrap);
  if (!window._xlSplitResize) {
    window._xlSplitResize = true;
    window.addEventListener("resize", () => syncXlSplitter());
  }
}

function savedHoursNameWidthOrZero() {
  const n = Number(localStorage.getItem(HOURS_NAME_WIDTH_KEY));
  if (!Number.isFinite(n) || n < HOURS_NAME_WIDTH_MIN) return 0;
  return Math.round(n);
}

function savedHoursNameWidth() {
  return savedHoursNameWidthOrZero() || HOURS_NAME_WIDTH_DEFAULT;
}

function hoursNameWidthMax(report) {
  const scroll = report?.querySelector(".sp-scroll");
  const visible = scroll?.clientWidth || report?.clientWidth || 0;
  // Leave room for status (+ numeric) cols; allow a wide name with horizontal scroll.
  return Math.max(HOURS_NAME_WIDTH_MIN, Math.min(960, visible + 200));
}

function applyHoursNameWidth(report, px) {
  if (!report) return;
  const max = hoursNameWidthMax(report);
  const w = Math.round(Math.min(Math.max(HOURS_NAME_WIDTH_MIN, px), max));
  report.style.setProperty("--sp-name-width", `${w}px`);
  report.classList.add("has-name-width");
  localStorage.setItem(HOURS_NAME_WIDTH_KEY, String(w));
  syncHoursSplitters(report);
}

function fitHoursNameWidth(report) {
  if (!report) return;
  const cells = [...report.querySelectorAll("tr.sp-row td.sp-name")];
  if (!cells.length) {
    applyHoursNameWidth(report, HOURS_NAME_WIDTH_DEFAULT);
    return;
  }
  const cs = getComputedStyle(cells[0]);
  const canvas = document.createElement("canvas");
  const ctx = canvas.getContext("2d");
  if (!ctx) {
    applyHoursNameWidth(report, HOURS_NAME_WIDTH_DEFAULT);
    return;
  }
  ctx.font = `${cs.fontStyle} ${cs.fontWeight} ${cs.fontSize} ${cs.fontFamily}`;
  let textW = 0;
  for (const td of cells) {
    const text = String(td.getAttribute("data-tip") || td.getAttribute("title") || td.textContent || "").trim();
    if (!text) continue;
    textW = Math.max(textW, ctx.measureText(text).width);
  }
  // Match cell horizontal padding (5px 10px) + borders so ellipsis clears.
  const pad =
    (parseFloat(cs.paddingLeft) || 10) +
    (parseFloat(cs.paddingRight) || 10) +
    (parseFloat(cs.borderLeftWidth) || 1) +
    (parseFloat(cs.borderRightWidth) || 1) +
    2;
  applyHoursNameWidth(report, Math.ceil(textW + pad));
}

function bindHoursNameSplitters(report) {
  if (!report) return;
  syncHoursSplitters(report);
  report.querySelectorAll(".sp-scroll").forEach((scroll) => {
    if (scroll.dataset.splitScroll) return;
    scroll.dataset.splitScroll = "1";
    scroll.addEventListener("scroll", () => syncHoursSplitters(report), { passive: true });
  });
  if (!window._hoursSplitResize) {
    window._hoursSplitResize = true;
    window.addEventListener("resize", () => syncHoursSplitters());
  }
  report.querySelectorAll(".sp-col-splitter").forEach((handle) => {
    if (handle.dataset.bound) return;
    handle.dataset.bound = "1";
    handle.setAttribute("data-tip", "Drag to resize · double-click to fit longest name");
    let lastTapAt = 0;
    const fitWidth = () => fitHoursNameWidth(report);
    handle.addEventListener("pointerdown", (e) => {
      if (e.button !== 0) return;
      // No preventDefault — it kills dblclick fit (same as Excel splitter).
      e.stopPropagation();
      const startX = e.clientX;
      const startW =
        parseFloat(getComputedStyle(report).getPropertyValue("--sp-name-width")) || HOURS_NAME_WIDTH_DEFAULT;
      let dragging = false;
      const onMove = (ev) => {
        if (!dragging) {
          if (Math.abs(ev.clientX - startX) < 3) return;
          dragging = true;
          lastTapAt = 0;
          report.dataset.hoursSplitDrag = "1";
          try {
            handle.setPointerCapture(e.pointerId);
          } catch (_) {}
          report.classList.add("is-resizing");
          document.body.classList.add("col-resizing");
        }
        applyHoursNameWidth(report, startW + (ev.clientX - startX));
      };
      const onUp = () => {
        window.removeEventListener("pointermove", onMove);
        window.removeEventListener("pointerup", onUp);
        window.removeEventListener("pointercancel", onUp);
        if (dragging) {
          report.classList.remove("is-resizing");
          document.body.classList.remove("col-resizing");
          // Trailing click would toggle sort — clear after the click event.
          setTimeout(() => {
            if (report.dataset.hoursSplitDrag === "1") delete report.dataset.hoursSplitDrag;
          }, 50);
          return;
        }
        const now = Date.now();
        if (now - lastTapAt < 450) {
          fitWidth();
          lastTapAt = 0;
        } else {
          lastTapAt = now;
        }
      };
      window.addEventListener("pointermove", onMove);
      window.addEventListener("pointerup", onUp);
      window.addEventListener("pointercancel", onUp);
    });
    handle.addEventListener("dblclick", (e) => {
      e.preventDefault();
      e.stopPropagation();
      lastTapAt = 0;
      fitWidth();
    });
  });
}

function ensureExcelHours() {
  state.excelMonth = state.month;
}

function financeFromApi(snap) {
  const fx = Number(snap.nbu?.rate) || nbuRate();
  const payroll = (snap.payroll || []).map((row) => {
    const p = person(row.id) || {
      id: row.id,
      name: row.name,
      role: row.role,
      legalName: row.legalName,
      jobTitle: row.jobTitle,
      bankCard: row.bankCard,
      iban: row.iban,
      payOrder: row.payOrder,
      rateUsd: row.rate,
    };
    return {
      person: p,
      projects: row.projects,
      shifts: row.shifts,
      hours: row.hours,
      hoursMgx: row.hoursMgx,
      hoursPlay: row.hoursPlay,
      hoursSl: row.hoursSl,
      hoursPt: row.hoursPt,
      allHours: row.allHours,
      rate: row.rate,
      rateMgx: row.rateMgx,
      ratePlay: row.ratePlay,
      payUsd: row.payUsd,
      payUsdMgx: row.payUsdMgx,
      payUsdPlay: row.payUsdPlay,
      payUsdSl: row.payUsdSl,
      payUsdPt: row.payUsdPt,
      payUah: row.payUah,
    };
  });
  const un = snap.unassigned || {};
  return {
    month: monthLabel(snap.month || state.month),
    ym: snap.month || state.month,
    tasks: { length: snap.projects || 0 },
    totalHours: snap.hours,
    totalShifts: snap.shifts,
    byLine: snap.byLine || [],
    payroll,
    unassignedHours: un.hours || 0,
    unassignedShifts: un.shifts || 0,
    unassignedProjects: un.projects || 0,
    clientIn: snap.clientIn,
    afterTax: snap.afterTax,
    empl: snap.empl,
    studio: snap.studio,
    clientInUah: snap.clientInUah,
    afterTaxUah: snap.afterTaxUah,
    emplUah: snap.emplUah,
    studioUah: snap.studioUah,
    fx,
    tax: snap.taxPct,
    clientRate: snap.clientRate,
    playableClientRate: snap.playableClientRate,
    byDirection: snap.byDirection || [],
    byClient: snap.byClient || [],
    hoursSource: snap.hoursSource,
    nbu: snap.nbu,
    slPlayables: snap.slPlayables,
    slPay: snap.slPay,
    spPlayableFixed: snap.spPlayableFixed || null,
  };
}

function ensureDriveStatus() {
  if (!isFinance() || !isStudioHost()) return;
  // Canary: Drive is disconnected — do not probe / re-render (felt like a freeze).
  if (isPinlessLogin() || state.features?.canary) {
    state.drive = state.drive || { connected: false };
    state.driveLoading = false;
    return;
  }
  if (state.drive || state.driveLoading) return;
  state.driveLoading = true;
  fetch("/api/drive/status", { credentials: "same-origin" })
    .then((r) => r.json())
    .then((out) => {
      state.driveLoading = false;
      if (out && !out.error) state.drive = out;
      if (isFinance()) render();
    })
    .catch(() => {
      state.driveLoading = false;
    });
}

async function pullDrive() {
  const out = await api("/api/drive/pull", {});
  if (out.error) {
    toast(out.error);
    return;
  }
  if (out.drive) state.drive = out.drive;
  if (out.state) applyState(out.state);
  const names = (out.downloaded || []).join(", ") || "Drive files";
  const briefs = Number(out.briefs || 0);
  const added = Number(out.added || 0);
  const folders = Number(out.packs?.created || 0);
  let note = briefs
    ? `Drive files · ${names} · ${briefs} brief${briefs === 1 ? "" : "s"} from month folders`
    : `Drive files · ${names}`;
  if (added) note += ` · ${added} new`;
  if (folders) note += ` · ${folders} folder${folders === 1 ? "" : "s"} + brief`;
  toast(note);
  render();
}

function drivePack() {
  const d = state.drive || {};
  const meta = state.db?.meta || {};
  return {
    connected: d.connected || Boolean(state.driveAccessToken),
    hasClient: d.hasClient,
    clientId: d.clientId || "",
    hasSecret: d.hasSecret,
    pulledAt: d.pulledAt || meta.drivePulledAt || "",
    docs: d.docs || meta.driveDocs || "",
    excel: d.excel || meta.driveLiveExcel || "",
    calculator: d.calculator || meta.driveCalculator || "",
    slotomaniaCalculator: d.slotomaniaCalculator || meta.driveSlotomaniaCalculator || "",
    monthFolder: d.monthFolder || liveMonthDriveUrl() || "",
    invoices: d.invoices || meta.driveMgxInvoices || meta.driveInvoiceMgx || "",
    playtikaDrive: d.playtikaDrive || meta.drivePlaytika || clientMeta("playtika").driveRoot || "",
    playtikaDocs: d.playtikaDocs || meta.drivePlaytikaDocs || clientMeta("playtika").driveDocs || "",
    playtikaCalculator: d.playtikaCalculator || meta.drivePlaytikaCalculator || clientMeta("playtika").driveCalc || "",
  };
}

function driveStrip() {
  if (isPhone()) return "";
  const d = drivePack();
  const cid = activeClientId();
  const monthCue = monthLabel(state.month || "").split(" ")[0] || "Month";
  const links = (cid === "slotomania"
    ? [["CALC", d.slotomaniaCalculator]]
    : cid === "playtika"
      ? [
          ["Drive", clientMeta("playtika").driveRoot || d.playtikaDrive],
          ["docs", clientMeta("playtika").driveDocs || d.playtikaDocs],
          ["CALC", clientMeta("playtika").driveCalc || d.playtikaCalculator],
        ]
      : [
        ["docs", d.docs],
        ["Excel", d.excel],
        ["CALC", d.calculator],
        [monthCue, d.monthFolder],
        ["Invoices", d.invoices],
      ])
    .filter((row) => row[1])
    .map(
      ([label, href]) =>
        `<a class="drive-link" href="${escapeHtml(href)}" target="_blank" rel="noreferrer">${escapeHtml(label)}</a>`
    )
    .join("");
  const watch = state.db?.meta?.excelWatch || {};
  const bits = [];
  if (d.pulledAt) bits.push(String(d.pulledAt).replace("T", " ").replace("Z", ""));
  if (watch.error) bits.push(String(watch.error));
  const status = bits.length ? `<p>${escapeHtml(bits.join(" · "))}</p>` : "";
  return `<div class="drive-strip">
    <div>
      <strong>Google Drive</strong>
      ${status}
      <div class="drive-links">${links}</div>
    </div>
    <div class="drive-actions">
      <button type="button" class="btn" id="btnDrivePull">Refresh files</button>
    </div>
  </div>`;
}

function ensureFinanceSnapshot() {
  if (state.finApiMonth === state.month && state.finApi) {
    state.finSnapCache[state.month] = state.finApi;
    return;
  }
  if (state.finApiLoading === state.month) return;
  state.finApiLoading = state.month;
  fetch(`/api/finance/snapshot?month=${encodeURIComponent(state.month)}`, { credentials: "same-origin" })
    .then((r) => r.json())
    .then((snap) => {
      state.finApiLoading = null;
      if (!snap || snap.error) {
        state.finApiMonth = null;
        if (snap?.error) toast(snap.error);
        return;
      }
      state.finApi = snap;
      state.finApiMonth = state.month;
      state.finSnapCache[state.month] = snap;
      if (isMoneyView()) {
        if (financeRatesBusy()) refreshFinanceFxViews();
        else render();
      }
    })
    .catch(() => {
      state.finApiLoading = null;
      state.finApiMonth = null;
    });
}

function moneyMonthsBetween(fromYm, toYm) {
  let from = String(fromYm || "").slice(0, 7);
  let to = String(toYm || "").slice(0, 7);
  if (!/^\d{4}-\d{2}$/.test(from) || !/^\d{4}-\d{2}$/.test(to)) return [];
  if (from > to) {
    const tmp = from;
    from = to;
    to = tmp;
  }
  const out = [];
  let cur = from;
  while (cur <= to && out.length < 36) {
    out.push(cur);
    cur = shiftMonth(cur, 1);
  }
  return out;
}

function ensureMoneyPeriodDefaults() {
  const cur = state.month || preferredBoardMonth() || calendarMonth();
  let preset = state.moneyPeriodPreset || "month";
  if (preset === "custom") preset = "range";
  state.moneyPeriodPreset = preset;
  if (preset === "month") {
    state.moneyPeriodFrom = cur;
    state.moneyPeriodTo = cur;
  } else if (preset === "last") {
    const last = shiftMonth(cur, -1);
    state.moneyPeriodFrom = last;
    state.moneyPeriodTo = last;
  } else if (preset === "3m") {
    state.moneyPeriodTo = cur;
    state.moneyPeriodFrom = shiftMonth(cur, -2);
  } else if (preset === "6m") {
    state.moneyPeriodTo = cur;
    state.moneyPeriodFrom = shiftMonth(cur, -5);
  } else if (preset === "ytd") {
    state.moneyPeriodTo = cur;
    state.moneyPeriodFrom = `${String(cur).slice(0, 4)}-01`;
  } else {
    if (!/^\d{4}-\d{2}$/.test(String(state.moneyPeriodFrom || ""))) state.moneyPeriodFrom = cur;
    if (!/^\d{4}-\d{2}$/.test(String(state.moneyPeriodTo || ""))) state.moneyPeriodTo = cur;
  }
  if (!state.moneyPeriodGridYear) {
    state.moneyPeriodGridYear = Number(String(state.moneyPeriodTo || cur).slice(0, 4)) || new Date().getFullYear();
  }
}

function monthLabelShort(ym) {
  const [y, m] = String(ym || "").split("-").map(Number);
  if (!y || !m) return String(ym || "");
  return new Date(y, m - 1, 1).toLocaleString("en-US", { month: "short", year: "numeric" });
}

function moneyPeriodLabel(short = false) {
  ensureMoneyPeriodDefaults();
  const from = state.moneyPeriodFrom;
  const to = state.moneyPeriodTo;
  const lab = short ? monthLabelShort : monthLabel;
  if (from === to) return lab(from);
  return `${lab(from)} – ${lab(to)}`;
}

function moneyPeriodIsSingle() {
  ensureMoneyPeriodDefaults();
  return state.moneyPeriodFrom === state.moneyPeriodTo;
}

function syncMoneyPeriodToBoardMonth() {
  ensureMoneyPeriodDefaults();
  if (moneyPeriodIsSingle() && state.moneyPeriodFrom && state.moneyPeriodFrom !== state.month) {
    state.month = state.moneyPeriodFrom;
    localStorage.setItem(MONTH_KEY, state.month);
  }
}

function ensureOverviewSnapshots() {
  ensureMoneyPeriodDefaults();
  const months = moneyMonthsBetween(state.moneyPeriodFrom, state.moneyPeriodTo);
  for (const m of months) {
    if (!state.finSnapCache[m] && state.finApi && state.finApiMonth === m) {
      state.finSnapCache[m] = state.finApi;
    }
  }
  const missing = months.filter((m) => !state.finSnapCache[m]);
  if (!missing.length) return true;
  if (state.overviewLoading) return false;
  state.overviewLoading = true;
  Promise.all(
    missing.map((m) =>
      fetch(`/api/finance/snapshot?month=${encodeURIComponent(m)}`, { credentials: "same-origin" })
        .then((r) => r.json())
        .then((snap) => {
          if (snap && !snap.error) {
            state.finSnapCache[m] = snap;
            if (m === state.month) {
              state.finApi = snap;
              state.finApiMonth = m;
            }
          }
        })
        .catch(() => {})
    )
  ).finally(() => {
    state.overviewLoading = false;
    if (state.view === "close") render();
  });
  return false;
}

function aggregateOverviewByClient() {
  ensureMoneyPeriodDefaults();
  const months = moneyMonthsBetween(state.moneyPeriodFrom, state.moneyPeriodTo);
  const byId = {};
  for (const c of liveClients()) {
    byId[c.id] = {
      id: c.id,
      label: c.label,
      clientIn: 0,
      afterTax: 0,
      empl: 0,
      studio: 0,
      activeMonths: 0,
    };
  }
  let ready = 0;
  for (const m of months) {
    const snap = state.finSnapCache[m];
    if (!snap) continue;
    ready += 1;
    const fin = financeFromApi(snap);
    for (const g of fin.byClient || []) {
      const id = g.id || "";
      if (!id) continue;
      if (!byId[id]) {
        byId[id] = {
          id,
          label: g.label || id,
          clientIn: 0,
          afterTax: 0,
          empl: 0,
          studio: 0,
          activeMonths: 0,
        };
      }
      const row = byId[id];
      const clientIn = Number(g.clientIn) || 0;
      row.clientIn += clientIn;
      row.afterTax += Number(g.afterTax) || 0;
      row.empl += Number(g.empl) || 0;
      row.studio += Number(g.studio) || 0;
      if (clientIn || Number(g.projects) || 0) row.activeMonths += 1;
    }
  }
  const rows = Object.values(byId).sort(
    (a, b) => b.clientIn - a.clientIn || String(a.label).localeCompare(String(b.label))
  );
  const totals = rows.reduce(
    (acc, r) => {
      acc.clientIn += r.clientIn;
      acc.afterTax += r.afterTax;
      acc.empl += r.empl;
      acc.studio += r.studio;
      return acc;
    },
    { clientIn: 0, afterTax: 0, empl: 0, studio: 0 }
  );
  return { rows, totals, months, ready };
}

function moneyPeriodTriggerHtml() {
  ensureMoneyPeriodDefaults();
  const open = Boolean(state.moneyPeriodPopOpen);
  const preset = state.moneyPeriodPreset || "month";
  const presets = [
    { id: "month", label: "This month" },
    { id: "last", label: "Last month" },
    { id: "3m", label: "Last 3 months" },
    { id: "6m", label: "Last 6 months" },
    { id: "ytd", label: "Year to date" },
  ];
  const presetRows = presets
    .map(
      (p) =>
        `<button type="button" class="money-period-preset${preset === p.id ? " is-on" : ""}" data-period-preset="${p.id}">${escapeHtml(p.label)}</button>`
    )
    .join("");
  const year = Number(state.moneyPeriodGridYear) || Number(String(state.moneyPeriodTo).slice(0, 4));
  const from = state.moneyPeriodFrom;
  const to = state.moneyPeriodTo;
  const anchor = state.moneyPeriodAnchor || "";
  const months = Array.from({ length: 12 }, (_, i) => {
    const ym = `${year}-${String(i + 1).padStart(2, "0")}`;
    const name = new Date(year, i, 1).toLocaleString("en-US", { month: "short" });
    const inRange = from && to && ym >= from && ym <= to;
    const isStart = ym === from;
    const isEnd = ym === to;
    const isAnchor = anchor && ym === anchor;
    return `<button type="button" class="money-cal-month${inRange ? " is-in" : ""}${isStart ? " is-start" : ""}${isEnd ? " is-end" : ""}${isAnchor ? " is-anchor" : ""}" data-period-month="${ym}">${escapeHtml(name)}</button>`;
  }).join("");
  const hint = anchor
    ? `<div class="money-period-hint">Pick end month</div>`
    : `<div class="money-period-hint">Or pick a month range</div>`;
  return `<div class="money-period-wrap${open ? " is-open" : ""}">
      <button type="button" class="btn money-period-trigger" data-period-open aria-expanded="${open}" aria-haspopup="dialog">
        <span>${escapeHtml(moneyPeriodLabel(true))}</span>
        <span class="money-period-chev" aria-hidden="true">▾</span>
      </button>
      <div class="money-period-pop" role="dialog" aria-label="Period"${open ? "" : " hidden"}>
        <div class="money-period-pop-presets">${presetRows}</div>
        <div class="money-period-pop-cal">
          <div class="money-period-cal-head">
            <button type="button" class="month-btn" data-cal-year="-1" aria-label="Previous year">‹</button>
            <strong>${year}</strong>
            <button type="button" class="month-btn" data-cal-year="1" aria-label="Next year">›</button>
          </div>
          <div class="money-period-cal-grid">${months}</div>
          ${hint}
        </div>
      </div>
    </div>`;
}

function applyMoneyPeriodPreset(id) {
  state.moneyPeriodPreset = id || "month";
  state.moneyPeriodAnchor = "";
  ensureMoneyPeriodDefaults();
  syncMoneyPeriodToBoardMonth();
  state.moneyPeriodPopOpen = false;
  state.finSnapCache = {};
  state.overviewLoading = false;
  render();
}

function applyMoneyPeriodRange(fromYm, toYm) {
  let from = fromYm;
  let to = toYm;
  if (from > to) {
    const tmp = from;
    from = to;
    to = tmp;
  }
  state.moneyPeriodFrom = from;
  state.moneyPeriodTo = to;
  state.moneyPeriodPreset = from === to ? (from === calendarMonth() ? "month" : from === shiftMonth(calendarMonth(), -1) ? "last" : "range") : "range";
  state.moneyPeriodAnchor = "";
  state.moneyPeriodPopOpen = false;
  syncMoneyPeriodToBoardMonth();
  state.finSnapCache = {};
  state.overviewLoading = false;
  render();
}

function bindMoneyPeriodPicker() {
  const root = $("board");
  if (!root) return;
  const wrap = root.querySelector(".money-period-wrap");
  root.querySelector("[data-period-open]")?.addEventListener("click", (e) => {
    e.stopPropagation();
    state.moneyPeriodPopOpen = !state.moneyPeriodPopOpen;
    if (state.moneyPeriodPopOpen) {
      ensureMoneyPeriodDefaults();
      state.moneyPeriodGridYear =
        Number(String(state.moneyPeriodTo || calendarMonth()).slice(0, 4)) || new Date().getFullYear();
      state.moneyPeriodAnchor = "";
    }
    render();
  });
  root.querySelectorAll("[data-period-preset]").forEach((btn) => {
    btn.addEventListener("click", (e) => {
      e.stopPropagation();
      applyMoneyPeriodPreset(btn.dataset.periodPreset || "month");
    });
  });
  root.querySelectorAll("[data-cal-year]").forEach((btn) => {
    btn.addEventListener("click", (e) => {
      e.stopPropagation();
      const delta = Number(btn.dataset.calYear) || 0;
      state.moneyPeriodGridYear = (Number(state.moneyPeriodGridYear) || new Date().getFullYear()) + delta;
      state.moneyPeriodPopOpen = true;
      render();
    });
  });
  root.querySelectorAll("[data-period-month]").forEach((btn) => {
    btn.addEventListener("click", (e) => {
      e.stopPropagation();
      const ym = btn.dataset.periodMonth;
      if (!ym) return;
      if (!state.moneyPeriodAnchor) {
        state.moneyPeriodAnchor = ym;
        state.moneyPeriodPopOpen = true;
        render();
        return;
      }
      applyMoneyPeriodRange(state.moneyPeriodAnchor, ym);
    });
  });
  if (state.moneyPeriodPopOpen && wrap) {
    const onDoc = (ev) => {
      if (wrap.contains(ev.target)) return;
      state.moneyPeriodPopOpen = false;
      state.moneyPeriodAnchor = "";
      document.removeEventListener("pointerdown", onDoc, true);
      render();
    };
    setTimeout(() => document.addEventListener("pointerdown", onDoc, true), 0);
  }
}

function bindMoneyClientRows() {
  $("board")?.querySelectorAll("[data-overview-client]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const cid = btn.dataset.overviewClient;
      if (!cid) return;
      state.moneyClient = cid;
      setBoardClient(cid);
      state.hoursClient = cid;
      state.view = "close";
      render();
    });
  });
}

function clientDotClass(id) {
  const key = String(id || "").toLowerCase();
  if (key === "superplay" || key === "playtika" || key === "slotomania") return ` is-${key}`;
  return "";
}
function clientLabelHtml(id, label) {
  const text = label || clientMeta(id).label || id || "";
  if (!id || id === "all") return escapeHtml(text);
  return `<span class="client-dot-label"><span class="client-dot${clientDotClass(id)}" aria-hidden="true"></span>${escapeHtml(text)}</span>`;
}
function moneyKpiStripHtml(totals, period) {
  const taxAmt = Math.max(0, Number(totals.clientIn || 0) - Number(totals.afterTax || 0));
  return `<div class="fin-kpis overview-kpis calm-money-kpis" data-tip="${escapeHtml(period || "")}">
      <div class="kpi is-hero"><span>Studio remainder</span><b>${usd(totals.studio)}</b><small>what stays with the studio</small></div>
      <div class="kpi"><span>Client in</span><b>${usd(totals.clientIn)}</b><small>invoiced</small></div>
      <div class="kpi"><span>Tax · ${taxPercent(taxPct())}%</span><b>${usd(taxAmt)}</b><small>of client in</small></div>
      <div class="kpi"><span>After tax</span><b>${usd(totals.afterTax)}</b></div>
      <div class="kpi"><span>Crew payable</span><b>${usd(totals.empl)}</b><small>to pay out</small></div>
    </div>`;
}

function moneyAllClientsBodyHtml() {
  const ready = ensureOverviewSnapshots();
  const { rows, totals, months, ready: readyCount } = aggregateOverviewByClient();
  const loading = !ready || state.overviewLoading;
  const period = moneyPeriodLabel();
  const bodyRows = rows
    .map((r) => {
      const muted = !r.clientIn ? " muted" : "";
      const cell = (n) => (r.clientIn ? usd(n) : "—");
      const billing = cabinetBillingLabel(clientMeta(r.id).money);
      return `<tr class="overview-row${muted}" data-overview-client="${escapeHtml(r.id)}" role="button" tabindex="0">
        <td>${clientLabelHtml(r.id, r.label)}</td>
        <td>${escapeHtml(billing)}</td>
        <td class="num"><b>${cell(r.clientIn)}</b></td>
        <td class="num hide-sm">${cell(r.afterTax)}</td>
        <td class="num hide-sm">${cell(r.empl)}</td>
        <td class="num">${cell(r.studio)}</td>
      </tr>`;
    })
    .join("");
  const tableBody = loading && !rows.length
    ? `<tr><td colspan="6" class="muted">Loading ${readyCount}/${months.length || 1} months…</td></tr>`
    : bodyRows || `<tr><td colspan="6" class="muted">No clients.</td></tr>`;
  const status = !loading && !totals.clientIn
    ? `<div class="fin-empty">No Client in for ${escapeHtml(period)}.</div>`
    : "";
  return `${moneyKpiStripHtml(totals, period)}
    ${status}
    <section class="group fin-card overview-card">
      <div class="hours-group-h">By client</div>
      <div class="fin-scroll">
        <table class="fin-table overview-table">
          <thead><tr>
            <th>Client</th>
            <th>Billing</th>
            <th class="num">Client in</th>
            <th class="num hide-sm">After tax</th>
            <th class="num hide-sm">Crew</th>
            <th class="num">Studio</th>
          </tr></thead>
          <tbody>${tableBody}</tbody>
          <tfoot><tr>
            <td>Total</td>
            <td></td>
            <td class="num"><b>${usd(totals.clientIn)}</b></td>
            <td class="num hide-sm">${usd(totals.afterTax)}</td>
            <td class="num hide-sm">${usd(totals.empl)}</td>
            <td class="num">${usd(totals.studio)}</td>
          </tr></tfoot>
        </table>
      </div>
    </section>`;
}

function moneyClientPeriodBooks(cid) {
  ensureMoneyPeriodDefaults();
  const months = moneyMonthsBetween(state.moneyPeriodFrom, state.moneyPeriodTo);
  let clientIn = 0;
  let afterTax = 0;
  let empl = 0;
  let studio = 0;
  let ready = 0;
  let fx = nbuRate();
  let tax = taxPct();
  const byMonth = [];
  let latestFin = null;
  for (const m of months) {
    const snap = state.finSnapCache[m];
    if (!snap) continue;
    ready += 1;
    const fin = financeFromApi(snap);
    latestFin = fin;
    fx = fin.fx || fx;
    tax = fin.tax ?? tax;
    const g = (fin.byClient || []).find((row) => row.id === cid) || {};
    const row = {
      ym: m,
      clientIn: Number(g.clientIn) || 0,
      afterTax: Number(g.afterTax) || 0,
      empl: Number(g.empl) || 0,
      studio: Number(g.studio) || 0,
      label: g.label || clientMeta(cid).label,
      byLine: g.byLine || [],
      projects: g.projects || 0,
      hours: g.hours || 0,
      money: g.money,
    };
    byMonth.push(row);
    clientIn += row.clientIn;
    afterTax += row.afterTax;
    empl += row.empl;
    studio += row.studio;
  }
  return { clientIn, afterTax, empl, studio, byMonth, months, ready, fx, tax, latestFin };
}

function moneyOneClientBodyHtml(cid) {
  const readySnaps = ensureOverviewSnapshots();
  const books = moneyClientPeriodBooks(cid);
  const period = moneyPeriodLabel();
  const loading = !readySnaps || state.overviewLoading;
  const single = moneyPeriodIsSingle();
  const totals = {
    clientIn: books.clientIn,
    afterTax: books.afterTax,
    empl: books.empl,
    studio: books.studio,
  };
  if (loading) {
    return `${moneyKpiStripHtml(totals, period)}
      <section class="group fin-card overview-card">
        <div class="fin-scroll">
          <table class="fin-table overview-table">
            <thead><tr>
              <th>Month</th>
              <th class="num">Client in</th>
              <th class="num hide-sm">After tax</th>
              <th class="num hide-sm">Crew</th>
              <th class="num">Studio</th>
            </tr></thead>
            <tbody><tr><td colspan="5" class="muted">Loading ${books.ready}/${books.months.length || 1} months…</td></tr></tbody>
          </table>
        </div>
      </section>`;
  }
  if (single) {
    syncMoneyPeriodToBoardMonth();
    ensureFinanceSnapshot();
    const fin =
      state.finApi && state.finApiMonth === state.month ? financeFromApi(state.finApi) : financeSnapshot();
    const pct = taxPercent(fin.tax);
    const liveGroup = isSpInvoiceBooks()
      ? { ...(spFixed(fin)?.books || {}), id: "superplay" }
      : financeClient(fin);
    const liveBooks = studioBooks(liveGroup, fin);
    if (cid === "superplay" || isSpInvoiceBooks()) {
      return `<section class="fin month-calc money-one">
        ${moneySuperPlayStripHtml(fin, liveBooks, pct)}
        ${superPlayMonthBodyHtml(fin)}
      </section>`;
    }
    return `<section class="fin month-calc">
        ${moneyKpiStripHtml(liveBooks, period)}
        ${finRatesHtml(fin, pct)}
        ${renderStudio(fin, { rates: false })}
        ${renderMonthHowIn(fin)}
      </section>`;
  }
  const monthRows = books.byMonth
    .map(
      (r) => `<tr class="overview-row" data-period-jump="${escapeHtml(r.ym)}" role="button" tabindex="0">
        <td>${escapeHtml(monthLabel(r.ym))}</td>
        <td class="num"><b>${usd(r.clientIn)}</b></td>
        <td class="num hide-sm">${usd(r.afterTax)}</td>
        <td class="num hide-sm">${usd(r.empl)}</td>
        <td class="num">${usd(r.studio)}</td>
      </tr>`
    )
    .join("");
  const group = {
    id: cid,
    label: clientMeta(cid).label,
    clientIn: books.clientIn,
    afterTax: books.afterTax,
    empl: books.empl,
    studio: books.studio,
  };
  const finStub = { fx: books.fx, tax: books.tax, month: period };
  return `<section class="fin month-calc">
      ${moneyKpiStripHtml(totals, period)}
      <section class="group fin-card fin-ledger-card">
        ${renderStudioGroup(group, finStub)}
      </section>
      <section class="group fin-card overview-card">
        <div class="fin-scroll">
          <table class="fin-table overview-table">
            <thead><tr>
              <th>Month</th>
              <th class="num">Client in</th>
              <th class="num hide-sm">After tax</th>
              <th class="num hide-sm">Crew</th>
              <th class="num">Studio</th>
            </tr></thead>
            <tbody>${monthRows || `<tr><td colspan="5" class="muted">No Client in for ${escapeHtml(period)}.</td></tr>`}</tbody>
          </table>
        </div>
      </section>
    </section>`;
}

function bindMoneyPeriodJump() {
  $("board")?.querySelectorAll("[data-period-jump]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const ym = btn.dataset.periodJump;
      if (!ym) return;
      applyMoneyPeriodRange(ym, ym);
    });
  });
}

function bindFinanceCopyButtons(root) {
  (root || $("board"))?.querySelectorAll(".fin-copy").forEach((btn) => {
    btn.addEventListener("click", async (e) => {
      e.preventDefault();
      const copy = payCopyFromRow(btn.closest("tr"));
      const ok = copy ? await copyText(copy.value) : false;
      toast(ok ? "Copied" : "Could not copy");
    });
  });
}

function renderClose() {
  if (!isFinance()) {
    state.view = "board";
    render();
    return;
  }
  // Money · Month = client scope (All | one) + period, then calculator / all-client table.
  if (!state.moneyClient) state.moneyClient = "all";
  ensureNbu();
  ensureExcelHours();
  ensureMoneyPeriodDefaults();
  const scope = state.moneyClient || "all";
  if (scope !== "all") {
    if (scope !== activeClientId()) setBoardClient(scope);
    state.hoursClient = scope;
  }
  // Period owns the board month on Money · Month (after client switch / adoptPreferredMonth).
  syncMoneyPeriodToBoardMonth();
  const body =
    scope === "all"
      ? `<section class="fin money-overview">${moneyAllClientsBodyHtml()}</section>`
      : moneyOneClientBodyHtml(scope);
  $("board").innerHTML = moneyPageChrome({
    body,
    clients: !isPhone(),
    allClients: true,
    period: !isPhone(),
  });
  bindCabinetSectionTabs();
  bindMoneyClientSwitch("close", { all: true });
  bindMoneyPeriodPicker();
  bindMoneyClientRows();
  bindMoneyPeriodJump();
  if (scope !== "all" && moneyPeriodIsSingle()) {
    bindStudioPay();
    bindMonthInvoiceActions();
  }
}

function renderPayouts() {
  if (!isFinance()) {
    state.view = "board";
    render();
    return;
  }
  // Money · Payouts = pay people. No Drive strip / essays / card-edit bank (Team owns bank data).
  ensureNbu();
  ensureExcelHours();
  ensureFinanceSnapshot();
  const fin =
    state.finApi && state.finApiMonth === state.month ? financeFromApi(state.finApi) : financeSnapshot();
  if (!state.moneyClient) state.moneyClient = "all";
  const scope = state.moneyClient || "all";
  const withBoardClient = (cid, fn) => {
    const prev = state.boardClient;
    state.boardClient = knownClientId(cid);
    try {
      return fn();
    } finally {
      state.boardClient = prev;
    }
  };
  const body =
    scope === "all"
      ? liveClients()
          .map((c) =>
            withBoardClient(
              c.id,
              () =>
                `<section class="payouts-client"><h3 class="fin-dir-title">${escapeHtml(c.label)}</h3>${payoutsSummaryStripHtml(fin)}${renderEmployees(fin)}</section>`,
            ),
          )
          .join("")
      : (() => {
          if (scope !== state.boardClient) state.boardClient = knownClientId(scope);
          return `${payoutsSummaryStripHtml(fin)}${renderEmployees(fin)}`;
        })();
  $("board").innerHTML = moneyPageChrome({
    body,
    clients: !isPhone(),
    allClients: true,
    actions: isPhone() ? "" : finNbuFieldHtml(fin.fx),
  });
  bindCabinetSectionTabs();
  bindMoneyClientSwitch("payouts", { all: true });
  bindEmployeePay();
  bindFinanceCopyButtons();
}

function financeLineRow(row, fin, quote, hideShifts, groupHours) {
  const base = Number(groupHours) || Number(fin.totalHours) || 0;
  const share = base ? Math.round((row.hours / base) * 100) : 0;
  const rate = Number(row.rate) || (row.direction === "playables" ? fin.playableClientRate || 40 : fin.clientRate);
  const label = row.label || `${row.direction === "playables" ? "Playable" : "MGX"} ${row.line}`;
  const quoteCells = quote
    ? `<td class="num hide-sm">${row.quotedHours ? hoursLabel(row.quotedHours) : "—"}</td>
        <td class="num hide-sm">${row.quotedBill ? usd(row.quotedBill) : "—"}</td>`
    : "";
  const shiftsCell = hideShifts
    ? ""
    : `<td class="num hide-sm">${Number(row.shifts || 0).toFixed(1)}</td>`;
  return `<tr>
        <td><span class="pill ${row.direction === "playables" ? "dep-playables" : "dep-MGX"}">${escapeHtml(label)}</span></td>
        <td class="num">${row.projects}</td>
        ${shiftsCell}
        <td class="num">${hoursLabel(row.hours)}</td>
        <td class="num hide-sm">${usd(rate)}</td>
        <td class="num"><b>${usd(row.bill)}</b></td>
        ${quoteCells}
        <td class="num muted hide-sm">${share}%</td>
        <td class="hide-sm"></td>
      </tr>`;
}

function financeClient(fin) {
  const cid = activeClientId();
  const found = (fin.byClient || []).find((g) => g.id === cid);
  if (found) return found;
  return {
    id: cid,
    label: clientMeta(cid).label,
    money: cid === "slotomania" ? "quote_po" : cid === "playtika" ? "prepaid_hours" : "month_end",
    // Never fall back to SuperPlay byLine for Playtika / Slotomania.
    byLine: cid === "superplay" ? fin.byLine || [] : [],
    hours: 0,
    shifts: 0,
    clientIn: 0,
    afterTax: 0,
    empl: 0,
    studio: 0,
    projects: 0,
  };
}

function monthInvoiceActionsHtml(group, fin) {
  if (!group) return "";
  if (group.id === "superplay" || isSpInvoiceBooks()) {
    const fixed = isSpInvoiceBooks() ? spFixed(fin) || {} : null;
    const lines = group.byLine || [];
    const hasWork = fixed
      ? Boolean(fixed.books?.clientIn || fixed.packCount || fixed.mgx?.clientIn || fixed.hourlyPlay?.clientIn || (fixed.packs || []).length)
      : lines.some((row) => row.hours);
    return `<div class="month-invoice-actions">
      <button type="button" class="btn" id="btnOpenFolder">Open MGX folder</button>
      <button type="button" class="btn" id="btnOpenFolderPlay">Open Playable folder</button>
      <button type="button" class="btn primary" id="btnCreateInvoices"${hasWork ? "" : " disabled"}>Create SuperPlay invoices</button>
    </div>`;
  }
  if (group.id === "playtika") {
    const root = clientMeta("playtika").driveRoot || "";
    const calc = clientMeta("playtika").driveCalc || "";
    if (!root && !calc) return "";
    return `<div class="month-invoice-actions">
      ${root ? `<a class="btn" href="${escapeHtml(root)}" target="_blank" rel="noreferrer">Open Playtika Drive</a>` : ""}
      ${calc ? `<a class="btn" href="${escapeHtml(calc)}" target="_blank" rel="noreferrer">Open CALC</a>` : ""}
    </div>`;
  }
  return "";
}

function renderClientGroup(group, fin, opts = {}) {
  const quiet = Boolean(opts.quiet);
  const quote = group.money === "quote_po";
  const hideShifts = group.id === "playtika" || group.id === "slotomania";
  const lines = group.byLine || [];
  const lineRows = lines.map((row) => financeLineRow(row, fin, quote, hideShifts, group.hours)).join("");
  const quoteHead = quote ? `<th class="num hide-sm">Quote h</th><th class="num hide-sm">Quote $</th>` : "";
  const quoteFoot = quote
    ? `<td class="num hide-sm">${group.quotedHours ? hoursLabel(group.quotedHours) : "—"}</td>
            <td class="num hide-sm">${group.quotedIn ? usd(group.quotedIn) : "—"}</td>`
    : "";
  // Invoice/Drive actions sit under the table via monthInvoiceActionsHtml — not in the foot cell.
  const shiftsHead = hideShifts ? "" : `<th class="num hide-sm">Shifts</th>`;
  const shiftsFoot = hideShifts ? "" : `<td class="num hide-sm">${Number(group.shifts || 0).toFixed(1)}</td>`;
  return `
    <section class="group fin-card">
      ${quiet ? "" : `<h3 class="fin-client-h">${escapeHtml(group.label || "Client")}</h3>`}
      <div class="fin-scroll">
        <table class="fin-table">
          <thead><tr><th>Line</th><th class="num">Projects</th>${shiftsHead}<th class="num">Hours</th><th class="num hide-sm">Rate</th><th class="num">CLIENT IN</th>${quoteHead}<th class="num hide-sm">Share</th></tr></thead>
          <tbody>${lineRows || `<tr><td colspan="7" class="muted">No hours this month.</td></tr>`}</tbody>
          <tfoot><tr>
            <td>${escapeHtml((group.label || "").toUpperCase())}</td>
            <td class="num">${group.projects || 0}</td>
            ${shiftsFoot}
            <td class="num">${hoursLabel(group.hours || 0)}</td>
            <td class="hide-sm"></td>
            <td class="num">${usd(group.clientIn || 0)}</td>
            ${quoteFoot}
            <td class="hide-sm"></td>
          </tr></tfoot>
        </table>
      </div>
      ${opts.invoices ? monthInvoiceActionsHtml(group, fin) : ""}
    </section>`;
}

/** Month calculator: how CLIENT IN is built + invoice/Drive actions. */
function renderMonthHowIn(fin) {
  if (isSpInvoiceBooks()) {
    const fixed = spFixed(fin) || {};
    const books = fixed.books || {};
    const mgx = fixed.mgx || {};
    const hourlyPlay = fixed.hourlyPlay || {};
    const playRate = Number(hourlyPlay.rate) || 40;
    const packCount = fixed.packCount || (fixed.packs || []).length || 0;
    const billable = fixed.billablePackCount ?? packCount;
    const covered = fixed.coveredPackCount || 0;
    const dmLabel = covered
      ? `DM fixed · ${billable} × $1100 · ${covered} prepaid`
      : `DM fixed · ${packCount} × $1100`;
    if (!(books.clientIn || packCount || mgx.clientIn || hourlyPlay.clientIn || fixed.prepaid?.active)) {
      return "";
    }
    return `<div class="month-how">
      <div class="fin-kpis">
        <div class="kpi"><b>${usd(mgx.clientIn || 0)}</b><span>MGX · hours × $35</span></div>
        <div class="kpi"><b>${usd(hourlyPlay.clientIn || 0)}</b><span>Playables · × $${playRate}</span></div>
        <div class="kpi"><b>${usd(fixed.clientIn || 0)}</b><span>${dmLabel}</span></div>
        <div class="kpi"><b>${usd(books.clientIn || 0)}</b><span>TOTAL</span></div>
      </div>
      ${dmPrepaidHtml(fin)}
      ${monthInvoiceActionsHtml({ id: "superplay" }, fin)}
    </div>`;
  }
  const group = financeClient(fin);
  if (!(group.projects || (group.byLine || []).length || group.clientIn)) {
    return emptyStateHtml(`No hours in ${monthLabel(fin.month) || fin.month}.`, "");
  }
  return `<div class="month-how">${renderClientGroup(group, fin, { quiet: true, invoices: true })}</div>`;
}

function moneySuperPlayStripHtml(fin, books, pct) {
  const fixed = spFixed(fin) || {};
  const mgx = fixed.mgx || {};
  const hourly = fixed.hourlyPlay || {};
  const playRate = Number(hourly.rate) || 40;
  const packCount = fixed.packCount || (fixed.packs || []).length || 0;
  const covered = fixed.coveredPackCount || 0;
  const billable = fixed.billablePackCount ?? packCount;
  const taxAmt = Math.max(0, Number(books.clientIn || 0) - Number(books.afterTax || 0));
  const dmNote = covered ? `${covered} prepaid` : `${packCount} packs`;
  const invoices = books.clientIn ? "this month" : "no client in";
  return `<div class="fin-kpis overview-kpis calm-money-kpis money-sp-strip" data-client-in="${Number(books.clientIn) || 0}">
      <div class="kpi is-hero"><span>Total client in</span><b>${usd(books.clientIn || 0)}</b><small>${escapeHtml(invoices)}</small></div>
      <div class="kpi"><span>MGX · hours × $35</span><b>${usd(mgx.clientIn || 0)}</b><small>${fmtReportNum(mgx.hours || 0, 1)} h</small></div>
      <div class="kpi"><span>Playables hourly · × $${playRate}</span><b>${usd(hourly.clientIn || 0)}</b><small>${fmtReportNum(hourly.hours || 0, 1)} h</small></div>
      <div class="kpi"><span>DM fixed · ${billable} × $1100</span><b>${usd(fixed.clientIn || 0)}</b><small>${escapeHtml(dmNote)}</small></div>
      <div class="kpi"><span>Tax · <input id="finTaxPct" class="fin-tax-in" type="text" inputmode="decimal" autocomplete="off" spellcheck="false" value="${escapeHtml(String(pct))}" aria-label="Tax percent" />%</span><b data-sp-tax>−${usd(taxAmt)}</b><small>of client in</small></div>
    </div>`;
}

function superPlayMonthBodyHtml(fin) {
  const fixed = spFixed(fin) || {};
  const tasks = (state.db?.tasks || []).filter((t) => taskMonth(t) === state.month && clientOf(t) === "superplay");
  const mgxTasks = tasks.filter((t) => !isPlayables(t));
  const hourlyTasks = tasks.filter((t) => isPlayables(t) && playableBillingMode(t) !== "fixed");
  const packs = fixed.packs || [];
  const playRate = Number(fixed.hourlyPlay?.rate) || 40;
  const mgxRate = Number(state.db?.meta?.clientRateUsd) || 35;
  const mgxRows = mgxTasks
    .map((t) => {
      const h = hoursOf(t);
      return `<tr><td>${escapeHtml(pipeTaskParts(t).title || t.name)}</td><td class="num">${fmtReportNum(h, 1)}</td><td class="num">${usd(h * mgxRate)}</td></tr>`;
    })
    .join("");
  const hourlyRows = hourlyTasks
    .map((t) => {
      const h = hoursOf(t);
      return `<tr><td>${escapeHtml(pipeTaskParts(t).title || t.name)}</td><td>${escapeHtml(taskLine(t) || "")}</td><td class="num">${fmtReportNum(h, 1)}</td><td class="num">${usd(h * playRate)}</td></tr>`;
    })
    .join("");
  const packRows = packs
    .map((pack) => {
      const seats = (pack.people || []).map((s) => s.seat).filter(Boolean).join(" · ") || "—";
      const prepaid = pack.prepaid ? " · prepaid" : "";
      return `<tr><td>${escapeHtml(pipeTaskParts({ name: pack.name }).title || pack.name)}</td><td>${escapeHtml(pack.line || "")}</td><td class="num">${fmtReportNum(pack.hours || 0, 1)}</td><td class="num">${usd(pack.clientIn || 0)}</td><td>${escapeHtml(seats)}${prepaid}</td></tr>`;
    })
    .join("");
  const packHours = packs.reduce((s, p) => s + (Number(p.hours) || 0), 0);
  const packIn = packs.reduce((s, p) => s + (Number(p.clientIn) || 0), 0);
  return `<div class="money-sp-actions">
      <span class="money-sp-note">Same split as invoices: MGX hourly · all Playables except DM (hourly) · DM packs at $1100.</span>
      ${monthInvoiceActionsHtml({ id: "superplay" }, fin)}
    </div>
    ${dmPrepaidHtml(fin)}
    <div class="hours-group">
      <div class="hours-group-h">1 · MGX (hourly) <span>${mgxTasks.length} projects · ${fmtReportNum(fixed.mgx?.hours || 0, 1)} h × $${mgxRate}</span></div>
      ${
        mgxRows
          ? `<div class="fin-scroll"><table class="fin-table"><thead><tr><th>Project</th><th class="num">Hours</th><th class="num">Client $</th></tr></thead><tbody>${mgxRows}</tbody></table></div>`
          : `<p class="io-empty">No MGX hours this month.</p>`
      }
    </div>
    <div class="hours-group">
      <div class="hours-group-h">2 · Playables · Hourly <span>${hourlyTasks.length} projects</span></div>
      ${
        hourlyRows
          ? `<div class="fin-scroll"><table class="fin-table"><thead><tr><th>Project</th><th>Line</th><th class="num">Hours</th><th class="num">Client $</th></tr></thead><tbody>${hourlyRows}</tbody></table></div>`
          : `<p class="io-empty">No hourly Playables this month.</p>`
      }
    </div>
    <div class="hours-group">
      <div class="hours-group-h">3 · Playables · Fixed DM <span>${packs.length} pack${packs.length === 1 ? "" : "s"} × $1100</span></div>
      ${
        packRows
          ? `<div class="fin-scroll"><table class="fin-table"><thead><tr><th>Playable</th><th>Line</th><th class="num">Hours</th><th class="num">Client $</th><th>Seats</th></tr></thead><tbody>${packRows}<tr class="sp-dir-total"><td>Total</td><td></td><td class="num">${fmtReportNum(packHours, 1)}</td><td class="num">${usd(packIn)}</td><td></td></tr></tbody></table></div>`
          : `<p class="io-empty">No DM packs this month.</p>`
      }
    </div>`;
}

function bindMonthInvoiceActions() {
  $("btnCreateInvoices")?.addEventListener("click", () => createMonthInvoices());
  $("btnOpenFolder")?.addEventListener("click", () => openInvoiceFolder("mgx"));
  $("btnOpenFolderPlay")?.addEventListener("click", () => openInvoiceFolder("playables"));
}

function openDriveFolder(url) {
  const href = String(url || "").trim();
  if (!href) return false;
  window.open(href, "_blank", "noopener,noreferrer");
  return true;
}

async function openInvoiceFolder(direction) {
  const dir = direction === "playables" ? "playables" : "mgx";
  const out = await api("/api/finance/invoice/reveal", { month: state.month, role: me().role, direction: dir });
  const url = dir === "playables" ? out.playableFolderUrl || out.folderUrl : out.folderUrl;
  const path = dir === "playables" ? out.playableFolderPath || out.folderPath : out.folderPath;
  if (out.error || !url) {
    toast(out.error || "Could not open the Drive invoice folder");
    return;
  }
  openDriveFolder(url);
}

async function createMonthInvoices() {
  const btn = $("btnCreateInvoices");
  if (btn?.classList.contains("is-busy")) return;
  setBusy(btn, true, "Writing Word + PDF to Drive…");
  let out = {};
  try {
    out = await api("/api/finance/invoice", {
      line: "ALL",
      month: state.month,
      role: me().role,
      nbuRate: nbuRate(),
    });
  } finally {
    setBusy(btn, false);
  }
  if (out.error || !out.ok) {
    toast(out.error || "Could not create the invoices");
    return;
  }
  const n = (out.drive?.uploaded || out.files || []).length;
  if (out.folderUrl) openDriveFolder(out.folderUrl);
  if (out.playableFolderUrl) openDriveFolder(out.playableFolderUrl);
  const pdfNote = out.pdfReady ? "" : ` · ${out.pdfError || "PDF skipped"}`;
  toast(`Created ${n} files in Drive${pdfNote}`);
}

function studioBooks(group, fin) {
  const clientIn = Number(group.clientIn) || 0;
  const empl = Number(group.empl) || 0;
  const afterTax = group.afterTax != null ? Number(group.afterTax) : clientIn - clientIn * (fin.tax || 0);
  const studio = group.studio != null ? Number(group.studio) : afterTax - empl;
  return { clientIn, afterTax, empl, studio };
}
/** Instructional essays off — labels/layout must carry the meaning. */
function surfaceNoteHtml(_innerHtml) {
  return "";
}

function renderStudioGroup(group, fin) {
  const books = studioBooks(group, fin);
  // Ledger reading order: inflow → after tax → crew payable → studio remainder.
  const rows = [
    { key: "clientIn", label: "CLIENT IN", cls: "fin-row-in" },
    { key: "afterTax", label: "After tax", cls: "fin-row-sub" },
    { key: "empl", label: "Crew payable", cls: "fin-row-pay" },
    { key: "studio", label: "Studio remainder", cls: "fin-row-total" },
  ];
  const body = rows
    .map((row) => {
      const amt = books[row.key === "afterTax" ? "afterTax" : row.key];
      return `<tr class="${escapeHtml(row.cls)}" data-row="${escapeHtml(row.key)}">
        <td>${escapeHtml(row.label)}</td>
        <td class="num" data-uah-amt data-usd-amt="${amt}">${uah(amt * fin.fx)}</td>
        <td class="num" data-usd>${usd(amt)}</td>
      </tr>`;
    })
    .join("");
  return `
    <div class="fin-dir-block">
      <h3 class="fin-client-h">${escapeHtml(group.label || "Client")}</h3>
      <div class="fin-scroll">
        <table class="fin-table fin-studio-table fin-ledger" data-client-in="${books.clientIn}" data-empl="${books.empl}">
          <thead><tr><th></th><th class="num">UAH</th><th class="num">USD</th></tr></thead>
          <tbody>${body}</tbody>
        </table>
      </div>
    </div>`;
}

function finNbuFieldHtml(fx, { label = "Mono USD/UAH" } = {}) {
  const shown = Number.isFinite(Number(fx)) ? Number(fx).toFixed(2).replace(".", ",") : "";
  const src = String(state.nbu?.source || state.finApi?.nbu?.source || "").toLowerCase();
  const side = String(state.nbu?.side || state.finApi?.nbu?.side || "").toLowerCase();
  const srcLab =
    src === "monobank"
      ? "Monobank"
      : src === "nbu"
        ? "NBU"
        : src === "fallback"
          ? "sample"
          : src || "live";
  // Read-only: FX comes from Monobank via /api/nbu — no manual typing.
  const srcBit = src === "monobank" || srcLab === "Monobank" ? " · Monobank" : src === "nbu" ? " · NBU" : "";
  return `<span class="fin-fx-read">USD/UAH ${escapeHtml(shown || "—")}${srcBit}</span>
      <span class="fin-rate-field" hidden>
      <input id="finNbu" class="fin-nbu-in" type="text" inputmode="decimal" autocomplete="off" spellcheck="false" value="${escapeHtml(shown)}" aria-label="Monobank USD/UAH" readonly tabindex="-1" />
    </span>`;
}

function payoutsSummaryStripHtml(fin) {
  const cid = activeClientId();
  const fx = Number(fin?.fx) || nbuRate();
  if (cid === "slotomania") {
    const totals = slPayView(fin).totals || {};
    return `<div class="fin-kpis sl-pay-kpis">
        <div class="kpi is-hero"><span>Due · ${totals.dueCount || 0} playable${totals.dueCount === 1 ? "" : "s"}</span><b>${usd(totals.dueUsd || 0)}</b></div>
        <div class="kpi"><span>Paid · ${totals.paidCount || 0}</span><b>${usd(totals.paidUsd || 0)}</b></div>
        <div class="kpi"><span>Waiting · ${totals.waitingCount || 0}</span><b>${usd(totals.waitingUsd || 0)}</b><small>hours not approved</small></div>
      </div>`;
  }
  let toPay = 0;
  let paid = 0;
  let people = 0;
  const add = (amt, isPaid) => {
    const n = Number(amt) || 0;
    if (isPaid) paid += n;
    else toPay += n;
    people += 1;
  };
  if (isSpInvoiceBooks()) {
    for (const row of fin.payroll || []) {
      if (employeeInDirection(row, "mgx")) add(employeeDirHours(row, "mgx") * employeeDirRate(row, "mgx"), employeePaidLookup(fin, row.person.id, "mgx", "hourly"));
      if (employeeInDirection(row, "playables")) {
        const hourlyIds = new Set((spHourlyPlayPayroll(fin) || []).map((r) => r.person?.id || r.id));
        if (hourlyIds.has(row.person.id)) add(employeeDirHours(row, "playables") * employeeDirRate(row, "playables"), employeePaidLookup(fin, row.person.id, "playables", "hourly"));
      }
    }
    for (const row of spFixed(fin)?.payroll || []) {
      const dueUsd = row.payDueUsd ?? row.payUsd ?? 0;
      const duePay = row.payDueWithFopUsd ?? row.payWithFopUsd ?? dueUsd;
      const coveredOnly = dueUsd <= 0 && (row.packsCovered || 0) > 0;
      add(duePay, coveredOnly || employeePaidLookup(fin, row.id, "playables", "fixed"));
    }
  } else {
    for (const row of fin.payroll || []) {
      if (!employeeInDirection(row, "mgx")) continue;
      add(employeeDirHours(row, "mgx") * employeeDirRate(row, "mgx"), employeePaidLookup(fin, row.person.id, "mgx", "hourly"));
    }
  }
  const label = clientMeta(cid).label;
  return `<div class="fin-kpis">
      <div class="kpi is-hero"><span>To pay · ${escapeHtml(label)}</span><b>${usd(toPay)}</b><small>${people} people · ${escapeHtml(monthLabel(state.month).split(" ")[0] || "")}</small></div>
      <div class="kpi"><span>In UAH</span><b>${uah(toPay * fx)}</b><small>at ${escapeHtml(String(fx))} ₴/$</small></div>
      <div class="kpi"><span>Paid</span><b>${usd(paid)}</b></div>
    </div>`;
}

function finRatesHtml(fin, pct) {
  return `<div class="fin-rates is-quiet">
      ${finNbuFieldHtml(fin.fx, { label: "Mono" })}
      <label class="fin-rate-label">Tax <span class="fin-tax-line fin-rate-field">
        <input id="finTaxPct" class="fin-tax-in" type="text" inputmode="decimal" autocomplete="off" spellcheck="false" value="${escapeHtml(String(pct))}" aria-label="Tax percent" />
        <span class="fin-rate-steppers" aria-hidden="true">
          <button type="button" class="fin-rate-step" data-fin-nudge="tax" data-dir="1" tabindex="-1">▴</button>
          <button type="button" class="fin-rate-step" data-fin-nudge="tax" data-dir="-1" tabindex="-1">▾</button>
        </span>
        <span>%</span>
      </span></label>
    </div>`;
}

function renderStudio(fin, opts = {}) {
  const withRates = opts.rates !== false;
  if (isSpInvoiceBooks()) return renderSuperPlayStudio(fin, { rates: withRates });
  const pct = taxPercent(fin.tax);
  const group = financeClient(fin);
  const empty = !(group.projects || group.clientIn) ? `<div class="fin-empty">No hours in ${escapeHtml(fin.month)}.</div>` : "";
  const blocks = renderStudioGroup(group, fin);
  return `
    <section class="group fin-card fin-ledger-card">
      ${empty}
      ${blocks}
      ${withRates ? finRatesHtml(fin, pct) : ""}
    </section>`;
}

function renderSuperPlayStudio(fin, opts = {}) {
  const withRates = opts.rates !== false;
  const pct = taxPercent(fin.tax);
  const fixed = spFixed(fin) || {};
  const books = fixed.books || {};
  const mgx = fixed.mgx || {};
  const hourlyPlay = fixed.hourlyPlay || {};
  const group = {
    id: "superplay",
    label: "SuperPlay",
    clientIn: books.clientIn || 0,
    afterTax: books.afterTax || 0,
    empl: books.empl || 0,
    studio: books.studio || 0,
  };
  const empty = !(books.clientIn || fixed.packCount || mgx.clientIn || hourlyPlay.clientIn)
    ? `<div class="fin-empty">No SuperPlay books in ${escapeHtml(fin.month)}.</div>`
    : "";
  return `
    <section class="group fin-card fin-ledger-card">
      ${empty}
      ${renderStudioGroup(group, fin)}
      ${withRates ? finRatesHtml(fin, pct) : ""}
    </section>`;
}

function studioTaxFraction() {
  const parsed = parseRate($("finTaxPct")?.value);
  if (parsed === null || parsed === false) return taxPct();
  return Math.min(parsed, 100) / 100;
}

function bindStudioPay() {
  bindFinRateFields({ refresh: refreshStudioMoney });
}

function refreshStudioMoney() {
  const root = $("board");
  if (!root) return;
  const fx = employeePayFx();
  const tax = studioTaxFraction();
  const strip = root.querySelector(".money-sp-strip");
  if (strip) {
    const clientIn = Number(strip.dataset.clientIn) || 0;
    const taxEl = strip.querySelector("[data-sp-tax]");
    if (taxEl) taxEl.textContent = `−${usd(clientIn * tax)}`;
  }
  root.querySelectorAll("table.fin-studio-table").forEach((table) => {
    const clientIn = Number(table.dataset.clientIn) || 0;
    const empl = Number(table.dataset.empl) || 0;
    const afterTax = clientIn - clientIn * tax;
    const studio = afterTax - empl;
    const amounts = { clientIn, afterTax, empl, studio };
    table.querySelectorAll("tr[data-row]").forEach((tr) => {
      const usdAmt = amounts[tr.dataset.row];
      const uahEl = tr.querySelector("[data-uah-amt]");
      const usdEl = tr.querySelector("[data-usd]");
      if (uahEl) {
        uahEl.dataset.usdAmt = String(usdAmt);
        uahEl.textContent = uah(usdAmt * fx);
      }
      if (usdEl) usdEl.textContent = usd(usdAmt);
    });
  });
}

async function saveTaxPct(opts = {}) {
  const el = $("finTaxPct");
  const parsed = parseRate(el?.value);
  if (parsed === null) return;
  if (parsed === false || parsed > 100) {
    if (!opts.silent) toast("Tax must be 0–100%");
    return;
  }
  const fraction = parsed / 100;
  if (state.db?.meta) state.db.meta.taxPct = fraction;
  refreshFinanceFxViews();
  const seq = (state._taxSaveSeq = (state._taxSaveSeq || 0) + 1);
  try {
    const out = await api("/api/meta/update", {
      role: me().role,
      month: state.month,
      taxPct: fraction,
    });
    if (seq !== state._taxSaveSeq) return;
    if (out.error || !out.state) {
      toast(out.error || "Could not save tax");
      return;
    }
    applyState(out.state, { render: false, keepFinance: true });
    if (state.db?.meta) state.db.meta.taxPct = fraction;
    if (state.finApi) state.finApi.taxPct = fraction;
    if (el && document.activeElement !== el) el.value = String(parsed);
    refreshFinanceFxViews();
  } finally {
    if (seq === state._taxSaveSeq) state._taxSaveSeq = 0;
  }
}

function payCopy(row) {
  const card = normalizeCard(row.person.bankCard);
  if (card) return { label: formatCard(card), value: card, kind: "card" };
  const iban = normalizeIban(row.person.iban);
  if (iban) return { label: iban, value: iban, kind: "iban" };
  return null;
}

function payCopyFromRow(tr) {
  if (!tr) return null;
  const card = normalizeCard(tr.querySelector(".fin-card-input")?.value || tr.dataset.card);
  if (card) return { label: formatCard(card), value: card, kind: "card" };
  const iban = normalizeIban(tr.querySelector(".fin-iban-input")?.value || tr.dataset.iban);
  if (iban) return { label: iban, value: iban, kind: "iban" };
  return null;
}

function refreshPayCopyButton(tr) {
  const btn = tr?.querySelector(".fin-copy");
  if (!btn) return;
  const copy = payCopyFromRow(tr);
  btn.disabled = !copy;
  btn.textContent = copy ? `Copy ${copy.kind}` : "Copy";
}

function employeeDirHours(row, dir) {
  if (dir === "slotomania") return Number(row.hoursSl) || 0;
  if (dir === "playables") return Number(row.hoursPlay) || 0;
  // Playtika MGX lives on hoursPt — never mix into SuperPlay hoursMgx.
  if (activeClientId() === "playtika") return Number(row.hoursPt) || 0;
  return Number(row.hoursMgx) || 0;
}
function employeeDirRate(row, dir) {
  const named = Number(dir === "mgx" ? row.rateMgx : row.ratePlay);
  if (Number.isFinite(named) && named >= 0) return named;
  return Number(row.rate) || rolePayRate(row.person);
}
function employeeInDirection(row, dir) {
  // Employeers: only people with hours on this client's open board.
  return employeeDirHours(row, dir) > 0;
}
function employeePaidBtn(personId, dir, paid, mode) {
  const on = Boolean(paid);
  const payMode = normEmployeePayMode(mode);
  return `<button type="button" class="fin-paid-btn ${on ? "is-paid" : "is-unpaid"}" data-person-paid="1" data-id="${escapeHtml(personId)}" data-dir="${escapeHtml(dir || "")}" data-mode="${escapeHtml(payMode)}" data-paid="${on ? "0" : "1"}" data-tip="${on ? "Click to undo" : "Still to pay"}">${on ? "Paid" : "To pay"}</button>`;
}
function employeePayRow(row, dir, fin, mode) {
  const hours = employeeDirHours(row, dir);
  const rate = employeeDirRate(row, dir);
  const usdAmt = hours * rate;
  const card = normalizeCard(row.person.bankCard);
  const iban = normalizeIban(row.person.iban);
  const payMode = normEmployeePayMode(mode || "hourly");
  const paid = employeePaidLookup(fin, row.person.id, dir, payMode);
  const who = finWhoHtml(row.person);
  return `<tr class="fin-pay-row" data-id="${row.person.id}" data-dir="${dir}" data-mode="${payMode}" data-hours="${hours}" data-fallback="${rate}" data-all-hours="${row.allHours ? "1" : "0"}" data-card="${escapeHtml(card)}" data-iban="${escapeHtml(iban)}">
        <td>${who}</td>
        <td class="num">${hoursLabel(hours)}</td>
        <td class="num"><input class="fin-person-rate" data-id="${row.person.id}" data-dir="${dir}" type="number" min="0" step="0.5" data-unit="$/h" value="${rate}" /></td>
        <td class="num" data-usd>${usd(usdAmt)}</td>
        <td class="num" data-uah><b>${uah(usdAmt * nbuRate())}</b></td>
        <td>${employeePaidBtn(row.person.id, dir, paid, payMode)}</td>
        <td>${payAccountCellHtml(row)}</td>
      </tr>`;
}
function employeeTable(title, rows, unRow, emplUsd, emplUah, dir, fin, mode) {
  const payMode = normEmployeePayMode(mode || "hourly");
  const body = rows.map((row) => employeePayRow(row, dir, fin, payMode)).join("");
  return `
      <div class="fin-dir-block" data-pay-mode="${escapeHtml(payMode)}">
        <h3 class="fin-dir-title">${escapeHtml(title)}</h3>
        <div class="fin-scroll">
          <table class="fin-table">
            <thead><tr><th>Person</th><th class="num">Hours</th><th class="num">$/h</th><th class="num">Hours × $/h</th><th class="num">UAH</th><th>Paid</th><th>Card / IBAN</th></tr></thead>
            <tbody>${body}${unRow || ""}</tbody>
            <tfoot><tr><td>Total · ${(rows || []).length} people</td><td class="num" data-empl-hours></td><td></td><td class="num" data-empl-usd>${usd(emplUsd)}</td><td class="num" data-empl-uah>${uah(emplUah)}</td><td></td><td></td></tr></tfoot>
          </table>
        </div>
      </div>`;
}
function renderEmployees(fin) {
  if (activeClientId() === "slotomania") return renderSlotomaniaEmployees(fin);
  if (isSpInvoiceBooks()) return renderSuperPlayEmployees(fin);
  const cid = activeClientId();
  // Playtika is MGX-only.
  const buckets = [{ dir: "mgx", title: "MGX" }];
  const empty = emptyStateHtml(`No hours this month on ${clientMeta(cid).label}.`, "");
  const blocks = buckets
    .map((bucket) => {
      const rows = fin.payroll.filter((row) => employeeInDirection(row, bucket.dir));
      const emplUsd = rows.reduce((s, row) => s + employeeDirHours(row, bucket.dir) * employeeDirRate(row, bucket.dir), 0);
      if (!rows.length) {
        return `<div class="fin-dir-block"><h3 class="fin-dir-title">${escapeHtml(bucket.title)}</h3>${empty}</div>`;
      }
      return employeeTable(bucket.title, rows, "", emplUsd, emplUsd * fin.fx, bucket.dir, fin);
    })
    .join("");
  return `
    <section class="group fin-card">
      ${blocks}
    </section>`;
}

function dmPrepaidHtml(fin) {
  const prep = spFixed(fin)?.prepaid;
  if (!prep?.active) return "";
  const rows = (prep.people || [])
    .map(
      (row) => `<tr>
        <td>${escapeHtml(row.name || row.id)} · ${escapeHtml(row.seat || "")}</td>
        <td class="num">${row.packsLeft || 0}</td>
        <td class="num">${usd(row.leftUsd || 0)}</td>
      </tr>`
    )
    .join("");
  return `<div class="fin-dir-block" data-dm-prepaid>
      <h3 class="fin-dir-title">Prepaid DM · ${prep.packsLeft || 0} left</h3>
      <div class="fin-kpis">
        <div class="kpi"><b>${prep.packsLeft || 0}</b><span>packs left</span></div>
        <div class="kpi"><b>${usd(prep.clientLeftUsd || 0)}</b><span>client advance left</span></div>
        <div class="kpi"><b>${usd(prep.peopleLeftUsd || 0)}</b><span>people advance left</span></div>
      </div>
      <div class="fin-scroll">
        <table class="fin-table">
          <thead><tr><th>Person</th><th class="num">Left</th><th class="num">Advance</th></tr></thead>
          <tbody>${rows}</tbody>
        </table>
      </div>
    </div>`;
}

function renderSuperPlayEmployees(fin) {
  const fixed = spFixed(fin) || {};
  const fx = fin.fx || nbuRate();
  const unRow = fin.unassignedProjects
    ? `<tr class="fin-warn-row">
        <td>Unassigned</td>
        <td class="num">${hoursLabel(fin.unassignedHours)}</td>
        <td colspan="5"></td>
      </tr>`
    : "";
  const mgxRows = (fin.payroll || []).filter((row) => employeeInDirection(row, "mgx"));
  const mgxUsd = mgxRows.reduce((s, row) => s + employeeDirHours(row, "mgx") * employeeDirRate(row, "mgx"), 0);
  const mgxBlock =
    mgxRows.length || unRow
      ? employeeTable("1 · MGX (hourly)", mgxRows, unRow, mgxUsd, mgxUsd * fx, "mgx", fin)
      : `<div class="fin-dir-block"><h3 class="fin-dir-title">1 · MGX (hourly)</h3><p class="io-empty">No MGX hours this month.</p></div>`;

  const hourlyRows = spHourlyPlayPayroll(fin);
  const hourlyUsd = hourlyRows.reduce(
    (s, row) => s + employeeDirHours(row, "playables") * employeeDirRate(row, "playables"),
    0
  );
  const hourlyBody = hourlyRows.map((row) => employeePayRow(row, "playables", fin, "hourly")).join("");
  const hourlyTable = hourlyRows.length
    ? `<div class="fin-dir-block" data-pay-mode="hourly">
        <h3 class="fin-dir-title">2 · Playables · Hourly</h3>
        <div class="fin-scroll">
          <table class="fin-table">
            <thead><tr><th>Person</th><th class="num">Hours</th><th class="num">$/h</th><th class="num">Hours × $/h</th><th class="num">UAH</th><th>Paid</th><th>Card / IBAN</th></tr></thead>
            <tbody>${hourlyBody}</tbody>
            <tfoot><tr><td>Total · people</td><td class="num" data-empl-hours></td><td></td><td class="num" data-empl-usd>${usd(hourlyUsd)}</td><td class="num" data-empl-uah>${uah(hourlyUsd * fx)}</td><td></td><td></td></tr></tfoot>
          </table>
        </div>
      </div>`
    : `<div class="fin-dir-block" data-pay-mode="hourly"><h3 class="fin-dir-title">2 · Playables · Hourly</h3><p class="io-empty">No hourly Playables this month.</p></div>`;

  const people = fixed.payroll || [];
  const body = people
    .map((row) => {
      const p = person(row.id) || row;
      const copy = payCopy({ person: p });
      const card = normalizeCard(p.bankCard || row.bankCard);
      const iban = normalizeIban(p.iban || row.iban);
      const isFop = Boolean(row.fop) || personIsFop(p);
      const fopNote = isFop ? "FOP 6%" : "card";
      const dueUsd = row.payDueUsd ?? row.payUsd ?? 0;
      const dueFop = row.fopDueUsd ?? row.fopUsd ?? 0;
      const duePay = row.payDueWithFopUsd ?? row.payWithFopUsd ?? dueUsd;
      const coveredOnly = dueUsd <= 0 && (row.packsCovered || 0) > 0;
      const paid = coveredOnly || employeePaidLookup(fin, row.id, "playables", "fixed");
      const paidCell = coveredOnly
        ? `<span class="fin-paid-btn is-paid is-static">Paid</span>`
        : employeePaidBtn(row.id, "playables", paid, "fixed");
      const seatNote = [(row.seats || []).join(" · ") || row.role || "", fopNote].filter(Boolean).join(" · ");
      const actBtn =
        isFinance() && isFop
          ? `<button type="button" class="btn ghost fin-fop-act" data-fop-act="${escapeHtml(row.id)}">Act</button>`
          : "";
      return `<tr class="fin-pay-row" data-id="${escapeHtml(row.id)}" data-dir="playables" data-mode="fixed" data-card="${escapeHtml(card)}" data-iban="${escapeHtml(iban)}">
        <td>${finWhoHtml(p, { legal: row.legalName || p.legalName || "", seatNote })}</td>
        <td class="num">${row.packs || 0}</td>
        <td class="num">${usd(dueUsd)}</td>
        <td class="num">${isFop ? usd(dueFop) : "—"}</td>
        <td class="num"><b>${usd(duePay)}</b></td>
        <td class="num" data-uah><b>${uah(duePay * fx)}</b></td>
        <td>${paidCell}</td>
        <td><div class="fin-acct-cell">${payAccountCellHtml(copy)}${actBtn}</div></td>
      </tr>`;
    })
    .join("");
  const dueBase = fixed.emplDueBase ?? fixed.emplBase ?? 0;
  const dueFopTotal = fixed.emplDueFop ?? fixed.emplFop ?? 0;
  const dueTotal = fixed.emplDue ?? fixed.empl ?? 0;
  const dmBlock = `
      <div class="fin-dir-block" data-pay-mode="fixed">
        <h3 class="fin-dir-title">3 · Playables · Fixed DM</h3>
        <div class="fin-scroll">
          <table class="fin-table">
            <thead><tr><th>Person</th><th class="num">Packs</th><th class="num">Base $</th><th class="num">FOP</th><th class="num">Pay $</th><th class="num">UAH</th><th>Paid</th><th>Card / IBAN</th></tr></thead>
            <tbody>${body || `<tr><td colspan="8" class="muted">No DM fixed seats this month.</td></tr>`}</tbody>
            <tfoot><tr>
              <td>Total · ${new Set((fixed.payroll || []).map((row) => row.id).filter(Boolean)).size} people</td>
              <td class="num">${fixed.packCount || 0}</td>
              <td class="num">${usd(dueBase)}</td>
              <td class="num">${usd(dueFopTotal)}</td>
              <td class="num">${usd(dueTotal)}</td>
              <td class="num">${uah(dueTotal * fx)}</td>
              <td></td>
              <td></td>
            </tr></tfoot>
          </table>
        </div>
      </div>`;
  return `
    <section class="group fin-card">
      ${mgxBlock}
      ${hourlyTable}
      ${dmBlock}
    </section>`;
}

function slPayView(fin) {
  if (fin.slPlayables || fin.slPay) {
    return { playables: fin.slPlayables || [], totals: fin.slPay || {} };
  }
  const local = slotomaniaPayFromTasks(studioMonthTasks(), fin.payroll, fin.fx);
  return { playables: local.slPlayables, totals: local.slPay };
}

function slPackPeople(playables, ids) {
  const want = new Set(ids || []);
  const merged = new Map();
  for (const pack of playables || []) {
    if (!want.has(pack.id)) continue;
    for (const row of pack.people || []) {
      const cur = merged.get(row.id);
      if (!cur) {
        merged.set(row.id, { ...row, hours: Number(row.hours) || 0, payUsd: Number(row.payUsd) || 0 });
        continue;
      }
      cur.hours += Number(row.hours) || 0;
      cur.payUsd += Number(row.payUsd) || 0;
    }
  }
  return [...merged.values()].sort(
    (a, b) => (a.payOrder || 99) - (b.payOrder || 99) || String(a.name || "").localeCompare(String(b.name || ""))
  );
}

function slPersonOf(row) {
  return (
    person(row.id) || {
      id: row.id,
      name: row.name,
      role: row.role,
      bankCard: row.bankCard,
      iban: row.iban,
      legalName: row.legalName,
      jobTitle: row.jobTitle,
      payOrder: row.payOrder,
    }
  );
}

function slCrewRow(row, opts = {}) {
  const p = slPersonOf(row);
  const hours = Number(row.hours) || 0;
  const rate = Number(row.rate);
  const fallback = Number.isFinite(rate) && rate >= 0 ? rate : employeeDirRate({ person: p, ratePlay: rate }, "slotomania");
  const usdAmt = hours * fallback;
  const card = normalizeCard(p.bankCard);
  const iban = normalizeIban(p.iban);
  const copy = payCopy({ person: p });
  const personPaid = Boolean(row.paid);
  const canToggle = opts.canTogglePaid !== false;
  const rateCell = opts.rateInput
    ? `<input class="fin-person-rate" data-id="${p.id}" data-dir="slotomania" type="number" min="0" step="0.5" data-unit="$/h" value="${fallback}" />`
    : `${fallback}`;
  const who = finWhoHtml(p);
  const paidCell = canToggle
    ? `<button type="button" class="fin-paid-btn ${personPaid ? "is-paid" : "is-unpaid"}" data-sl-person-paid="1" data-task="${escapeHtml(opts.taskId || "")}" data-id="${escapeHtml(p.id)}" data-paid="${personPaid ? "0" : "1"}" data-tip="${personPaid ? "Click to undo" : "Still to pay"}">${personPaid ? "Paid" : "To pay"}</button>`
    : `<span class="fin-paid-btn ${personPaid ? "is-paid" : "is-unpaid"} is-static">${personPaid ? "Paid" : "To pay"}</span>`;
  return `<tr class="fin-pay-row" data-id="${p.id}" data-dir="slotomania" data-hours="${hours}" data-fallback="${fallback}" data-card="${escapeHtml(card)}" data-iban="${escapeHtml(iban)}">
        <td>${who}</td>
        <td class="num">${hoursLabel(hours)}</td>
        <td class="num">${rateCell}</td>
        <td class="num" data-usd>${usd(usdAmt)}</td>
        <td class="num" data-uah><b>${uah(usdAmt * nbuRate())}</b></td>
        <td>${paidCell}</td>
        <td>${payAccountCellHtml(copy)}</td>
      </tr>`;
}

function slCrewTable(people, emplUsd, emplUah, opts = {}) {
  const rateInput = Boolean(opts.rateInput);
  const body = (people || [])
    .map((row) =>
      slCrewRow(row, {
        rateInput,
        taskId: opts.taskId,
        packStatus: opts.packStatus,
        canTogglePaid: opts.canTogglePaid,
      }),
    )
    .join("");
  return `
        <div class="fin-scroll">
          <table class="fin-table">
            <thead><tr><th>Person</th><th class="num">Hours</th><th class="num">$/h</th><th class="num">Hours × $/h</th><th class="num">UAH</th><th>Paid</th><th>Card</th></tr></thead>
            <tbody>${body || `<tr><td colspan="7" class="muted">No crew hours on this playable.</td></tr>`}</tbody>
            <tfoot><tr><td>Total · ${(people || []).length} people</td><td class="num" data-empl-hours></td><td></td><td class="num" data-empl-usd>${usd(emplUsd)}</td><td class="num" data-empl-uah>${uah(emplUah)}</td><td></td><td></td></tr></tfoot>
          </table>
        </div>`;
}

function renderSlotomaniaEmployees(fin) {
  const view = slPayView(fin);
  const playables = view.playables || [];
  const openIds = new Set(playables.filter((p) => p.crewStatus !== "paid").map((p) => p.id));
  state.slPack = new Set([...(state.slPack || [])].filter((id) => openIds.has(id)));
  const picked = [...state.slPack];
  const totals = view.totals || {};
  const empty = `<p class="io-empty">No Slotomania playables this month.</p>`;
  const kpis = `
      <div class="fin-kpis sl-pay-kpis">
        <div class="kpi"><b data-sl-due>${usd(totals.dueUsd || 0)}</b><span>Due · ${totals.dueCount || 0} playable${totals.dueCount === 1 ? "" : "s"}</span></div>
        <div class="kpi"><b data-sl-paid>${usd(totals.paidUsd || 0)}</b><span>Paid · ${totals.paidCount || 0}</span></div>
        <div class="kpi warn"><b data-sl-waiting>${usd(totals.waitingUsd || 0)}</b><span>Waiting · ${totals.waitingCount || 0} (hours not approved)</span></div>
      </div>`;
  const packPeople = slPackPeople(playables, picked);
  const packEmpl = packPeople.reduce((s, r) => s + (Number(r.payUsd) || 0), 0);
  const packNames = playables.filter((p) => picked.includes(p.id)).map((p) => p.name);
  const packBar =
    picked.length >= 2
      ? `<div class="sl-pack" id="slPack">
        <header class="sl-pack-h">
          <div>
            <strong>Pay this pack</strong>
            <span>${escapeHtml(packNames.join(" · "))}</span>
          </div>
          <div class="sl-pack-actions">
            <button type="button" class="btn ghost" id="slPackClear">Clear</button>
            <button type="button" class="btn primary" id="slPackPaid">Mark pack paid</button>
          </div>
        </header>
        ${slCrewTable(packPeople, packEmpl, packEmpl * fin.fx, { rateInput: false, canTogglePaid: false })}
      </div>`
      : "";
  const blocks = playables.length
    ? playables
        .map((pack) => {
          const status = pack.crewStatus || "due";
          const checked = state.slPack.has(pack.id) ? " checked" : "";
          const pick =
            status !== "paid"
              ? `<label class="sl-play-pick"><input type="checkbox" class="sl-pack-pick" data-id="${escapeHtml(pack.id)}"${checked} /> Pack</label>`
              : `<span class="sl-play-pick sl-play-pick-off"></span>`;
          const quoteBits = [];
          if (pack.quoteHours) quoteBits.push(`quote ${hoursLabel(pack.quoteHours)}`);
          if (pack.quoteAmount) quoteBits.push(usd(pack.quoteAmount));
          if (pack.moneyLabel) quoteBits.push(pack.moneyLabel);
          quoteBits.push(`board ${hoursLabel(pack.hours || 0)}`);
          // Waiting / To pay / Paid — “still need to pay” vs “already paid”.
          const payChip =
            status === "waiting"
              ? `<span class="sl-pay-chip waiting">Waiting</span>`
              : `<span class="sl-pay-chip ${status === "paid" ? "paid" : "unpaid"}">${status === "paid" ? "Paid" : "To pay"}</span>`;
          const action =
            status === "paid"
              ? `<button type="button" class="btn ghost sl-mark-paid" data-id="${escapeHtml(pack.id)}" data-paid="0">Undo paid</button>`
              : `<button type="button" class="btn primary sl-mark-paid" data-id="${escapeHtml(pack.id)}" data-paid="1">Mark paid</button>`;
          const meta = quoteBits.length
            ? `<span class="muted sl-play-meta">${escapeHtml(quoteBits.join(" · "))}</span>`
            : "";
          return `<article class="sl-playable is-${status}" data-id="${escapeHtml(pack.id)}" data-status="${status}">
        <header class="sl-play-h">
          ${pick}
          <div class="sl-play-title">
            <h3>${escapeHtml(pack.name)}</h3>
            ${meta}
          </div>
          ${payChip}
          <b class="sl-play-empl" data-play-empl>${usd(pack.emplUsd || 0)}</b>
          ${action}
        </header>
        ${slCrewTable(pack.people, pack.emplUsd || 0, pack.emplUah || 0, {
          rateInput: true,
          taskId: pack.id,
          packStatus: status,
          canTogglePaid: true,
        })}
      </article>`;
        })
        .join("")
    : empty;
  const selectable = playables.filter((p) => (p.crewStatus || "due") !== "paid");
  const pickedOpen = selectable.filter((p) => state.slPack.has(p.id)).length;
  const packAll = selectable.length
    ? `<header class="sl-pack-all-h"><label class="sl-play-pick"><input type="checkbox" class="sl-pack-all"${pickedOpen && pickedOpen === selectable.length ? " checked" : ""} /> Packs</label></header>`
    : "";
  return `
    <section class="group fin-card sl-playables">
      ${packAll}
      ${packBar}
      ${blocks}
    </section>`;
}

function employeePayFx() {
  const n = parseRate($("finNbu")?.value);
  if (n === null || n === false || n <= 0) return nbuRate();
  return n;
}

function refreshEmployeePay() {
  const root = $("board");
  if (!root) return;
  const fx = employeePayFx();
  root.querySelectorAll("table.fin-table").forEach((table) => {
    let empl = 0;
    table.querySelectorAll("tr.fin-pay-row").forEach((tr) => {
      const hours = Number(tr.dataset.hours) || 0;
      const fallback = Number(tr.dataset.fallback);
      const parsed = parseRate(tr.querySelector(".fin-person-rate")?.value);
      const live = root.querySelector(`.sl-playable .fin-person-rate[data-id="${tr.dataset.id}"]`);
      const liveParsed = parseRate(live?.value);
      const rate =
        parsed === null || parsed === false
          ? liveParsed === null || liveParsed === false
            ? Number.isFinite(fallback)
              ? fallback
              : 15
            : liveParsed
          : parsed;
      const usdAmt = hours * rate;
      empl += usdAmt;
      const usdEl = tr.querySelector("[data-usd]");
      const uahEl = tr.querySelector("[data-uah]");
      if (usdEl) usdEl.textContent = usd(usdAmt);
      if (uahEl) uahEl.innerHTML = `<b>${uah(usdAmt * fx)}</b>`;
    });
    const footUsd = table.querySelector("[data-empl-usd]");
    const footUah = table.querySelector("[data-empl-uah]");
    if (footUsd) footUsd.textContent = usd(empl);
    if (footUah) footUah.textContent = uah(empl * fx);
  });
  const sums = { due: 0, paid: 0, waiting: 0 };
  root.querySelectorAll(".sl-playable").forEach((block) => {
    const status = block.dataset.status;
    const table = block.querySelector("table.fin-table");
    const text = table?.querySelector("[data-empl-usd]")?.textContent || "";
    const n = Number(String(text).replace(/[^0-9.-]/g, ""));
    const el = block.querySelector("[data-play-empl]");
    if (el && table?.querySelector("[data-empl-usd]")) el.textContent = table.querySelector("[data-empl-usd]").textContent;
    if (status && sums[status] != null) sums[status] += Number.isFinite(n) ? n : 0;
  });
  const dueEl = root.querySelector("[data-sl-due]");
  const paidEl = root.querySelector("[data-sl-paid]");
  const waitEl = root.querySelector("[data-sl-waiting]");
  if (dueEl) dueEl.textContent = usd(sums.due);
  if (paidEl) paidEl.textContent = usd(sums.paid);
  if (waitEl) waitEl.textContent = usd(sums.waiting);
}

function bindEmployeePay() {
  const root = $("board");
  if (!root) return;
  root.querySelectorAll(".fin-person-rate").forEach((el) => {
    el.addEventListener("input", refreshEmployeePay);
    el.addEventListener("change", () => saveEmployeeRates({ silent: true }));
  });
  root.querySelectorAll(".fin-card-input, .fin-iban-input").forEach((el) => {
    el.addEventListener("input", () => refreshPayCopyButton(el.closest("tr")));
    el.addEventListener("change", () => saveEmployeeRates({ silent: true }));
    el.addEventListener("blur", () => {
      if (el.classList.contains("fin-card-input")) {
        const digits = normalizeCard(el.value);
        el.value = digits ? formatCard(digits) : "";
      } else {
        el.value = normalizeIban(el.value);
      }
      refreshPayCopyButton(el.closest("tr"));
    });
  });
  bindFinRateFields({ refresh: refreshEmployeePay });
  const packAll = root.querySelector(".sl-pack-all");
  if (packAll) {
    const picks = [...root.querySelectorAll(".sl-pack-pick")];
    const n = picks.filter((el) => el.checked).length;
    packAll.indeterminate = n > 0 && n < picks.length;
    packAll.addEventListener("change", () => {
      state.slPack = packAll.checked ? new Set(picks.map((el) => el.dataset.id).filter(Boolean)) : new Set();
      render();
    });
  }
  root.querySelectorAll(".sl-pack-pick").forEach((el) => {
    el.addEventListener("change", () => {
      const id = el.dataset.id;
      if (!id) return;
      if (el.checked) state.slPack.add(id);
      else state.slPack.delete(id);
      render();
    });
  });
  root.querySelectorAll(".sl-mark-paid").forEach((el) => {
    el.addEventListener("click", () => stampCrewPaid([el.dataset.id], el.dataset.paid !== "0"));
  });
  root.querySelectorAll("[data-sl-person-paid]").forEach((el) => {
    el.addEventListener("click", () =>
      stampPersonCrewPaid(el.dataset.task, el.dataset.id, el.dataset.paid !== "0"),
    );
  });
  root.querySelectorAll("[data-person-paid]").forEach((el) => {
    el.addEventListener("click", () =>
      stampEmployeePaid(el.dataset.id, el.dataset.dir, el.dataset.paid !== "0", el.dataset.mode || "hourly"),
    );
  });
  $("slPackPaid")?.addEventListener("click", () => stampCrewPaid([...(state.slPack || [])], true));
  $("slPackClear")?.addEventListener("click", () => {
    state.slPack = new Set();
    render();
  });
  root.querySelectorAll("[data-fop-act]").forEach((el) => {
    el.addEventListener("click", () => openFopActModal(el.dataset.fopAct));
  });
  root.querySelectorAll("[data-open-person]").forEach((el) => {
    const go = () => openPersonCard(el.dataset.openPerson);
    el.addEventListener("click", (ev) => {
      ev.preventDefault();
      ev.stopPropagation();
      go();
    });
    el.addEventListener("keydown", (ev) => {
      if (ev.key === "Enter" || ev.key === " ") {
        ev.preventDefault();
        go();
      }
    });
  });
}

function ensurePersonCardModal() {
  let bg = $("personCardBg");
  if (bg) return bg;
  bg = document.createElement("div");
  bg.id = "personCardBg";
  bg.className = "person-card-bg";
  bg.hidden = true;
  bg.innerHTML = `<div class="person-card-modal" id="personCardModal" role="dialog" aria-modal="true" aria-labelledby="personCardTitle">
      <header class="person-card-h">
        <div>
          <h3 id="personCardTitle">Person card</h3>
          <p class="person-card-sub">Team · studio source of truth · Excel mirrors on save</p>
        </div>
        <button type="button" class="btn ghost" id="personCardClose">Close</button>
      </header>
      <div class="person-card-body" id="personCardBody"></div>
      <footer class="person-card-foot">
        <button type="button" class="btn ghost danger" id="personCardDelete">Delete</button>
        <span class="person-card-foot-spacer"></span>
        <button type="button" class="btn ghost" id="personCardCancel">Cancel</button>
        <button type="button" class="btn primary" id="personCardSave">Save card</button>
      </footer>
    </div>`;
  document.body.appendChild(bg);
  bg.addEventListener("click", (e) => {
    if (e.target === bg) closePersonCard();
  });
  $("personCardClose")?.addEventListener("click", closePersonCard);
  $("personCardCancel")?.addEventListener("click", closePersonCard);
  $("personCardSave")?.addEventListener("click", savePersonCard);
  $("personCardDelete")?.addEventListener("click", () => {
    const pid = String(bg.dataset.personId || "").trim();
    if (!pid) return;
    closePersonCard();
    openDeletePerson(pid);
  });
  return bg;
}

function closePersonCard() {
  const bg = $("personCardBg");
  if (!bg) return;
  bg.hidden = true;
  bg.classList.remove("show");
  bg.style.pointerEvents = "";
  bg.dataset.personId = "";
  releaseChromePointer();
}

function openPersonCard(personId) {
  if (!isFinance()) return;
  const pid = String(personId || "").trim();
  const p = person(pid);
  if (!p) {
    toast("Person not found");
    return;
  }
  const bg = ensurePersonCardModal();
  const body = $("personCardBody");
  const title = $("personCardTitle");
  bg.dataset.personId = pid;
  if (title) title.textContent = displayName(p) || pid;
  const fop = p.fop && typeof p.fop === "object" ? p.fop : {};
  const fopOn = personIsFop(p);
  const canSwitchJob = p.role === "designer" || p.role === "teamlead";
  const jobField = canSwitchJob
    ? `<label>Role
        <select id="pcJob">
          <option value="designer"${p.role === "designer" ? " selected" : ""}>Motion design</option>
          <option value="teamlead"${p.role === "teamlead" ? " selected" : ""}>Team Lead</option>
        </select>
      </label>`
    : `<label>Role <input value="${escapeHtml(jobMeta(p).title)}" disabled /></label>`;
  if (body) {
    body.innerHTML = `
      <section class="person-card-sec">
        <h4>Studio</h4>
        <div class="person-card-grid">
          <label>Display name <input id="pcName" value="${escapeHtml(p.name || "")}" /></label>
          ${jobField}
          <label>PIN <input id="pcPin" data-secret-kind="pin" value="${escapeHtml(p.pin || "")}" inputmode="numeric" maxlength="8" autocomplete="off" placeholder="4–8 digits" /></label>
          <label>Email <input id="pcEmail" value="${escapeHtml(p.email || fop.email || "")}" /></label>
        </div>
      </section>
      ${
        p.role === "teamlead"
          ? crewOn()
            ? `<section class="person-card-sec">
        <h4>Team Lead</h4>
        <p class="person-card-meta">${escapeHtml(crewLeadSummary(p.id))}</p>
        <button type="button" class="btn" id="pcOpenCrew">Edit in Crew</button>
      </section>`
            : `<section class="person-card-sec">
        <h4>Team Lead</h4>
        <div class="person-card-grid">
          <div class="span-2">
            <span class="person-card-label">Boards (client · direction)</span>
            <div class="pc-lead-scopes" id="pcLeadScopes">
              ${liveClients()
                .flatMap((c) =>
                  clientDirections(c).map((d) => {
                    const on = (p.leadScopes || []).some(
                      (s) => String(s.clientId || "") === c.id && String(s.direction || "") === d.id
                    );
                    return `<label class="person-card-check"><input type="checkbox" data-cid="${escapeHtml(c.id)}" data-dir="${escapeHtml(d.id)}"${on ? " checked" : ""} /> ${escapeHtml(c.label)} · ${escapeHtml(d.label)}</label>`;
                  })
                )
                .join("")}
            </div>
          </div>
          <div class="span-2">
            <span class="person-card-label">Team</span>
            <div class="pc-lead-team" id="pcLeadTeam">
              ${(state.db?.people || [])
                .filter((row) => ["designer", "art_director", "programmer"].includes(row.role))
                .map((row) => {
                  const on = (p.leadTeam || []).includes(row.id);
                  return `<label class="person-card-check"><input type="checkbox" data-pid="${escapeHtml(row.id)}"${on ? " checked" : ""} /> ${escapeHtml(row.name || row.id)} · ${escapeHtml(row.role)}</label>`;
                })
                .join("")}
            </div>
          </div>
        </div>
      </section>`
          : ""
      }
      <section class="person-card-sec">
        <h4>Pay</h4>
        <div class="person-card-grid">
          <label>Legal name <input id="pcLegal" value="${escapeHtml(p.legalName || fop.legalName || "")}" /></label>
          <label>Phone <input id="pcPhone" value="${escapeHtml(p.phone || fop.phone || "")}" /></label>
          <label>Bank <input id="pcBank" value="${escapeHtml(p.bank || fop.bank || "")}" /></label>
          <label>Bank card <input id="pcCard" data-secret-kind="card" value="${escapeHtml(formatCard(normalizeCard(p.bankCard || "")))}" inputmode="numeric" autocomplete="off" /></label>
          <label class="span-2">IBAN <input id="pcIban" data-secret-kind="iban" value="${escapeHtml(normalizeIban(p.iban || fop.iban || ""))}" spellcheck="false" autocomplete="off" /></label>
          <label>Tax ID (ІПН) <input id="pcTax" data-secret-kind="tax" value="${escapeHtml(p.taxId || fop.rnokpp || "")}" autocomplete="off" /></label>
        </div>
      </section>
      <section class="person-card-sec">
        <h4>FOP
          <label class="person-card-check"><input type="checkbox" class="lg-switch" id="pcFopOn"${fopOn ? " checked" : ""} /> Enabled</label>
        </h4>
        <div class="person-card-grid" id="pcFopFields">
          <label>Seat
            <select id="pcFopSeat">
              ${["AD", "DEV", "LP"].map((s) => `<option value="${s}"${String(fop.seat || "").toUpperCase() === s ? " selected" : ""}>${s}</option>`).join("")}
            </select>
          </label>
          <label>Seat rate $ <input id="pcFopRate" type="number" min="0" step="0.01" data-unit="$/h" value="${escapeHtml(String(fop.rateUsd ?? ""))}" /></label>
          <label>Contract No <input id="pcFopContract" value="${escapeHtml(fop.contractNo || "")}" /></label>
          <label>Contract date <input id="pcFopContractDate" type="date" value="${escapeHtml(String(fop.contractDate || "").slice(0, 10))}" /></label>
          <label class="span-2">Work title <input id="pcFopWork" value="${escapeHtml(fop.workTitle || "")}" /></label>
          <label class="span-2">FOP legal name <input id="pcFopLegal" value="${escapeHtml(fop.legalName || p.legalName || "")}" /></label>
          <label>Short name <input id="pcFopShort" value="${escapeHtml(fop.shortName || "")}" /></label>
          <label>EDR record <input id="pcFopEdrpou" value="${escapeHtml(fop.edrpou || "")}" /></label>
          <label>EDR date <input id="pcFopEdrpouDate" value="${escapeHtml(fop.edrpouDate || "")}" placeholder="DD.MM.YYYY" /></label>
          <label class="span-2">Address <input id="pcFopAddress" value="${escapeHtml(fop.address || "")}" /></label>
          <label class="span-2">FOP IBAN <input id="pcFopIban" data-secret-kind="iban" value="${escapeHtml(fop.iban || p.iban || "")}" spellcheck="false" autocomplete="off" /></label>
          <label>FOP bank <input id="pcFopBank" value="${escapeHtml(fop.bank || p.bank || "")}" /></label>
          <label>MFO <input id="pcFopMfo" value="${escapeHtml(fop.mfo || "")}" /></label>
          <label>Bank EDRPOU <input id="pcFopBankEdrpou" value="${escapeHtml(fop.bankEdrpou || "")}" /></label>
          <label class="span-2">Tax note <input id="pcFopTaxNote" value="${escapeHtml(fop.taxNote || "")}" /></label>
        </div>
      </section>
      <section class="person-card-sec">
        <h4>Drive folders</h4>
        <div class="person-card-grid">
          ${pcDriveFolderFieldHtml("pcFopDrive", "Drive folder id", fop.driveFolderId || "")}
          ${pcDriveFolderFieldHtml("pcFopAgreement", "Agreement folder id", fop.agreementFolderId || "")}
          ${pcDriveFolderFieldHtml("pcFopActs", "ACTs folder id", fop.actsFolderId || "")}
          ${pcDriveFolderFieldHtml("pcFopPaid", "Paid folder id", fop.paidFolderId || "")}
        </div>
      </section>`;
  }
  bg.hidden = false;
  bg.classList.add("show");
  bindMaskedSecretInputs(body);
  bindLinkRows(body);
  $("pcOpenCrew")?.addEventListener("click", () => {
    closePersonCard();
    if (openStudioCrew()) render();
  });
}

async function savePersonCard() {
  if (!isFinance()) return;
  const pid = String($("personCardBg")?.dataset.personId || "").trim();
  if (!pid) return;
  const name = String($("pcName")?.value || "").trim();
  if (!name) {
    toast("Name cannot be empty");
    return;
  }
  const parsedPin = parseTeamPin(secretInputValue("pcPin", "pin"));
  if (parsedPin.error) {
    toast(parsedPin.error);
    return;
  }
  const fopOn = Boolean($("pcFopOn")?.checked);
  const rateRaw = $("pcFopRate")?.value;
  const jobEl = $("pcJob");
  const payload = {
    id: pid,
    name,
    legalName: $("pcLegal")?.value || "",
    phone: $("pcPhone")?.value || "",
    email: $("pcEmail")?.value || "",
    bank: $("pcBank")?.value || "",
    bankCard: secretInputValue("pcCard", "card"),
    iban: secretInputValue("pcIban", "iban"),
    taxId: secretInputValue("pcTax", "tax"),
    fop: {
      enabled: fopOn,
      seat: $("pcFopSeat")?.value || "AD",
      rateUsd: rateRaw === "" ? null : rateRaw,
      contractNo: $("pcFopContract")?.value || "",
      contractDate: $("pcFopContractDate")?.value || "",
      workTitle: $("pcFopWork")?.value || "",
      legalName: $("pcFopLegal")?.value || "",
      shortName: $("pcFopShort")?.value || "",
      edrpou: $("pcFopEdrpou")?.value || "",
      edrpouDate: $("pcFopEdrpouDate")?.value || "",
      address: $("pcFopAddress")?.value || "",
      iban: secretInputValue("pcFopIban", "iban"),
      bank: $("pcFopBank")?.value || "",
      mfo: $("pcFopMfo")?.value || "",
      bankEdrpou: $("pcFopBankEdrpou")?.value || "",
      phone: $("pcPhone")?.value || "",
      email: $("pcEmail")?.value || "",
      driveFolderId: $("pcFopDrive")?.value || "",
      agreementFolderId: $("pcFopAgreement")?.value || "",
      actsFolderId: $("pcFopActs")?.value || "",
      paidFolderId: $("pcFopPaid")?.value || "",
      taxNote: $("pcFopTaxNote")?.value || "",
      rnokpp: secretInputValue("pcTax", "tax"),
    },
  };
  if (jobEl) payload.job = String(jobEl.value || "").trim();
  if (!crewOn() && person(pid)?.role === "teamlead") {
    payload.leadTeam = [...($("pcLeadTeam")?.querySelectorAll("input:checked") || [])]
      .map((el) => el.dataset.pid)
      .filter(Boolean);
    payload.leadScopes = [...($("pcLeadScopes")?.querySelectorAll("input:checked") || [])].map((el) => ({
      clientId: el.dataset.cid,
      direction: el.dataset.dir,
    }));
  }
  if (parsedPin.pin) payload.pin = parsedPin.pin;
  const out = await api("/api/people/update", { role: me().role, people: [payload] });
  if (out.error || !out.state) {
    toast(out.error || "Could not save person card");
    return;
  }
  applyState(out.state);
  closePersonCard();
  render();
}

function ensureFopActModal() {
  let bg = $("fopActBg");
  if (bg && !$("fopActFoot")) {
    bg.remove();
    bg = null;
  }
  if (bg) return bg;
  bg = document.createElement("div");
  bg.id = "fopActBg";
  bg.className = "fop-act-bg";
  bg.hidden = true;
  bg.innerHTML = `<div class="fop-act-modal" id="fopActModal" role="dialog" aria-modal="true" aria-labelledby="fopActTitle">
      <header class="fop-act-h">
        <div class="fop-act-h-text">
          <h3 id="fopActTitle">FOP act</h3>
          <p class="fop-act-lead" id="fopActLead"></p>
        </div>
        <button type="button" class="btn ghost" id="fopActClose" aria-label="Close">Close</button>
      </header>
      <div class="fop-act-body" id="fopActBody"></div>
      <footer class="fop-act-foot" id="fopActFoot" hidden></footer>
    </div>`;
  document.body.appendChild(bg);
  bg.addEventListener("click", (e) => {
    if (e.target === bg) closeFopActModal();
  });
  $("fopActClose")?.addEventListener("click", closeFopActModal);
  return bg;
}

function closeFopActModal() {
  const bg = $("fopActBg");
  if (!bg) return;
  bg.hidden = true;
  bg.classList.remove("show");
}

function refreshFopActSelection() {
  const boxes = [...($("fopPackList")?.querySelectorAll("[data-fop-pack]") || [])];
  const selected = boxes.filter((el) => el.checked);
  const n = selected.length;
  const pay = selected.reduce((sum, el) => sum + (Number(el.dataset.payUsd) || 0), 0);
  const countEl = $("fopActSelCount");
  const totalEl = $("fopActSelTotal");
  const draftBtn = $("fopActDraft");
  const allBtn = $("fopActSelectAll");
  if (countEl) countEl.textContent = n ? `${n} selected` : "None selected";
  if (totalEl) totalEl.textContent = n ? `Pay ${usd(pay)} incl. 6%` : "Pick packs for this act";
  if (draftBtn) draftBtn.disabled = !n || draftBtn.dataset.needsContract === "1";
  if (allBtn) allBtn.textContent = n && n === boxes.length ? "Clear all" : "Select all";
  boxes.forEach((el) => {
    el.closest(".fop-pack")?.classList.toggle("is-on", el.checked);
  });
}

async function openFopActModal(personId) {
  if (!isFinance()) return;
  const pid = String(personId || "").trim();
  if (!pid) return;
  const bg = ensureFopActModal();
  const body = $("fopActBody");
  const foot = $("fopActFoot");
  const lead = $("fopActLead");
  const title = $("fopActTitle");
  if (body) body.innerHTML = `<p class="muted fop-act-loading">Loading…</p>`;
  if (foot) {
    foot.hidden = true;
    foot.innerHTML = "";
  }
  bg.hidden = false;
  bg.classList.add("show");
  try {
    const out = await api("/api/fop/person", { personId: pid });
    if (out.error || !out.ok) {
      if (body) body.innerHTML = `<p class="login-err">${escapeHtml(out.error || "Could not load FOP packs")}</p>`;
      return;
    }
    const who = person(pid) || { id: pid, name: pid };
    if (title) title.textContent = `Act for ${whoLabel(who) || pid}`;
    const profile = out.profile || {};
    if (lead) {
      lead.textContent = profile.contractNo
        ? `Contract ${profile.contractNo} · +6% · Drive ACTs · pay cycle ~15th`
        : "Set contract No on this FOP profile before drafting.";
    }
    const packs = out.openPacks || [];
    const acts = out.acts || [];
    const defaultDate = String(out.suggestActDate || "").slice(0, 10) || new Date().toISOString().slice(0, 10);
    const packRows = packs.length
      ? packs
          .map((row) => {
            const checked = true;
            const disp = fopPackDisplay(row.name || row.taskId);
            const when = monthLabel(String(row.month || "").slice(0, 7) || state.month);
            const live = (state.db?.tasks || []).find((t) => String(t.id) === String(row.taskId));
            const task = live || {
              id: row.taskId,
              name: row.name,
              studioStatus: row.studioStatus || "new",
              department: "playables",
              direction: "playables",
              clientId: "superplay",
            };
            // Same status markup/classes as pipeline Status column (1:1 pill size).
            const stPill = `<span class="pill ${statusPillClass(task)}">${escapeHtml(
              statusText(task.studioStatus || "new", task),
            )}</span>`;
            return `<label class="fop-pack${checked ? " is-on" : ""}">
            <input type="checkbox" data-fop-pack="${escapeHtml(row.taskId)}" data-pay-usd="${escapeHtml(String(row.payUsd || 0))}"${checked ? " checked" : ""} />
            <span class="fop-pack-check" aria-hidden="true"></span>
            <span class="fop-pack-main">
              <span class="fop-pack-title">${escapeHtml(disp.title)}</span>
              <span class="fop-pack-meta">${escapeHtml(when)}${disp.code ? ` · ${escapeHtml(disp.code)}` : ""}</span>
            </span>
            <span class="fop-pack-st cell-status">${stPill}</span>
            <span class="fop-pack-pay">
              <strong>${usd(row.payUsd || 0)}</strong>
              <small>base ${usd(row.baseUsd || 0)}</small>
            </span>
          </label>`;
          })
          .join("")
      : acts.length
        ? `<p class="io-empty">Packs are locked by acts below. Remove an act on the board to draft again — deleting only from Drive does not unlock.</p>`
        : `<p class="io-empty">No open fixed DM packs for this FOP.</p>`;
    const actRows = acts.length
      ? `<section class="fop-act-history" aria-label="Acts">
        <h4 class="fop-act-history-h">Acts <span>${acts.length}</span></h4>
        <ul>${acts
          .map((act) => {
            const st = fopActStatusLabel(act.status);
            const next =
              act.status === "draft"
                ? "pending_sign"
                : act.status === "pending_sign"
                  ? "pending_payment"
                  : act.status === "pending_payment"
                    ? "paid"
                    : "";
            const nextLabel =
              next === "pending_sign"
                ? "Confirm → to sign"
                : next === "pending_payment"
                  ? "Signed"
                  : next === "paid"
                    ? "To pay"
                    : "";
            const drive = act.driveUrl
              ? `<a class="btn ghost" href="${escapeHtml(act.driveUrl)}" target="_blank" rel="noopener">Drive</a>`
              : "";
            return `<li data-act="${escapeHtml(act.id)}">
              <div class="fop-act-hist-main">
                <strong>Act ${escapeHtml(act.actNo || act.id)}</strong>
                <span class="fop-act-st">${escapeHtml(st)}</span>
                <small>${escapeHtml(act.actDate || "")} · ${usd(act.payUsd || 0)} · ${uah(act.totalUah || 0)}</small>
              </div>
              <div class="fop-act-actions">
                <button type="button" class="btn ghost" data-fop-dl="${escapeHtml(act.id)}">DOCX</button>
                <button type="button" class="btn ghost" data-fop-pdf="${escapeHtml(act.id)}">PDF</button>
                <button type="button" class="btn ghost" data-fop-print="${escapeHtml(act.id)}">Print</button>
                ${drive}
                ${
                  next
                    ? `<button type="button" class="btn" data-fop-status="${escapeHtml(act.id)}" data-next="${escapeHtml(next)}">${escapeHtml(nextLabel)}</button>`
                    : ""
                }
                <button type="button" class="btn ghost danger" data-fop-del="${escapeHtml(act.id)}">Remove</button>
              </div>
            </li>`;
          })
          .join("")}</ul>
      </section>`
      : "";
    if (body) {
      body.innerHTML = `
      <div class="fop-act-toolbar">
        <label class="fop-date">Act date
          <input type="date" id="fopActDate" value="${escapeHtml(defaultDate)}" />
        </label>
        <div class="fop-act-toolbar-right">
          <span class="fop-act-sel" id="fopActSelCount"></span>
          ${
            packs.length
              ? `<button type="button" class="btn ghost" id="fopActSelectAll">Select all</button>`
              : ""
          }
        </div>
      </div>
      <div class="fop-pack-scroll">
        <div class="fop-pack-list" id="fopPackList" role="group" aria-label="Packs for this act">${packRows}</div>
      </div>
      ${actRows}`;
    }
    if (foot) {
      foot.hidden = false;
      foot.innerHTML = `
        <div class="fop-act-foot-sum">
          <span id="fopActSelTotal"></span>
        </div>
        <button type="button" class="btn primary" id="fopActDraft" data-needs-contract="${profile.contractNo ? "0" : "1"}" disabled>Generate draft</button>`;
    }
    $("fopActDraft")?.addEventListener("click", () => submitFopActDraft(pid));
    $("fopActSelectAll")?.addEventListener("click", () => {
      const boxes = [...($("fopPackList")?.querySelectorAll("[data-fop-pack]") || [])];
      const allOn = boxes.length && boxes.every((el) => el.checked);
      boxes.forEach((el) => {
        el.checked = !allOn;
      });
      refreshFopActSelection();
    });
    body?.querySelectorAll("[data-fop-pack]").forEach((el) => {
      el.addEventListener("change", refreshFopActSelection);
    });
    body?.querySelectorAll("[data-fop-dl]").forEach((el) => {
      el.addEventListener("click", () => downloadFopAct(el.dataset.fopDl, "docx"));
    });
    body?.querySelectorAll("[data-fop-pdf]").forEach((el) => {
      el.addEventListener("click", () => downloadFopAct(el.dataset.fopPdf, "pdf"));
    });
    body?.querySelectorAll("[data-fop-print]").forEach((el) => {
      el.addEventListener("click", () => printFopAct(el.dataset.fopPrint));
    });
    body?.querySelectorAll("[data-fop-status]").forEach((el) => {
      el.addEventListener("click", () => advanceFopActStatus(pid, el.dataset.fopStatus, el.dataset.next));
    });
    body?.querySelectorAll("[data-fop-del]").forEach((el) => {
      el.addEventListener("click", () => deleteFopAct(pid, el.dataset.fopDel));
    });
    refreshFopActSelection();
  } catch (err) {
    console.warn("fop act modal", err);
    if (body) body.innerHTML = `<p class="login-err">Could not open FOP act</p>`;
  }
}

async function submitFopActDraft(personId) {
  const boxes = [...($("fopPackList")?.querySelectorAll("[data-fop-pack]") || [])];
  const taskIds = boxes.filter((el) => el.checked).map((el) => el.dataset.fopPack);
  if (!taskIds.length) {
    toast("Pick at least one pack");
    return;
  }
  const actDate = $("fopActDate")?.value || "";
  const nbu = parseRate($("finNbu")?.value);
  const out = await api("/api/fop/act/draft", {
    personId,
    taskIds,
    actDate,
    nbuRate: typeof nbu === "number" && nbu > 0 ? nbu : undefined,
  });
  if (out.error || !out.ok) {
    toast(out.error || "Could not draft act");
    return;
  }
  if (out.state) applyState(out.state, { render: false });
  const act = out.act || {};
  if (act.driveUrl) toast(`Draft ${act.actNo || "act"} → Drive ACTs`);
  else if (act.driveError) toast(`Draft ${act.actNo || "act"} saved (Drive: ${act.driveError})`);
  else toast(`Draft ${act.actNo || "act"} ready`);
  await openFopActModal(personId);
  render();
}

async function advanceFopActStatus(personId, actId, status) {
  const out = await api("/api/fop/act/status", { actId, status });
  if (out.error || !out.ok) {
    toast(out.error || "Could not update act");
    return;
  }
  if (out.state) applyState(out.state, { render: false });
  toast(fopActStatusLabel(status));
  await openFopActModal(personId);
  render();
}

async function deleteFopAct(personId, actId) {
  if (!actId) return;
  if (!(await LG.confirm({ title: "Remove this act?", text: "Remove act from the board and move its Drive ACTs files to trash?", ok: "Remove", danger: true }))) {
    return;
  }
  const out = await api("/api/fop/act/delete", { actId });
  if (out.error || !out.ok) {
    toast(out.error || "Could not remove act");
    return;
  }
  if (out.state) applyState(out.state, { render: false });
  const trashed = (out.driveTrashedIds || []).length;
  const driveErr = (out.driveTrashErrors || [])[0];
  if (driveErr) toast(`Act removed; Drive trash issue: ${driveErr}`);
  else if (trashed) toast(`Act removed — Drive ACTs trashed (${trashed})`);
  else toast("Act removed — packs unlocked");
  await openFopActModal(personId);
  render();
}

async function downloadFopAct(actId, kind = "docx") {
  try {
    const res = await fetch(
      `/api/fop/act/file?id=${encodeURIComponent(actId)}&kind=${encodeURIComponent(kind)}`,
      { credentials: "same-origin" },
    );
    if (!res.ok) {
      let msg = "download failed";
      try {
        const j = await res.json();
        if (j?.error) msg = j.error;
      } catch (_) {}
      throw new Error(msg);
    }
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `fop-act-${actId}.${kind === "pdf" ? "pdf" : "docx"}`;
    a.click();
    URL.revokeObjectURL(url);
  } catch (err) {
    toast(err?.message || "Could not download act");
  }
}

async function printFopAct(actId) {
  try {
    const res = await fetch(
      `/api/fop/act/file?id=${encodeURIComponent(actId)}&kind=pdf&inline=1`,
      { credentials: "same-origin" },
    );
    if (!res.ok) {
      let msg = "PDF not ready";
      try {
        const j = await res.json();
        if (j?.error) msg = j.error;
      } catch (_) {}
      throw new Error(msg);
    }
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const w = window.open(url, "_blank", "noopener");
    if (!w) {
      toast("Allow pop-ups to print, or use PDF");
      URL.revokeObjectURL(url);
      return;
    }
    const trigger = () => {
      try {
        w.focus();
        w.print();
      } catch (_) {}
    };
    w.addEventListener?.("load", trigger);
    setTimeout(trigger, 600);
    setTimeout(() => URL.revokeObjectURL(url), 60_000);
  } catch (err) {
    toast(err?.message || "Could not print act");
  }
}

async function stampCrewPaid(ids, paid) {
  const list = [...new Set((ids || []).map((id) => String(id || "").trim()).filter(Boolean))];
  if (!list.length) return;
  const out = await api("/api/finance/crew-paid", {
    role: me().role,
    month: state.month,
    ids: list,
    paid: Boolean(paid),
  });
  if (out.error || !out.state) {
    toast(out.error || "Could not stamp crew pay");
    return;
  }
  if (paid) list.forEach((id) => state.slPack.delete(id));
  applyState(out.state, { render: false });
  if (out.snapshot) {
    state.finApi = out.snapshot;
    state.finApiMonth = state.month;
  }
  render();
}

async function stampPersonCrewPaid(taskId, personId, paid) {
  const tid = String(taskId || "").trim();
  const pid = String(personId || "").trim();
  if (!tid || !pid) return;
  const out = await api("/api/finance/crew-paid", {
    role: me().role,
    month: state.month,
    taskId: tid,
    personId: pid,
    paid: Boolean(paid),
  });
  if (out.error || !out.state) {
    toast(out.error || "Could not stamp person pay");
    return;
  }
  applyState(out.state, { render: false });
  if (out.snapshot) {
    state.finApi = out.snapshot;
    state.finApiMonth = state.month;
  }
  render();
}

async function stampEmployeePaid(personId, dir, paid, mode) {
  const pid = String(personId || "").trim();
  if (!pid) return;
  const payMode = normEmployeePayMode(mode || "hourly");
  const out = await api("/api/finance/employee-paid", {
    role: me().role,
    month: state.month,
    clientId: activeClientId(),
    personId: pid,
    direction: dir || "",
    mode: payMode,
    paid: Boolean(paid),
  });
  if (out.error || !out.state) {
    toast(out.error || "Could not stamp employee pay");
    return;
  }
  applyState(out.state, { render: false });
  if (out.snapshot) {
    state.finApi = out.snapshot;
    state.finApiMonth = state.month;
  }
  render();
}

function ensureNbu() {
  // Always refresh live FX (Monobank). Do not stick on a stale meta.nbuRate.
  if (!state.nbu) state.nbu = { rate: 41.2, date: "", source: "fallback" };
  if (state._nbuFetchAt && Date.now() - state._nbuFetchAt < 60_000 && state.nbu?.source === "monobank") return;
  state._nbuFetchAt = Date.now();
  fetch("/api/nbu")
    .then((r) => r.json())
    .then((nbu) => {
      if (!nbu || !nbu.rate) return;
      const prev = Number(state.nbu?.rate) || 0;
      const next = Number(nbu.rate) || 0;
      applyNbuLocal(next, nbu.source || "monobank");
      state.nbu = { ...nbu, rate: next };
      const el = $("finNbu");
      if (el) el.value = String(next);
      if (isMoneyView() && !financeRatesBusy() && Math.abs(next - prev) > 0.0005) {
        refreshFinanceFxViews();
      } else if (isMoneyView() && !financeRatesBusy() && !prev) {
        render();
      }
    })
    .catch(() => {});
}

function financeRatesBusy() {
  const el = document.activeElement;
  // FX field is read-only (Monobank). Only Tax edits must block remount.
  if (el && el.id === "finTaxPct") return true;
  return Boolean(state._taxSaveSeq);
}

function refreshFinanceFxViews() {
  refreshStudioMoney();
  refreshEmployeePay();
}

function applyNbuLocal(rate, source = "monobank") {
  if (!state.db) state.db = { meta: {}, tasks: [], people: [] };
  if (!state.db.meta) state.db.meta = {};
  // Keep meta in sync for Excel writers that still read nbuRate — source is live Mono.
  state.db.meta.nbuRate = rate;
  state.nbu = { ...(state.nbu || {}), rate, source };
  if (state.finApi) {
    state.finApi.nbu = { ...(state.finApi.nbu || {}), rate, source };
  }
}

function nudgeFinRate(el, delta, { min = 0, max = Infinity, digits = 2 } = {}) {
  if (!el) return null;
  const cur = parseRate(el.value);
  const base = cur === null || cur === false ? (el.id === "finTaxPct" ? taxPercent(taxPct()) : nbuRate()) : cur;
  const factor = 10 ** digits;
  const next = Math.min(max, Math.max(min, Math.round((base + delta) * factor) / factor));
  el.value = String(next);
  return next;
}

function bindFinRateFields({ refresh } = {}) {
  const nbu = $("finNbu");
  const tax = $("finTaxPct");
  const paint = () => {
    if (typeof refresh === "function") refresh();
    else refreshFinanceFxViews();
  };
  // FX is Monobank read-only — mark bound so we never re-attach edit handlers.
  if (nbu) nbu.dataset.boundFin = "1";
  if (tax && tax.dataset.boundFin !== "1") {
    tax.dataset.boundFin = "1";
    let timer = 0;
    const saveSoon = () => {
      clearTimeout(timer);
      timer = setTimeout(() => saveTaxPct({ silent: true }), 400);
    };
    const bump = (dir) => {
      const next = nudgeFinRate(tax, dir * 0.1, { min: 0, max: 100, digits: 1 });
      if (typeof next === "number" && state.db?.meta) {
        state.db.meta.taxPct = next / 100;
        if (state.finApi) state.finApi.taxPct = next / 100;
      }
      paint();
      saveSoon();
    };
    tax.addEventListener("input", () => {
      const parsed = parseRate(tax.value);
      if (typeof parsed === "number" && parsed <= 100 && state.db?.meta) {
        state.db.meta.taxPct = parsed / 100;
        if (state.finApi) state.finApi.taxPct = parsed / 100;
      }
      paint();
      saveSoon();
    });
    tax.addEventListener("blur", () => {
      clearTimeout(timer);
      saveTaxPct({ silent: true });
    });
    tax.addEventListener("keydown", (e) => {
      if (e.key === "ArrowUp" || e.key === "ArrowDown") {
        e.preventDefault();
        bump(e.key === "ArrowUp" ? 1 : -1);
        return;
      }
      if (e.key === "Enter") {
        e.preventDefault();
        clearTimeout(timer);
        saveTaxPct({ silent: true });
        tax.blur();
      }
    });
    tax.closest(".fin-rates, .fin-rate-label, section")?.querySelectorAll('[data-fin-nudge="tax"]').forEach((btn) => {
      if (btn.dataset.boundFin === "1") return;
      btn.dataset.boundFin = "1";
      btn.addEventListener("mousedown", (e) => e.preventDefault());
      btn.addEventListener("click", () => bump(Number(btn.dataset.dir) || 1));
    });
  }
}

async function saveNbuRate(opts = {}) {
  const el = $("finNbu");
  const rate = parseRate(el?.value);
  if (rate === null) return;
  if (rate === false || rate <= 0) {
    if (!opts.silent) toast("NBU rate must be more than 0");
    return;
  }
  applyNbuLocal(rate);
  refreshFinanceFxViews();
  const seq = (state._nbuSaveSeq = (state._nbuSaveSeq || 0) + 1);
  try {
    const out = await api("/api/meta/update", {
      role: me().role,
      month: state.month,
      nbuRate: rate,
    });
    if (seq !== state._nbuSaveSeq) return;
    if (out.error || !out.state) {
      toast(out.error || "Could not save NBU rate");
      return;
    }
    // Keep the field mounted — full render fights typing / arrow nudges.
    applyState(out.state, { render: false, keepFinance: true });
    applyNbuLocal(rate);
    if (el && document.activeElement !== el) el.value = String(rate);
    refreshFinanceFxViews();
  } finally {
    if (seq === state._nbuSaveSeq) state._nbuSaveSeq = 0;
  }
}

async function saveEmployeeRates(opts = {}) {
  const byId = new Map();
  for (const el of $("board").querySelectorAll(".fin-person-rate")) {
    const p = person(el.dataset.id);
    if (!p) continue;
    const parsed = parseRate(el.value);
    if (parsed === false) {
      toast(`Pay rate for ${p.name} must be 0 or more`);
      return;
    }
    const rate = parsed === null ? rolePayRate(p) : parsed;
    const row = el.closest("tr");
    const dir =
      el.dataset.dir === "mgx" ? "mgx" : el.dataset.dir === "playables" || el.dataset.dir === "slotomania" ? "playables" : "";
    const cur = byId.get(p.id) || { id: p.id, rates: {} };
    if (dir) cur.rates[dir] = rate;
    cur.rateUsd = rate;
    const card = normalizeCard(row?.querySelector(".fin-card-input")?.value);
    const iban = normalizeIban(row?.querySelector(".fin-iban-input")?.value);
    if (card || cur.bankCard == null) cur.bankCard = card;
    if (iban || cur.iban == null) cur.iban = iban;
    byId.set(p.id, cur);
  }
  for (const row of $("board").querySelectorAll(".sl-bank-row")) {
    const p = person(row.dataset.id);
    if (!p) continue;
    const cur = byId.get(p.id) || { id: p.id, rates: {} };
    cur.bankCard = normalizeCard(row.querySelector(".fin-card-input")?.value);
    cur.iban = normalizeIban(row.querySelector(".fin-iban-input")?.value);
    byId.set(p.id, cur);
  }
  const people = [...byId.values()];
  if (!people.length) return;
  const out = await api("/api/people/update", { role: me().role, people });
  if (out.error || !out.state) {
    toast(out.error || "Could not save pay rates");
    return;
  }
  applyState(out.state);
}

function displayName(p) {
  const draft = state.teamDrafts[p.id];
  return draft !== undefined ? draft : p.name;
}

function parseTeamPin(raw) {
  const pin = String(raw || "").trim();
  if (!pin) return { pin: "", error: "" };
  if (!/^\d{4,8}$/.test(pin)) return { pin: "", error: "PIN must be 4–8 digits" };
  return { pin, error: "" };
}

function moneyKindShort(kind) {
  if (kind === "prepaid_hours") return "Prepaid";
  if (kind === "quote_po") return "Quote/PO";
  return "Month-end";
}

function cabinetSeedDefaults(id) {
  if (id === "playtika") {
    return { money: "prepaid_hours", rates: { mgx: 35 }, lines: { mgx: ["SGH", "JPT"] } };
  }
  if (id === "slotomania") {
    return { money: "quote_po", rates: { playables: 40 }, lines: { playables: ["SL"] } };
  }
  return {
    money: "month_end",
    rates: { mgx: 35, playables: 40 },
    lines: { mgx: ["DX", "DD"], playables: ["DX", "DD", "DS", "DM"] },
  };
}

function localCabinetList() {
  // Offline / preview fallback from board meta + last registry snapshot.
  // Prefer registry rows (includes builtins from SPECS); overlay live cabinets.
  const cabinets = state.db?.meta?.clientCabinets || {};
  const rows = [];
  const seen = new Set();
  const seeds = Array.isArray(state.clientRegistry) && state.clientRegistry.length
    ? state.clientRegistry
    : [];
  for (const seed of seeds) {
    if (!seed?.id) continue;
    const cab = cabinets[seed.id] || {};
    const defs = cabinetSeedDefaults(seed.id);
    const dirs = Array.isArray(cab.directions) && cab.directions.length
      ? cab.directions.map((d) => (typeof d === "string" ? d : d?.id)).filter(Boolean)
      : (seed.directions || []).map((d) => (typeof d === "string" ? d : d?.id)).filter(Boolean);
    seen.add(seed.id);
    rows.push({
      id: seed.id,
      label: cab.label || seed.label || seed.id,
      archived: Boolean(cab.archived ?? seed.archived),
      builtin: seed.builtin !== false,
      money: cab.money || seed.money || defs.money,
      directions: dirs.length ? dirs : ["mgx"],
      rates: { ...defs.rates, ...(seed.rates || {}), ...(cab.rates || {}) },
      lines: { ...defs.lines, ...(seed.lines || {}), ...(cab.lines || {}) },
      driveRoot: cab.driveRoot || seed.driveRoot || "",
      driveDocs: cab.driveDocs || seed.driveDocs || "",
      driveCalc: cab.driveCalc || seed.driveCalc || "",
      path: seed.path || `/${seed.id}`,
      email: seed.email || "",
      login: cab.login || seed.login || seed.label || seed.id,
      pin: cab.pin || seed.pin || "",
      excelKind: cab.excelKind || seed.excelKind || "hours",
      aliases: cab.aliases || seed.aliases || [],
      clientWaitLimitDays: cab.clientWaitLimitDays ?? seed.clientWaitLimitDays ?? "",
    });
  }
  for (const [id, cab] of Object.entries(cabinets)) {
    if (seen.has(id) || !cab) continue;
    const dirs = (cab.directions || ["mgx"]).map((d) => String(d || "").toLowerCase()).filter(Boolean);
    rows.push({
      id,
      label: cab.label || id,
      archived: Boolean(cab.archived),
      builtin: false,
      money: cab.money || "month_end",
      directions: dirs,
      rates: cab.rates || {},
      lines: cab.lines || {},
      driveRoot: cab.driveRoot || "",
      driveDocs: cab.driveDocs || "",
      driveCalc: cab.driveCalc || "",
      path: `/${id}`,
      email: "",
      login: cab.login || cab.label || id,
      pin: cab.pin || "",
      excelKind: cab.excelKind || "hours",
      aliases: cab.aliases || [],
    });
  }
  return rows;
}

function loadCabinetList() {
  if (Array.isArray(state.cabinetList) && state.cabinetList.length) {
    return Promise.resolve(state.cabinetList);
  }
  if (state.previewMode || !apiAlive()) {
    state.cabinetList = localCabinetList();
    state.cabinetsLoading = false;
    return Promise.resolve(state.cabinetList);
  }
  if (state.cabinetsLoading) return Promise.resolve(state.cabinetList || []);
  state.cabinetsLoading = true;
  return fetch("/api/clients/cabinets", { credentials: "same-origin" })
    .then((r) => r.json())
    .then((out) => {
      state.cabinetsLoading = false;
      if (out.error) {
        state.cabinetList = localCabinetList();
        toast(out.error);
        return state.cabinetList;
      }
      state.cabinetList = out.cabinets || localCabinetList();
      return state.cabinetList;
    })
    .catch(() => {
      state.cabinetsLoading = false;
      state.cabinetList = localCabinetList();
      return state.cabinetList;
    });
}

function previewCabinetWrite(payload, { archived } = {}) {
  const meta = (state.db.meta = state.db.meta || {});
  const cabinets = (meta.clientCabinets = { ...(meta.clientCabinets || {}) });
  let cid = String(payload?.id || "").trim().toLowerCase();
  const label = String(payload?.label || "").trim();
  if (!cid) {
    const labelKey = label.toLowerCase();
    const known = [
      ...(state.clientRegistry || []),
      ...localCabinetList(),
      ...Object.values(cabinets),
    ];
    const clash = known.find((c) => {
      if (!c || c.archived) return false;
      const id = String(c.id || "").toLowerCase();
      const name = String(c.label || "").trim().toLowerCase();
      return name === labelKey || id === labelKey.replace(/[^a-z0-9]+/g, "");
    });
    if (clash) {
      return { error: `"${label || clash.label}" already exists — open that cabinet instead of adding another` };
    }
    cid = label
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, "")
      .slice(0, 24) || "client";
    const idTaken = (want) =>
      Boolean(cabinets[want]) ||
      (state.clientRegistry || []).some((c) => c.id === want) ||
      localCabinetList().some((c) => c.id === want);
    if (idTaken(cid)) {
      let n = 2;
      while (idTaken(`${cid}${n}`)) n += 1;
      cid = `${cid}${n}`;
    }
  }
  const prev = { ...(cabinets[cid] || {}) };
  const next = {
    ...prev,
    id: cid,
    label: label || prev.label || cid,
    login: payload?.login != null ? String(payload.login) : prev.login || label || cid,
    pin: payload?.pin != null ? String(payload.pin) : prev.pin || "",
    money: payload?.money || prev.money || "month_end",
    directions: Array.isArray(payload?.directions) ? payload.directions : prev.directions || ["mgx"],
    rates: payload?.rates || prev.rates || {},
    lines: payload?.lines || prev.lines || {},
    driveRoot: payload?.driveRoot != null ? String(payload.driveRoot) : prev.driveRoot || "",
    driveDocs: payload?.driveDocs != null ? String(payload.driveDocs) : prev.driveDocs || "",
    driveCalc: payload?.driveCalc != null ? String(payload.driveCalc) : prev.driveCalc || "",
    clientWaitLimitDays: payload?.clientWaitLimitDays != null ? String(payload.clientWaitLimitDays).trim() : prev.clientWaitLimitDays || "",
  };
  if (archived != null) next.archived = Boolean(archived);
  cabinets[cid] = next;
  if (!next.archived) {
    const people = (state.db.people = state.db.people || []);
    let seat = people.find((p) => p?.role === "client" && String(p.clientId || "") === cid);
    if (!seat) {
      seat = {
        id: cid === "superplay" ? "client" : `client-${cid}`,
        name: next.label,
        role: "client",
        clientId: cid,
        color: "#7c3aed", // lg-lint-ok client seat default colour is data
        jobTitle: "Client",
        directions: next.directions,
        rates: {},
      };
      people.push(seat);
    } else {
      seat.name = next.label;
      seat.directions = next.directions;
    }
  }
  state.cabinetList = localCabinetList();
  return { ok: true, cabinet: state.cabinetList.find((r) => r.id === cid), cabinets: state.cabinetList, state: state.db };
}

function isMoneyView() {
  return (
    state.view === "close" ||
    state.view === "payouts" ||
    state.view === "overview" ||
    state.view === "ownerFinance"
  );
}

function cabinetSection() {
  if (isMoneyView()) return "money";
  if (state.view === "report") return "hours";
  if (state.view === "cabinets" || state.view === "team" || state.view === "crew") return "settings";
  return "";
}

function cabinetPageTab() {
  if (state.view === "close" || state.view === "overview") return "month";
  if (state.view === "payouts") return "payouts";
  if (state.view === "ownerFinance") return "bank";
  if (state.view === "cabinets") return "clients";
  if (state.view === "team") return "team";
  if (state.view === "crew") return "crew";
  return "";
}

function cabinetSectionTabsHtml() {
  const sec = cabinetSection();
  const tab = cabinetPageTab();
  const seg = (id, label) =>
    `<button type="button" class="ios-seg${tab === id ? " is-on" : ""}" data-cab-tab="${id}" role="tab" aria-selected="${tab === id}"><span>${escapeHtml(label)}</span></button>`;
  let parts = [];
  let label = "Cabinet";
  if (sec === "money") {
    label = "Money";
    parts = [seg("month", "Month"), seg("payouts", "Payouts")];
    if (canOwnerFinance() && !isPhone()) parts.push(seg("bank", "Bank"));
  } else if (sec === "settings") {
    label = "Settings";
    // S1: Settings (incl. Crew) is DL-only — no LP Crew tab.
    if (!isFinance()) return "";
    parts = [seg("clients", "Clients"), seg("team", "Team"), seg("crew", "Crew")];
  } else {
    return "";
  }
  return `<div class="ios-segment studio-tabs cab-section-tabs" role="tablist" aria-label="${escapeHtml(label)}">${parts.join("")}</div>`;
}

function openStudioClientsHub() {
  if (!isFinance()) return false;
  if (state.view === "cabinets" && state.cabinetsScope === "all") return false;
  state.view = "cabinets";
  state.cabinetsScope = "all";
  // Keep a warm list when we already have one — avoids an empty flash.
  if (!Array.isArray(state.cabinetList) || !state.cabinetList.length) {
    state.cabinetList = null;
  }
  return true;
}

function openStudioTeam() {
  if (!isFinance()) return false;
  if (state.view === "team") return false;
  state.view = "team";
  return true;
}

function openStudioCrew() {
  // Calm · Brand S1: Crew is DL-only (was canOps / LP).
  if (!isFinance()) return false;
  if (state.view === "crew") return false;
  state.view = "crew";
  return true;
}

function openStudioPayouts() {
  if (state.view === "payouts") return false;
  state.view = "payouts";
  return true;
}

function openStudioHours() {
  if (!isFinance()) return false;
  state.hoursClient = "all";
  if (state.view === "report") return false;
  state.view = "report";
  return true;
}

function openStudioFinance() {
  if (!isFinance()) return false;
  if (state.view === "close") return false;
  state.view = "close";
  if (!state.moneyClient) state.moneyClient = "all";
  return true;
}


function canOwnerFinance() {
  if (!isFinance()) return false;
  if (state.session?.ownerFinance) return true;
  // Fallback until /api/me stamps ownerFinance (old cookie / first paint).
  const home = String(state.session?.homeRole || "");
  const homeSeat = String(state.session?.homeSeatId || "");
  const email = String(state.session?.email || "").trim().toLowerCase();
  if (email && ["dmytro@lisenbart.games", "lisenbart.games@gmail.com", "lisenbart@gmail.com"].includes(email)) {
    return true;
  }
  return home === "finance" && (homeSeat === "finance" || homeSeat === "dl" || !homeSeat);
}

function openOwnerFinance() {
  if (!canOwnerFinance()) return false;
  const same = state.view === "ownerFinance";
  state.view = "ownerFinance";
  // Re-click still refreshes the page (same view used to no-op).
  return same ? "refresh" : true;
}

function fmtOwnerMoney(n, cur) {
  const num = Number(n);
  if (!Number.isFinite(num)) return "—";
  const sign = num < 0 ? "−" : "";
  if (cur === "USD") {
    const abs = Math.abs(num).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    return `${sign}$${abs}`;
  }
  if (cur === "UAH") {
    const abs = Math.abs(num)
      .toLocaleString("uk-UA", { minimumFractionDigits: 2, maximumFractionDigits: 2 })
      .replace(/\u00a0/g, "\u00a0");
    return `${sign}${abs} ₴`;
  }
  return `${sign}${Math.abs(num)}`;
}

function fmtOwnerWhen(iso) {
  if (!iso) return "not updated yet";
  try {
    const d = new Date(iso);
    if (Number.isNaN(d.getTime())) return String(iso);
    return d.toLocaleString("en-GB", { day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit", hour12: false });
  } catch {
    return String(iso);
  }
}

async function loadOwnerFinanceSummary(forceSync) {
  if (!canOwnerFinance()) return null;
  if (forceSync) {
    const out = await api("/api/owner/finance/sync", { month: state.month }, { timeout: 180000 });
    if (out?.error) {
      toast(out.error);
      return state.ownerFinanceSnap || null;
    }
    state.ownerFinanceSnap = out.summary || out;
    return state.ownerFinanceSnap;
  }
  const qs = new URLSearchParams({ month: state.month });
  const out = await api(`/api/owner/finance/summary?${qs}`);
  if (out?.error) {
    toast(out.error);
    return null;
  }
  state.ownerFinanceSnap = out;
  return out;
}

function renderOwnerFinance() {
  const board = $("board");
  if (!board) return;
  if (!canOwnerFinance()) {
    board.innerHTML = studioPageHtml({ body: `<p class="io-empty">Bank is owner-only.</p>` });
    bindCabinetSectionTabs();
    return;
  }
  board.innerHTML = moneyPageChrome({
    body: `<div class="owner-fin" id="ownerFinRoot"><p class="muted">Loading…</p></div>`,
    clients: false,
  });
  bindCabinetSectionTabs();
  paintOwnerFinance(state.ownerFinanceSnap);
  loadOwnerFinanceSummary(false).then((snap) => paintOwnerFinance(snap));
}

function paintOwnerFinance(snap) {
  const root = $("ownerFinRoot") || $("board");
  if (!root) return;
  if (!snap) {
    root.innerHTML = `<div class="owner-fin"><p class="muted">No bank data yet. Press Sync Monobank.</p>
      <div class="owner-fin-actions"><button type="button" class="btn primary" id="ownerFinSync">Sync Monobank</button></div></div>`;
    $("ownerFinSync")?.addEventListener("click", async () => {
      toast("Sync…");
      const next = await loadOwnerFinanceSummary(true);
      paintOwnerFinance(next);
    });
    return;
  }
  const debt = snap.teamDebt || {};
  const reserve = snap.taxReserve || {};
  const fx = Number(snap.fx?.usdUah || 0);
  const mineNeg = Boolean(snap.mineNegative);
  const pct = Math.round(Number(snap.settings?.taxReservePct || reserve.pct || 0.06) * 1000) / 10;
  const invOptions = (snap.invoices || [])
    .map(
      (i) =>
        `<option value="${escapeHtml(i.id)}">${escapeHtml(i.label || i.id)} · ${fmtOwnerMoney(i.amount, i.currency || "USD")} · ${escapeHtml(i.project || i.clientId || "")}</option>`,
    )
    .join("");
  const inflows = (snap.inflows || [])
    .map((row) => {
      const badge = row.matched
        ? `<span class="owner-fin-badge ok">${escapeHtml(row.project || row.clientId || "matched")}</span>`
        : `<span class="owner-fin-badge warn">unmatched</span>`;
      const matchCell = row.matched
        ? escapeHtml(row.invoiceLabel || row.invoiceId || "")
        : isPhone()
          ? escapeHtml(row.invoiceLabel || row.invoiceId || "—")
          : `<select data-owner-match="${escapeHtml(row.id)}"><option value="">— invoice —</option>${invOptions}</select>`;
      const payer = row.payer === "playtika_payer" ? "Playtika" : row.payer === "superplay" ? "SuperPlay" : row.payer || "";
      if (isPhone()) {
        const sub = [payer, row.description].filter(Boolean).join(" · ");
        return `<tr class="bank-inflow">
        <td>${escapeHtml(fmtOwnerWhen(row.at))}<small class="bank-iban">${escapeHtml(sub)}</small></td>
        <td class="num">${fmtOwnerMoney(row.amount, row.currency)}<small class="bank-iban">${badge}</small></td>
      </tr>`;
      }
      return `<tr>
        <td>${escapeHtml(fmtOwnerWhen(row.at))}<div class="muted">${escapeHtml(row.description || "")}</div></td>
        <td>${escapeHtml(payer)}</td>
        <td class="num">${fmtOwnerMoney(row.amount, row.currency)}</td>
        <td>${badge}<div>${matchCell}</div></td>
      </tr>`;
    })
    .join("") || `<tr><td colspan="4" class="muted">No client inflows in the store yet.</td></tr>`;

  const debtEmpty = `<tr><td colspan="4" class="muted">No open team debt across months.</td></tr>`;
  const debtPeople = debt.people || [];
  const peopleRowsEn = debtPeople.length
    ? `${debtPeople
        .map((r) => {
          const p = person(r.personId);
          const name = r.name || (p ? displayName(p) : r.personId);
          const client = r.clientId ? clientMeta(r.clientId).label || String(r.clientId) : "";
          const forLbl = [client, r.kind].filter(Boolean).join(" · ");
          return `<tr><td><span class="bank-who">${avatarHtml(p, name)}<span>${escapeHtml(name)}</span></span></td><td class="bank-for">${escapeHtml(forLbl)}</td>
        <td class="num">${fmtOwnerMoney(r.usd, "USD")}</td><td class="num">${fmtOwnerMoney(r.uah, "UAH")}</td></tr>`;
        })
        .join("")}<tr class="bank-total"><td>Total</td><td></td><td class="num">${fmtOwnerMoney(
        debtPeople.reduce((s, r) => s + (Number(r.usd) || 0), 0),
        "USD",
      )}</td><td class="num">${fmtOwnerMoney(
        debtPeople.reduce((s, r) => s + (Number(r.uah) || 0), 0),
        "UAH",
      )}</td></tr>`
    : debtEmpty;

  const fxSrc = String(snap.fx?.source || "").toLowerCase().includes("mono")
    ? "Monobank"
    : String(snap.fx?.source || "").toLowerCase().includes("nbu")
      ? "NBU"
      : snap.fx?.source || "";
  const sampleBank = Boolean(snap.sample || !snap.tokenConfigured);
  const maskIban = (raw) => {
    const iban = String(raw || "").replace(/\s+/g, "");
    if (!iban) return "—";
    if (iban.length < 8) return iban;
    return `${iban.slice(0, 4)} •••• ${iban.slice(-4)}`;
  };
  const accountsTable = (snap.accounts || [])
    .map((a) => {
      const label = escapeHtml((a.label || "").replace(/ФОП/g, "FOP") || a.currency || "FOP");
      const iban = escapeHtml(maskIban(a.iban));
      if (isPhone()) {
        return `<tr>
        <td>${label}<small class="bank-iban">${iban}</small></td>
        <td class="num">${fmtOwnerMoney(a.balanceMoney, a.currency)}</td>
      </tr>`;
      }
      return `<tr>
        <td>${label}</td>
        <td class="mono">${iban}</td>
        <td class="num">${fmtOwnerMoney(a.balanceMoney, a.currency)}</td>
        <td class="num">${a.currency === "UAH" ? "—" : fmtOwnerMoney(a.uahEquiv, "UAH")}</td>
      </tr>`;
    })
    .join("") || `<tr><td colspan="4" class="muted">No FOP accounts</td></tr>`;

  const bankWhen = escapeHtml(fmtOwnerWhen(snap.updatedAt || snap.balancesAt));
  root.innerHTML = `<div class="owner-fin calm-bank">
    <div class="owner-fin-head">
      <div class="owner-fin-meta">${sampleBank ? `<span class="bank-example">Example figures</span>` : ""}Updated ${bankWhen}</div>
      <div class="owner-fin-actions">
        <button type="button" class="btn primary" id="ownerFinSync">Sync Monobank</button>
      </div>
    </div>
    ${isPhone() ? `<p class="bank-updated">Updated ${bankWhen}</p>` : ""}
    <div class="fin-kpis owner-fin-hero">
      <div class="kpi is-hero${mineNeg ? " is-neg" : ""}"><span>Yours after debt and reserve</span><b>${fmtOwnerMoney(snap.mineUah, "UAH")}</b><small>what you can take</small></div>
      <div class="kpi"><span>On FOP accounts</span><b>${fmtOwnerMoney(snap.totalOnAccountsUah, "UAH")}</b><small>${(snap.accounts || []).length} accounts</small></div>
      <div class="kpi"><span><i class="bank-owed-dot" aria-hidden="true"></i>Owed to team</span><b>${fmtOwnerMoney(debt.totalWithFopUah ?? debt.totalUah, "UAH")}</b><small>from Payouts</small></div>
      <div class="kpi"><span>Tax reserve · ${escapeHtml(String(pct))}%</span><b>${fmtOwnerMoney(reserve.reserveUah, "UAH")}</b><small>keep aside</small></div>
    </div>
    <div class="bank-rate-row">
      <label>Tax reserve rate % <input id="ownerTaxPct" type="text" inputmode="decimal" data-unit="%" value="${escapeHtml(String(pct))}" /></label>
      <button type="button" class="btn secondary" id="ownerTaxSave">Save</button>
    </div>
    <div class="bank-block">
      <div class="hours-group-h">Accounts</div>
      <div class="fin-scroll"><table class="owner-fin-table fin-table"><thead><tr>${
        isPhone()
          ? `<th>Account</th><th class="num">Balance</th>`
          : `<th>Account</th><th>IBAN</th><th class="num">Balance</th><th class="num">In ₴</th>`
      }</tr></thead><tbody>${accountsTable}</tbody></table></div>
    </div>
    <div class="bank-block">
      <div class="hours-group-h">Owed to team <span>from Payouts</span></div>
      <div class="fin-scroll"><table class="owner-fin-table fin-table"><thead><tr><th>Who</th><th>For</th><th class="num">USD</th><th class="num">UAH</th></tr></thead><tbody>${peopleRowsEn}</tbody></table></div>
    </div>
    <div class="bank-block">
      <div class="hours-group-h">Client payments in</div>
      <div class="fin-scroll"><table class="owner-fin-table fin-table"><thead><tr><th>Date</th><th>Payer</th><th class="num">Amount</th><th>Matched</th></tr></thead><tbody>${inflows}</tbody></table></div>
    </div>
  </div>`;

  if (isPhone() && state.view === "ownerFinance") {
    const title = document.querySelector(".board-title");
    if (title) title.innerHTML = sampleBank ? `Bank <span class="bank-example">Example figures</span>` : "Bank";
  }

  $("ownerFinSync")?.addEventListener("click", async () => {
    toast("Sync Monobank…");
    const next = await loadOwnerFinanceSummary(true);
    paintOwnerFinance(next);
  });
  $("ownerTaxSave")?.addEventListener("click", async () => {
    const raw = String($("ownerTaxPct")?.value || "").replace(",", ".");
    const out = await api("/api/owner/finance/settings", {
      taxReservePct: Number(raw),
      month: state.month,
    });
    if (out?.error) {
      toast(out.error);
      return;
    }
    state.ownerFinanceSnap = out.summary || state.ownerFinanceSnap;
    paintOwnerFinance(state.ownerFinanceSnap);
    toast("Rate saved");
  });
  root.querySelectorAll("[data-owner-match]").forEach((sel) => {
    sel.addEventListener("change", async () => {
      const txnId = sel.getAttribute("data-owner-match");
      const invoiceId = sel.value || "";
      const out = await api("/api/owner/finance/match", { txnId, invoiceId, month: state.month });
      if (out?.error) {
        toast(out.error);
        return;
      }
      state.ownerFinanceSnap = out.summary || state.ownerFinanceSnap;
      paintOwnerFinance(state.ownerFinanceSnap);
      toast(invoiceId ? "Matched" : "Unmatched");
    });
  });
}

function openCabinetMoney() {
  if (!isFinance()) return false;
  state.moneyClient = state.moneyClient || "all";
  if (state.view === "close") return false;
  state.view = "close";
  return true;
}

function openCabinetHours() {
  return openStudioHours();
}

function openCabinetSettings() {
  if (isFinance()) return openStudioClientsHub();
  return openStudioCrew();
}

function moneyClientSwitchHtml(aria, opts = {}) {
  const withAll = Boolean(opts.all);
  const active = withAll ? state.moneyClient || "all" : activeClientId();
  const allBtn = withAll
    ? `<button type="button" class="ios-seg${active === "all" ? " is-on" : ""}" data-money-client="all" role="tab" aria-selected="${active === "all"}"><span>All</span></button>`
    : "";
  return `<div class="ios-segment money-clients" role="tablist" aria-label="${escapeHtml(aria || "Client")}">${allBtn}${liveClients()
    .map(
      (c) =>
        `<button type="button" class="ios-seg${c.id === active ? " is-on" : ""}" data-money-client="${escapeHtml(c.id)}" role="tab" aria-selected="${c.id === active}"><span>${escapeHtml(c.label)}</span></button>`
    )
    .join("")}</div>`;
}

function bindMoneyClientSwitch(keepView, opts = {}) {
  const withAll = Boolean(opts.all);
  $("board")?.querySelectorAll("[data-money-client]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const next = btn.dataset.moneyClient;
      if (!next) return;
      if (withAll) {
        if (next === (state.moneyClient || "all")) return;
        state.moneyClient = next;
        if (next !== "all") {
          setBoardClient(next);
          state.hoursClient = next;
        }
        state.view = keepView;
        render();
        return;
      }
      if (next === activeClientId()) return;
      setBoardClient(next);
      state.hoursClient = next;
      state.view = keepView;
      render();
    });
  });
}

function bindCabinetSectionTabs() {
  $("board")?.querySelectorAll("[data-cab-tab]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const next = btn.dataset.cabTab;
      if (!isFinance()) return;
      const changed =
        next === "month" || next === "overview"
          ? openStudioFinance()
          : next === "payouts"
            ? openStudioPayouts()
            : next === "bank"
              ? openOwnerFinance()
              : next === "clients"
                ? openStudioClientsHub()
                : next === "team"
                  ? openStudioTeam()
                  : next === "crew"
                    ? openStudioCrew()
                    : false;
      if (changed) render();
    });
  });
}

function studioPageHtml({ actions = "", body = "", lead = "" }) {
  const tabs = cabinetSectionTabsHtml();
  const head =
    tabs || actions
      ? `<header class="ios-page-header studio-head">
        <div class="studio-head-row">
          ${tabs}
          <div class="ios-page-actions">${actions}</div>
        </div>
      </header>`
      : "";
  return `<section class="ios-page studio-page">
      ${head}
      ${lead || ""}
      <div class="ios-stack">${body}</div>
    </section>`;
}

/** Settings · Clients / Team / Crew — one toolbar row of section tabs. */
function settingsPageChrome({ body = "", actions = "", lead = "" }) {
  const tabs = cabinetSectionTabsHtml();
  return `<section class="ios-page studio-page settings-page">
      <header class="ios-page-header studio-head settings-toolbar">
        ${tabs}
        <div class="settings-toolbar-spacer" aria-hidden="true"></div>
        <div class="ios-page-actions settings-toolbar-actions">${actions}</div>
      </header>
      ${lead || ""}
      <div class="ios-stack">${body}</div>
    </section>`;
}

function moneyPageChrome({ body = "", actions = "", clients = true, allClients = false, period = false }) {
  const tabs = cabinetSectionTabsHtml();
  const periodHtml = period ? moneyPeriodTriggerHtml() : "";
  const clientSwitch = clients ? moneyClientSwitchHtml("Client", { all: allClients }) : "";
  return `<section class="ios-page studio-page money-page">
      <header class="ios-page-header studio-head money-toolbar">
        ${tabs}
        <div class="money-toolbar-spacer" aria-hidden="true"></div>
        <div class="ios-page-actions money-toolbar-actions">${periodHtml}${actions}</div>
        ${clientSwitch}
      </header>
      <div class="ios-stack">${body}</div>
    </section>`;
}

function hoursClientStripHtml() {
  const cid = activeClientId();
  const rows = (state.db?.tasks || []).filter((t) => taskMonth(t) === state.month && clientOf(t) === cid);
  const hours = rows.reduce((s, t) => s + hoursOf(t), 0);
  const shifts = rows.reduce((s, t) => s + (Number(t.shifts) || 0), 0);
  const note = cid === "superplay" ? `${fmtReportNum(shifts, 1)} shifts · ${rows.length} projects` : `${rows.length} projects`;
  return `<div class="hours-kpis fin-kpis">
      <div class="kpi is-hero"><span>${escapeHtml(clientMeta(cid).label)}</span><b>${fmtHour(hours)} h</b><small>${escapeHtml(note)}</small></div>
    </div>`;
}

function hoursClientSwitchHtml() {
  const active = state.hoursClient === "all" ? "all" : activeClientId();
  const btn = (id, label) =>
    `<button type="button" class="ios-seg${id === active ? " is-on" : ""}" data-hours-client="${escapeHtml(id)}" role="tab" aria-selected="${id === active}"><span>${escapeHtml(label)}</span></button>`;
  return `<div class="ios-segment money-clients hours-clients" role="tablist" aria-label="Client">${btn("all", "All")}${liveClients()
    .map((c) => btn(c.id, c.label))
    .join("")}</div>`;
}

function hoursSummaryStripHtml() {
  const bank = playtikaBankSnap();
  const monthRows = (state.db?.tasks || []).filter((t) => taskMonth(t) === state.month);
  const hours = monthRows.reduce((s, t) => s + hoursOf(t), 0);
  const shifts = monthRows.reduce((s, t) => s + (Number(t.shifts) || 0), 0);
  const slotHours = monthRows.filter((t) => clientOf(t) === "slotomania").reduce((s, t) => s + hoursOf(t), 0);
  const left = Number(bank?.left);
  const leftLabel = Number.isFinite(left) ? `${fmtReportNum(left, 1)} h left` : "—";
  const ordered = Number(bank?.ordered);
  const used = Number(bank?.used);
  const bankNote =
    Number.isFinite(ordered) && Number.isFinite(used)
      ? `${fmtReportNum(ordered, 1)} ordered · ${fmtReportNum(used, 1)} used`
      : "";
  return `<div class="hours-kpis fin-kpis">
      <div class="kpi is-hero"><span>Playtika · hour bank</span><b>${escapeHtml(leftLabel)}</b>${bankNote ? `<small>${escapeHtml(bankNote)}</small>` : ""}</div>
      <div class="kpi"><span>Hours this month</span><b>${fmtHour(hours)} h</b><small>${fmtReportNum(shifts, 1)} shifts · ${monthRows.length} projects</small></div>
      <div class="kpi"><span>Slotomania</span><b>${fmtHour(slotHours)} h</b><small>hours this month</small></div>
    </div>`;
}

function bindHoursClientSwitch() {
  $("board")?.querySelectorAll("[data-hours-client]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const next = btn.dataset.hoursClient;
      if (!next || next === (state.hoursClient === "all" ? "all" : activeClientId())) return;
      state.hoursClient = next;
      if (next !== "all") setBoardClient(next);
      state.view = "report";
      render();
    });
  });
}

function hoursAllBodyHtml() {
  const blocks = liveClients()
    .flatMap((c) => {
      const tasks = (state.db?.tasks || []).filter((t) => taskMonth(t) === state.month && clientOf(t) === c.id);
      if (!tasks.length) return [];
      const sections = reportSections(tasks);
      return sections.map((sec) => {
        const totalH = sec.rows.reduce((s, t) => s + hoursOf(t), 0);
        const totalS = sec.rows.reduce((s, t) => s + (Number(t.shifts) || 0), 0);
        const body = sec.rows
          .map(
            (t) =>
              `<tr class="sp-row${isClosedTask(t) ? " is-closed" : ""}"><td class="sp-name" data-tip="${escapeHtml(t.name)}">${isPhone() ? phoneListNameHtml(t) : listNameHtml(t)}</td><td class="sp-st">${statusChip(t)}</td><td class="sp-num sp-shifts">${fmtReportNum(t.shifts, 3)}</td><td class="sp-num sp-hours">${fmtHour(hoursOf(t))}</td></tr>`
          )
          .join("");
        return `<div class="hours-group">
          <div class="hours-group-h">${escapeHtml(c.label)} · ${escapeHtml(sec.label)} <span>${sec.rows.length} project${sec.rows.length === 1 ? "" : "s"} · ${fmtHour(totalH)} h</span></div>
          <div class="sp-sheet"><div class="sp-scroll"><table class="sp-table"><thead><tr><th class="sp-name">Project</th><th class="sp-st">Status</th><th class="sp-num sp-shifts">Shifts</th><th class="sp-num sp-hours">Hours</th></tr></thead><tbody>${body}<tr class="sp-dir-total"><td class="sp-name">Total · ${sec.rows.length} projects</td><td></td><td class="sp-num sp-shifts">${fmtReportNum(totalS, 1)}</td><td class="sp-num sp-hours">${fmtHour(totalH)}</td></tr></tbody></table></div><span class="sp-col-splitter" data-tip="Drag to resize · double-click to fit longest name" role="separator" aria-orientation="vertical"></span></div>
        </div>`;
      });
    })
    .join("");
  return blocks || emptyStateHtml(`No hours in ${monthLabel(state.month)}.`, "");
}

function hoursPageChrome({ body = "", actions = "", kpis = "" }) {
  // Hours = client reconciliation list — not Money tabs.
  const clients = hoursClientSwitchHtml();
  return `<section class="ios-page studio-page hours-page">
      <header class="ios-page-header studio-head hours-toolbar">
        ${clients}
        ${kpis ? `<div class="hours-toolbar-kpis sp-kpis">${kpis}</div>` : ""}
        <div class="hours-toolbar-spacer" aria-hidden="true"></div>
        <div class="ios-page-actions hours-toolbar-actions">${actions}</div>
      </header>
      <div class="ios-stack">${body}</div>
    </section>`;
}

function cabinetFieldRow(label, controlHtml, { last = false } = {}) {
  return `<div class="ios-row${last ? " is-last" : ""}">
      <span class="ios-row-label">${escapeHtml(label)}</span>
      <div class="ios-row-control">${controlHtml}</div>
    </div>`;
}

function cabinetBillingLabel(kind) {
  if (kind === "prepaid_hours") return "Prepaid hour bank";
  if (kind === "quote_po") return "Quote → PO → invoice";
  return "Month-end invoice";
}

function cabinetRatesLabel(row) {
  const rates = row.rates || {};
  const dirs = row.directions || [];
  const bits = [];
  if (dirs.includes("mgx") && rates.mgx != null) bits.push(`$${rates.mgx}/h`);
  if (dirs.includes("playables") && rates.playables != null) bits.push(`$${rates.playables}/h`);
  if (!bits.length && row.money === "quote_po") return "Per quote";
  return bits.join(" · ") || "—";
}

function cabinetBoardsLabel(row) {
  const dirs = row.directions || [];
  return dirs.map((d) => (d === "playables" ? "Playables" : "MGX")).join(" · ") || "—";
}

function cabinetFormInnerHtml(row) {
  const dirs = row.directions || [];
  const rates = row.rates || {};
  const lines = row.lines || {};
  const mgxLines = (lines.mgx || []).join(", ");
  const playLines = (lines.playables || []).join(", ");
  const mgxUnit = " $ per hour";
  const playUnit = row.money === "quote_po" ? " $ per pack" : " $ per hour";
  return `
      <p class="ios-section-label">Identity</p>
      <div class="ios-group">
        ${cabinetFieldRow("Name", `<input class="cab-label ios-input" value="${escapeHtml(row.label || "")}" autocomplete="off" />`)}
        ${cabinetFieldRow("Client login", `<input class="cab-login ios-input" value="${escapeHtml(row.login || row.label || "")}" autocomplete="off" />`)}
        ${cabinetFieldRow("PIN", `<input class="cab-pin ios-input" value="${escapeHtml(row.pin || "")}" inputmode="numeric" maxlength="8" autocomplete="off" />`, { last: true })}
      </div>
      <p class="ios-section-label">Billing</p>
      <div class="ios-group">
        ${cabinetFieldRow(
          "Model",
          `<div class="cab-model" role="tablist" aria-label="Billing model">
            <button type="button" class="cab-model-btn${row.money === "month_end" || !row.money ? " is-on" : ""}" data-cab-money="month_end">Month-end invoice</button>
            <button type="button" class="cab-model-btn${row.money === "prepaid_hours" ? " is-on" : ""}" data-cab-money="prepaid_hours">Prepaid hours bank</button>
            <button type="button" class="cab-model-btn${row.money === "quote_po" ? " is-on" : ""}" data-cab-money="quote_po">Quote → PO → invoice</button>
          </div>
          <select class="cab-money ios-select" hidden>
            <option value="month_end"${row.money === "month_end" ? " selected" : ""}>Month-end invoice</option>
            <option value="prepaid_hours"${row.money === "prepaid_hours" ? " selected" : ""}>Prepaid hours bank</option>
            <option value="quote_po"${row.money === "quote_po" ? " selected" : ""}>Quote → PO → invoice</option>
          </select>`
        )}
        ${cabinetFieldRow(
          "Client wait limit",
          `<input class="cab-wait-limit ios-input ios-input-num" type="number" min="0" step="0.5" data-unit="days" value="${row.clientWaitLimitDays != null && row.clientWaitLimitDays !== "" ? escapeHtml(String(row.clientWaitLimitDays)) : ""}" />`,
          { last: true }
        )}
      </div>
      <p class="ios-section-label">Boards & rates</p>
      <div class="ios-group">
        ${cabinetFieldRow(
          "MGX",
          `<button type="button" class="ios-switch${dirs.includes("mgx") ? " is-on" : ""} cab-dir-toggle" data-cab-dir="mgx" role="switch" aria-checked="${dirs.includes("mgx") ? "true" : "false"}"></button>
           <input type="checkbox" class="cab-dir-mgx" ${dirs.includes("mgx") ? "checked" : ""} hidden />`
        )}
        <div class="cab-dir-block" data-cab-for="mgx"${dirs.includes("mgx") ? "" : " hidden"}>
          ${cabinetFieldRow("MGX rate", `<span class="cab-rate-wrap"><input class="cab-rate-mgx ios-input ios-input-num" type="number" min="0" step="0.5" data-unit="$/h" value="${rates.mgx != null ? rates.mgx : ""}" /><span class="muted">${mgxUnit}</span></span>`)}
          ${cabinetFieldRow("MGX lines", `<input class="cab-lines-mgx ios-input" value="${escapeHtml(mgxLines)}" placeholder="DX, DD" />`)}
        </div>
        ${cabinetFieldRow(
          "Playables",
          `<button type="button" class="ios-switch${dirs.includes("playables") ? " is-on" : ""} cab-dir-toggle" data-cab-dir="playables" role="switch" aria-checked="${dirs.includes("playables") ? "true" : "false"}"></button>
           <input type="checkbox" class="cab-dir-play" ${dirs.includes("playables") ? "checked" : ""} hidden />`
        )}
        <div class="cab-dir-block" data-cab-for="playables"${dirs.includes("playables") ? "" : " hidden"}>
          ${cabinetFieldRow("Playable rate", `<span class="cab-rate-wrap"><input class="cab-rate-play ios-input ios-input-num" type="number" min="0" step="0.5" data-unit="$/h" value="${rates.playables != null ? rates.playables : ""}" /><span class="muted">${playUnit}</span></span>`)}
          ${cabinetFieldRow("Playable lines", `<input class="cab-lines-play ios-input" value="${escapeHtml(playLines)}" placeholder="DS, DM" />`, { last: true })}
        </div>
      </div>
      <p class="ios-section-label">Google Drive</p>
      <div class="ios-group">
        ${cabinetFieldRow("Root folder", `<input class="cab-drive-root ios-input" value="${escapeHtml(row.driveRoot || "")}" placeholder="https://drive.google.com/…" />`)}
        ${cabinetFieldRow("Docs", `<input class="cab-drive-docs ios-input" value="${escapeHtml(row.driveDocs || "")}" />`)}
        ${cabinetFieldRow("CALC", `<input class="cab-drive-calc ios-input" value="${escapeHtml(row.driveCalc || "")}" />`, { last: true })}
      </div>`;
}

function cabinetCardHtml(row, { collapsed = false } = {}) {
  const status = row.archived ? "Archived" : "Active";
  const statusClass = row.archived ? "is-archived" : "is-active";
  const letter = escapeHtml((row.label || row.id || "?").slice(0, 1).toUpperCase());
  const boardBits = cabinetBoardsLabel(row);
  const summary = `${moneyKindShort(row.money)} · ${boardBits}`;
  const inner = cabinetFormInnerHtml(row);
  const mark = clientMark(row.id) || letter;
  return `<article class="ios-cabinet${row.archived ? " is-archived" : ""}${collapsed ? " is-collapsed" : ""}" data-id="${escapeHtml(row.id)}">
      <button type="button" class="ios-hero cab-toggle" aria-expanded="${collapsed ? "false" : "true"}">
        <div class="ios-hero-icon${clientDotClass(row.id)}" aria-hidden="true">${escapeHtml(mark)}</div>
        <div class="ios-hero-text">
          <h3>${escapeHtml(row.label || row.id)}</h3>
          <p>${escapeHtml(summary)}</p>
        </div>
        <span class="ios-status ${statusClass}">${escapeHtml(status)}</span>
        <span class="cab-chev" aria-hidden="true"></span>
      </button>
      <div class="cab-body"${collapsed ? " hidden" : ""}>${inner}
      <div class="ios-actions">
        <button type="button" class="ios-btn ios-btn-primary cab-save" disabled>Save</button>
        <button type="button" class="ios-btn ${row.archived ? "ios-btn-secondary" : "ios-btn-danger"} cab-archive">${row.archived ? "Unarchive" : "Archive"}</button>
      </div></div>
    </article>`;
}

function cabinetTableRowHtml(row, { selected = false } = {}) {
  const mark = clientMark(row.id) || (row.label || row.id || "?").slice(0, 2).toUpperCase();
  const state = row.archived ? "Archived" : "Active";
  return `<button type="button" class="cab-table-row${selected ? " is-on" : ""}${row.archived ? " is-archived" : ""}" data-open-cabinet="${escapeHtml(row.id)}">
      <span class="cab-td-client"><span class="client-dot${clientDotClass(row.id)}" aria-hidden="true"></span><b class="cab-mark">${escapeHtml(mark)}</b> ${escapeHtml(row.label || row.id)}</span>
      <span class="cab-td-billing">${escapeHtml(cabinetBillingLabel(row.money))}</span>
      <span class="cab-td-boards">${escapeHtml(cabinetBoardsLabel(row))}</span>
      <span class="cab-td-rates">${escapeHtml(cabinetRatesLabel(row))}</span>
      <span class="cab-td-state${row.archived ? " is-muted" : " is-ok"}">${escapeHtml(state)}</span>
    </button>`;
}

function cabinetPayloadFromCard(card) {
  const directions = [];
  if (card.querySelector(".cab-dir-mgx")?.checked) directions.push("mgx");
  if (card.querySelector(".cab-dir-play")?.checked) directions.push("playables");
  const rates = {};
  const mgxRate = card.querySelector(".cab-rate-mgx")?.value;
  const playRate = card.querySelector(".cab-rate-play")?.value;
  if (mgxRate !== "" && mgxRate != null) rates.mgx = Number(mgxRate);
  if (playRate !== "" && playRate != null) rates.playables = Number(playRate);
  const lines = {};
  const mgxLines = String(card.querySelector(".cab-lines-mgx")?.value || "")
    .split(/[,\s]+/)
    .map((x) => x.trim().toUpperCase())
    .filter(Boolean);
  const playLines = String(card.querySelector(".cab-lines-play")?.value || "")
    .split(/[,\s]+/)
    .map((x) => x.trim().toUpperCase())
    .filter(Boolean);
  if (mgxLines.length) lines.mgx = mgxLines;
  if (playLines.length) lines.playables = playLines;
  return {
    id: card.dataset.id,
    label: String(card.querySelector(".cab-label")?.value || "").trim(),
    login: String(card.querySelector(".cab-login")?.value || "").trim(),
    pin: String(card.querySelector(".cab-pin")?.value || "").trim(),
    money: card.querySelector(".cab-money")?.value || "month_end",
    directions,
    rates,
    lines,
    driveRoot: String(card.querySelector(".cab-drive-root")?.value || "").trim(),
    driveDocs: String(card.querySelector(".cab-drive-docs")?.value || "").trim(),
    driveCalc: String(card.querySelector(".cab-drive-calc")?.value || "").trim(),
    clientWaitLimitDays: String(card.querySelector(".cab-wait-limit")?.value || "").trim(),
    role: "finance",
  };
}

function cabinetCardFingerprint(card) {
  const p = cabinetPayloadFromCard(card);
  return JSON.stringify({
    label: p.label,
    login: p.login,
    pin: p.pin,
    money: p.money,
    directions: p.directions,
    rates: p.rates,
    lines: p.lines,
    driveRoot: p.driveRoot,
    driveDocs: p.driveDocs,
    driveCalc: p.driveCalc,
    clientWaitLimitDays: p.clientWaitLimitDays,
  });
}

function refreshCabinetSave(card) {
  if (!card) return;
  const btn = card.querySelector(".cab-save");
  if (!btn) return;
  const base = card.dataset.cabBase || "";
  setIdleEnabled(btn, cabinetCardFingerprint(card) !== base);
}

function cabinetAddCardHtml() {
  const draft = state.cabinetsAddDraft || { label: "", money: "month_end", mgx: true, play: false };
  const money = draft.money || "month_end";
  const open = Boolean(state.cabinetsAddOpen);
  return `<article class="ios-cabinet cab-add-card" id="cabAddCard"${open ? "" : " hidden"}>
      <div class="ios-hero">
        <div class="ios-hero-icon" aria-hidden="true">+</div>
        <div class="ios-hero-text">
          <h3>New client</h3>
        </div>
      </div>
      <div class="ios-group">
        ${cabinetFieldRow("Name", `<input class="cab-new-label ios-input" value="${escapeHtml(draft.label || "")}" placeholder="Client name" autocomplete="off" />`)}
        ${cabinetFieldRow(
          "Billing",
          `<select class="cab-new-money ios-select">
            <option value="month_end"${money === "month_end" ? " selected" : ""}>Month-end invoice</option>
            <option value="prepaid_hours"${money === "prepaid_hours" ? " selected" : ""}>Prepaid hours bank</option>
            <option value="quote_po"${money === "quote_po" ? " selected" : ""}>Quote → PO → invoice</option>
          </select>`
        )}
        ${cabinetFieldRow(
          "Boards",
          `<div class="ios-segment" role="group" aria-label="Boards for new client">
            <label class="ios-seg${draft.mgx !== false ? " is-on" : ""}"><input type="checkbox" class="cab-new-mgx"${draft.mgx !== false ? " checked" : ""} /><span>MGX</span></label>
            <label class="ios-seg${draft.play ? " is-on" : ""}"><input type="checkbox" class="cab-new-play"${draft.play ? " checked" : ""} /><span>Playables</span></label>
          </div>`,
          { last: true }
        )}
      </div>
      <div class="ios-actions">
        <button type="button" class="ios-btn ios-btn-primary" id="cabAddSave">Create</button>
        <button type="button" class="ios-btn ios-btn-secondary" id="cabAddCancel">Cancel</button>
      </div>
    </article>`;
}

function bindCabinetCards() {
  $("board").querySelectorAll(".ios-cabinet:not(.cab-add-card)").forEach((card) => {
    const syncDirs = () => {
      const mgxOn = Boolean(card.querySelector(".cab-dir-mgx")?.checked);
      const playOn = Boolean(card.querySelector(".cab-dir-play")?.checked);
      card.querySelector(".cab-dir-mgx")?.closest(".ios-seg")?.classList.toggle("is-on", mgxOn);
      card.querySelector(".cab-dir-play")?.closest(".ios-seg")?.classList.toggle("is-on", playOn);
      card.querySelectorAll('[data-cab-for="mgx"]').forEach((el) => {
        el.hidden = !mgxOn;
      });
      card.querySelectorAll('[data-cab-for="playables"]').forEach((el) => {
        el.hidden = !playOn;
      });
      const blocks = [...card.querySelectorAll(".cab-dir-block")].filter((el) => !el.hidden);
      card.querySelectorAll(".cab-dir-block .ios-row").forEach((row) => row.classList.remove("is-last"));
      const lastBlock = blocks[blocks.length - 1];
      const lastRow = lastBlock?.querySelector(".ios-row:last-child");
      if (lastRow) lastRow.classList.add("is-last");
    };
    syncDirs();
    card.dataset.cabBase = cabinetCardFingerprint(card);
    refreshCabinetSave(card);
    const markDirty = () => {
      syncDirs();
      refreshCabinetSave(card);
    };
    card.querySelectorAll(".cab-dir-mgx, .cab-dir-play").forEach((input) => {
      input.addEventListener("change", markDirty);
    });
    card.querySelectorAll(".cab-body input, .cab-body select").forEach((el) => {
      el.addEventListener("input", () => refreshCabinetSave(card));
      el.addEventListener("change", markDirty);
    });
    card.querySelector(".cab-toggle")?.addEventListener("click", () => {
      const id = card.dataset.id;
      const open = card.classList.contains("is-collapsed");
      if (open) state.cabinetsExpanded[id] = true;
      else delete state.cabinetsExpanded[id];
      card.classList.toggle("is-collapsed", !open);
      const body = card.querySelector(".cab-body");
      if (body) body.hidden = !open;
      card.querySelector(".cab-toggle")?.setAttribute("aria-expanded", open ? "true" : "false");
    });
  });
  $("board").querySelectorAll(".cab-save").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const card = btn.closest(".ios-cabinet");
      if (!card || btn.disabled) return;
      const payload = cabinetPayloadFromCard(card);
      if (!payload.label) {
        toast("Name cannot be empty");
        return;
      }
      if (!payload.directions.length) {
        toast("Pick MGX and/or Playables");
        return;
      }
      setBusy(btn, true, "Saving…");
      try {
        const out = state.previewMode
          ? previewCabinetWrite(payload)
          : await api("/api/clients/cabinets/save", payload);
        if (out.error) {
          toast(out.error);
          return;
        }
        if (out.state && !state.previewMode) applyState(out.state);
        state.cabinetList = out.cabinets || state.cabinetList;
        if (!state.previewMode) await refreshClientRegistry({ quiet: true });
        renderCabinets();
        renderBoardsNav();
      } finally {
        setBusy(btn, false);
      }
    });
  });
  $("board").querySelectorAll(".cab-archive").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const card = btn.closest(".ios-cabinet");
      if (!card) return;
      const archived = !card.classList.contains("is-archived");
      setBusy(btn, true, archived ? "Archiving…" : "Restoring…");
      try {
        const out = state.previewMode
          ? previewCabinetWrite({ id: card.dataset.id, label: card.querySelector(".cab-label")?.value || card.dataset.id }, { archived })
          : await api("/api/clients/cabinets/archive", {
              id: card.dataset.id,
              archived,
              role: "finance",
            });
        if (out.error) {
          toast(out.error);
          return;
        }
        if (out.state && !state.previewMode) applyState(out.state);
        state.cabinetList = out.cabinets || state.cabinetList;
        if (!state.previewMode) await refreshClientRegistry({ quiet: true });
        renderCabinets();
        renderBoardsNav();
      } finally {
        setBusy(btn, false);
      }
    });
  });
}

function captureCabinetAddDraft() {
  const card = $("cabAddCard");
  if (!card) return;
  state.cabinetsAddDraft = {
    label: String(card.querySelector(".cab-new-label")?.value || ""),
    money: card.querySelector(".cab-new-money")?.value || "month_end",
    mgx: Boolean(card.querySelector(".cab-new-mgx")?.checked),
    play: Boolean(card.querySelector(".cab-new-play")?.checked),
  };
}

function bindCabinetAddForm() {
  const card = $("cabAddCard");
  const syncNewDirs = () => {
    if (!card) return;
    card.querySelector(".cab-new-mgx")?.closest(".ios-seg")?.classList.toggle("is-on", Boolean(card.querySelector(".cab-new-mgx")?.checked));
    card.querySelector(".cab-new-play")?.closest(".ios-seg")?.classList.toggle("is-on", Boolean(card.querySelector(".cab-new-play")?.checked));
    captureCabinetAddDraft();
  };
  card?.querySelector(".cab-new-label")?.addEventListener("input", captureCabinetAddDraft);
  card?.querySelector(".cab-new-money")?.addEventListener("change", captureCabinetAddDraft);
  card?.querySelectorAll(".cab-new-mgx, .cab-new-play").forEach((input) => {
    input.addEventListener("change", syncNewDirs);
  });
  $("cabAdd")?.addEventListener("click", () => {
    state.cabinetsAddOpen = true;
    if (!card) {
      renderCabinets();
      return;
    }
    card.hidden = false;
    card.querySelector(".cab-new-label")?.focus();
    card.scrollIntoView({ behavior: "smooth", block: "nearest" });
  });
  $("cabAddCancel")?.addEventListener("click", () => {
    state.cabinetsAddOpen = false;
    state.cabinetsAddDraft = { label: "", money: "month_end", mgx: true, play: false };
    if (!card) return;
    card.hidden = true;
    const label = card.querySelector(".cab-new-label");
    if (label) label.value = "";
  });
  $("cabAddSave")?.addEventListener("click", async () => {
    if (!card) return;
    captureCabinetAddDraft();
    const label = String(card.querySelector(".cab-new-label")?.value || "").trim();
    if (!label) {
      toast("Name cannot be empty");
      card.querySelector(".cab-new-label")?.focus();
      return;
    }
    const directions = [];
    if (card.querySelector(".cab-new-mgx")?.checked) directions.push("mgx");
    if (card.querySelector(".cab-new-play")?.checked) directions.push("playables");
    if (!directions.length) {
      toast("Pick MGX and/or Playables");
      return;
    }
    const money = card.querySelector(".cab-new-money")?.value || "month_end";
    const rates = {};
    if (directions.includes("mgx")) rates.mgx = 35;
    if (directions.includes("playables")) rates.playables = 40;
    const go = $("cabAddSave");
    setBusy(go, true, "Creating…");
    try {
      const payload = { label, directions, money, rates, role: "finance" };
      const out = state.previewMode ? previewCabinetWrite(payload) : await api("/api/clients/cabinets/save", payload);
      if (out.error) {
        toast(out.error);
        return;
      }
      if (out.state && !state.previewMode) applyState(out.state);
      state.cabinetList = out.cabinets || state.cabinetList;
      if (!state.previewMode) await refreshClientRegistry({ quiet: true });
      state.cabinetsAddOpen = false;
      state.cabinetsAddDraft = { label: "", money: "month_end", mgx: true, play: false };
      state.cabinetsFocusId = out.cabinet?.id || "";
      if (state.cabinetsFocusId) state.cabinetsExpanded[state.cabinetsFocusId] = true;
      renderCabinets();
      renderBoardsNav();
    } finally {
      setBusy(go, false);
    }
  });
}

function paintCabinetsView() {
  if (!isFinance() || state.view !== "cabinets") return;
  // Settings · Clients always uses the hub list (one client path was leftover chrome).
  state.cabinetsScope = "all";
  const rows = state.cabinetList || [];
  const status = state.cabinetsStatusFilter || "active";
  const activeN = rows.filter((row) => !row.archived).length;
  const archivedN = rows.filter((row) => row.archived).length;
  const visible = rows.filter((row) => {
    if (status === "active") return !row.archived;
    if (status === "archived") return Boolean(row.archived);
    return true;
  });
  const openId = String(state.cabinetsOpenId || "");
  const list = visible.length
    ? `<div class="cab-table">
        <div class="cab-table-head" aria-hidden="true">
          <span>Client</span><span>Billing</span><span>Boards</span><span>Rates</span><span>State</span>
        </div>
        ${visible.map((row) => cabinetTableRowHtml(row, { selected: row.id === openId })).join("")}
      </div>`
    : `<div class="ios-empty">${state.cabinetsLoading ? "Loading…" : status === "archived" ? "No archived cabinets." : "No cabinets yet."}</div>`;
  // Status chips and Add sit on the Settings tab row, in normal flow, so they stay beside the tabs when the window resizes.
  const body = `<div class="team-shell cab-shell settings-reading calm-clients">
      ${status !== "archived" ? cabinetAddCardHtml() : ""}
      ${list}
    </div>`;
  $("board").innerHTML = settingsPageChrome({
    body,
    actions: `<div class="ios-segment cab-status-switch" role="tablist" aria-label="Client status">
          <button type="button" class="ios-seg${status === "active" ? " is-on" : ""}" data-cab-status="active" role="tab" aria-selected="${status === "active"}"><span>Active ${activeN}</span></button>
          <button type="button" class="ios-seg${status === "archived" ? " is-on" : ""}" data-cab-status="archived" role="tab" aria-selected="${status === "archived"}"><span>Archived ${archivedN}</span></button>
        </div>
        <button type="button" class="btn primary" id="cabAdd">+ Add client</button>`,
  });
  bindCabinetSectionTabs();
  $("board")?.querySelectorAll("[data-cab-status]").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.cabinetsStatusFilter = btn.dataset.cabStatus || "active";
      paintCabinetsView();
    });
  });
  placeFix13Chrome();
  $("board")?.querySelectorAll("[data-open-cabinet]").forEach((btn) => {
    btn.addEventListener("click", () => openCabinetDrawer(btn.dataset.openCabinet));
  });
  bindCabinetAddForm();
  if (state.cabinetsFocusId) {
    const id = state.cabinetsFocusId;
    state.cabinetsFocusId = "";
    openCabinetDrawer(id);
  } else if (openId) {
    openCabinetDrawer(openId, { quiet: true });
  }
}

async function openCabinetDrawer(id, { quiet = false } = {}) {
  const row = (state.cabinetList || []).find((r) => r.id === id);
  if (!row) return;
  state.cabinetsOpenId = id;
  // Highlight selected row without full re-render when already on the page.
  $("board")?.querySelectorAll("[data-open-cabinet]").forEach((el) => {
    el.classList.toggle("is-on", el.dataset.openCabinet === id);
  });
  if (state.openId) {
    // Don't conflict with a Pipeline task card — close it first.
    state.openId = null;
  }
  const mark = clientMark(row.id) || (row.label || "?").slice(0, 2).toUpperCase();
  const status = row.archived ? "Archived" : "Active";
  const drawer = $("drawer");
  const bg = $("drawerBg");
  if (!drawer || !bg) return;
  drawer.innerHTML = `
    <div class="drawer-head cab-drawer-head">
      <button type="button" class="drawer-x" id="closeCabinetDrawer" aria-label="Close">×</button>
      <div class="cab-drawer-title">
        <span class="cab-drawer-kicker">Client cabinet · ${escapeHtml(cabinetBillingLabel(row.money))} · ${escapeHtml(cabinetBoardsLabel(row))}</span>
        <h2>${escapeHtml(row.label || row.id)}</h2>
        <span class="ios-status ${row.archived ? "is-archived" : "is-active"}">${escapeHtml(status)}</span>
      </div>
      <button type="button" class="btn primary cab-save" disabled>Save</button>
    </div>
    <div class="drawer-body">
      <article class="ios-cabinet cab-drawer-card" data-id="${escapeHtml(row.id)}">
        <div class="cab-body">${cabinetFormInnerHtml(row)}</div>
      </article>
    </div>
    <div class="drawer-actions">
      <div class="drawer-actions-main">
        <button type="button" class="btn ghost${row.archived ? "" : " danger"} cab-archive">${row.archived ? "Unarchive" : "Archive"}</button>
      </div>
      <div class="drawer-actions-end">
        <button type="button" class="btn ghost" id="cancelCabinetDrawer">Cancel</button>
        <button type="button" class="btn primary cab-save" disabled>Save</button>
      </div>
    </div>`;
  document.documentElement.classList.add("card-open", "cab-drawer-open");
  bg.classList.add("show");
  bg.setAttribute("aria-hidden", "false");
  bindCabinetDrawerCard(drawer.querySelector(".ios-cabinet"));
  $("closeCabinetDrawer")?.addEventListener("click", () => closeCabinetDrawer());
  $("cancelCabinetDrawer")?.addEventListener("click", () => closeCabinetDrawer());
  $("cabDrawerMore")?.addEventListener("click", (e) => {
    e.stopPropagation();
    const pop = $("cabDrawerMorePop");
    const btn = $("cabDrawerMore");
    if (!pop || !btn) return;
    const open = pop.hidden;
    pop.hidden = !open;
    btn.setAttribute("aria-expanded", open ? "true" : "false");
  });
  if (!quiet) drawer.querySelector(".cab-label")?.focus();
}

function closeCabinetDrawer() {
  state.cabinetsOpenId = "";
  document.documentElement.classList.remove("cab-drawer-open");
  $("board")?.querySelectorAll("[data-open-cabinet].is-on").forEach((el) => el.classList.remove("is-on"));
  const bg = $("drawerBg");
  const drawer = $("drawer");
  if (drawer && drawer.querySelector(".cab-drawer-card")) {
    drawer.innerHTML = "";
    bg?.classList.remove("show");
    bg?.setAttribute("aria-hidden", "true");
    document.documentElement.classList.remove("card-open");
  }
}

function bindCabinetDrawerCard(card) {
  if (!card) return;
  const syncDirs = () => {
    const mgxOn = Boolean(card.querySelector(".cab-dir-mgx")?.checked);
    const playOn = Boolean(card.querySelector(".cab-dir-play")?.checked);
    card.querySelectorAll('[data-cab-for="mgx"]').forEach((el) => {
      el.hidden = !mgxOn;
    });
    card.querySelectorAll('[data-cab-for="playables"]').forEach((el) => {
      el.hidden = !playOn;
    });
    card.querySelectorAll(".cab-dir-toggle").forEach((btn) => {
      const on = btn.dataset.cabDir === "mgx" ? mgxOn : playOn;
      btn.classList.toggle("is-on", on);
      btn.setAttribute("aria-checked", on ? "true" : "false");
    });
  };
  syncDirs();
  card.dataset.cabBase = cabinetCardFingerprint(card);
  const saveBtns = [...($("drawer")?.querySelectorAll(".cab-save") || [])];
  const saveBtn = saveBtns[0] || card.querySelector(".cab-save");
  const refresh = () => {
    syncDirs();
    const dirty = cabinetCardFingerprint(card) !== (card.dataset.cabBase || "");
    saveBtns.forEach((btn) => setIdleEnabled(btn, dirty));
    if (!saveBtns.length && saveBtn) setIdleEnabled(saveBtn, dirty);
  };
  card.querySelectorAll(".cab-dir-toggle").forEach((btn) => {
    btn.addEventListener("click", () => {
      const dir = btn.dataset.cabDir;
      const box = card.querySelector(dir === "mgx" ? ".cab-dir-mgx" : ".cab-dir-play");
      if (!box) return;
      box.checked = !box.checked;
      refresh();
    });
  });
  card.querySelectorAll("[data-cab-money]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const sel = card.querySelector(".cab-money");
      if (!sel) return;
      sel.value = btn.dataset.cabMoney || "month_end";
      card.querySelectorAll("[data-cab-money]").forEach((b) => b.classList.toggle("is-on", b === btn));
      sel.dispatchEvent(new Event("change", { bubbles: true }));
      refresh();
    });
  });
  card.querySelectorAll("input, select").forEach((el) => {
    el.addEventListener("input", refresh);
    el.addEventListener("change", refresh);
  });
  refresh();
  const saveCabinet = async (btn) => {
    if (!btn || btn.disabled) return;
    const payload = cabinetPayloadFromCard(card);
    if (!payload.label) {
      toast("Name cannot be empty");
      return;
    }
    if (!payload.directions.length) {
      toast("Pick MGX and/or Playables");
      return;
    }
    setBusy(btn, true, "Saving…");
    try {
      const out = state.previewMode
        ? previewCabinetWrite(payload)
        : await api("/api/clients/cabinets/save", payload);
      if (out.error) {
        toast(out.error);
        return;
      }
      if (out.state && !state.previewMode) applyState(out.state);
      state.cabinetList = out.cabinets || state.cabinetList;
      if (!state.previewMode) await refreshClientRegistry({ quiet: true });
      toast("Saved");
      closeCabinetDrawer();
      paintCabinetsView();
      renderBoardsNav();
    } finally {
      setBusy(btn, false);
    }
  };
  (saveBtns.length ? saveBtns : saveBtn ? [saveBtn] : []).forEach((btn) => {
    btn.addEventListener("click", () => saveCabinet(btn));
  });
  $("drawer")?.querySelectorAll(".cab-archive").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const current = (state.cabinetList || []).find((r) => r.id === card.dataset.id);
      const wantArchive = !Boolean(current?.archived);
      setBusy(btn, true, wantArchive ? "Archiving…" : "Restoring…");
      try {
        const out = state.previewMode
          ? previewCabinetWrite({ id: card.dataset.id, label: card.querySelector(".cab-label")?.value || card.dataset.id }, { archived: wantArchive })
          : await api("/api/clients/cabinets/archive", {
              id: card.dataset.id,
              archived: wantArchive,
              role: "finance",
            });
        if (out.error) {
          toast(out.error);
          return;
        }
        if (out.state && !state.previewMode) applyState(out.state);
        state.cabinetList = out.cabinets || state.cabinetList;
        if (!state.previewMode) await refreshClientRegistry({ quiet: true });
        closeCabinetDrawer();
        paintCabinetsView();
        renderBoardsNav();
      } finally {
        setBusy(btn, false);
      }
    });
  });
}

function renderCabinets() {
  if (!isFinance()) {
    state.view = "board";
    render();
    return;
  }
  const had = Array.isArray(state.cabinetList) && state.cabinetList.length;
  paintCabinetsView();
  if (had) return;
  loadCabinetList().then(() => {
    if (state.view === "cabinets") paintCabinetsView();
  });
}

function teamPayoutLabel(p) {
  const bits = personPayBits(p);
  if (bits.fop) return bits.fopReady ? "FOP" : "FOP · setup";
  if (bits.card) return "Card ••••";
  if (bits.iban) return "IBAN ••••";
  return "Missing";
}

function teamPersonRowHtml(p) {
  const pin = String(p.pin || "").trim();
  const pay = teamPayoutLabel(p);
  const payMuted = pay === "Missing" || pay.includes("setup");
  const seat = STUDIO_ROLES.find((r) => r.role === p.role)?.label || jobMeta(p).code;
  const payMissing = pay === "Missing";
  return `<button type="button" class="team-row" data-id="${escapeHtml(p.id)}" data-role="${escapeHtml(p.role || "")}" data-open-person="${escapeHtml(p.id)}">
      <span class="team-row-name">
        ${avatarHtml(p)}
        <span class="team-person-name">${escapeHtml(displayName(p))}</span>
      </span>
      <span class="team-row-seat"><span class="fin-who-tag">${escapeHtml(seat)}</span></span>
      <span class="team-row-pin${pin ? "" : " is-danger"}">${pin ? "Set" : "Missing"}</span>
      <span class="team-row-pay${payMissing ? " is-danger" : payMuted ? " is-muted" : ""}">${escapeHtml(pay)}</span>
    </button>`;
}

function teamListHtml(people) {
  const filter = state.teamGroupFilter || "all";
  const byRole = new Map();
  for (const p of people) {
    const role = p.role || "designer";
    if (!byRole.has(role)) byRole.set(role, []);
    byRole.get(role).push(p);
  }
  for (const rows of byRole.values()) {
    rows.sort((a, b) => String(displayName(a)).localeCompare(String(displayName(b)), undefined, { sensitivity: "base" }));
  }
  const groups = TEAM_GROUPS.filter((g) => filter === "all" || g.id === filter);
  const blocks = groups
    .map((g) => {
      const rows = (byRole.get(g.id) || [])
        .slice()
        .sort((a, b) => String(displayName(a)).localeCompare(String(displayName(b)), undefined, { sensitivity: "base" }));
      if (!rows.length && filter === "all") return "";
      if (!rows.length) {
        return `<section class="team-section role-${escapeHtml(g.id)}" data-role="${escapeHtml(g.id)}">
          <div class="team-group-h">${escapeHtml(g.label)}</div>
          ${emptyStateHtml("No one here yet.", "Add person stays in the toolbar.")}
        </section>`;
      }
      return `<section class="team-section role-${escapeHtml(g.id)}" data-role="${escapeHtml(g.id)}">
          <div class="team-group-h">${escapeHtml(g.label)} · ${rows.length}</div>
          <div class="team-people is-list">${rows.map((p) => teamPersonRowHtml(p)).join("")}</div>
        </section>`;
    })
    .join("");
  if (!blocks) return emptyStateHtml("No one here yet.", "Add person stays in the toolbar.");
  return `<div class="team-board team-table-wrap">
      <div class="team-table-head" aria-hidden="true">
        <span>Name</span><span>Seat</span><span>PIN</span><span>Payout</span>
      </div>
      ${blocks}
    </div>`;
}

function studioPeople() {
  // Team = studio crew. Client portal logins are edited under Studio · Clients.
  return (state.db.people || []).filter((p) => p && p.role !== "client");
}

function crewRoleLabel(role) {
  if (role === "designer") return "Motion design";
  if (role === "art_director") return "Art Director";
  if (role === "programmer") return "Programmer";
  if (role === "teamlead") return "Team Lead";
  return role || "";
}

function crewLeadSummary(pid) {
  const rows = crewRows().filter((r) => String(r.leadId || "") === String(pid));
  if (!rows.length) return "No crew yet.";
  return rows
    .map((r) => {
      const c = clientMeta(r.clientId);
      const d = clientDirections(c).find((x) => x.id === r.direction);
      const names = (r.members || []).map((id) => person(id)?.name || id).join(", ") || "no people yet";
      return `${c?.label || r.clientId} · ${d?.label || r.direction}: ${names}`;
    })
    .join(" · ");
}

const CREW_SEATS = [
  { id: "teamlead", label: "TL", role: "teamlead" },
  { id: "designer", label: "MD", role: "designer" },
  { id: "art_director", label: "AD", role: "art_director" },
  { id: "programmer", label: "DEV", role: "programmer" },
];

function crewSeatLabel(role) {
  return CREW_SEATS.find((s) => s.role === role || s.id === role)?.label || crewRoleLabel(role);
}

function crewDirectionChipsHtml(saved) {
  const leadId = String(saved.leadId || "");
  const members = (saved.members || []).map(String);
  const chips = [];
  if (leadId) {
    const p = person(leadId);
    chips.push(
      `<span class="crew-chip" data-crew-chip data-seat="teamlead" data-pid="${escapeHtml(leadId)}"><b>TL</b> ${escapeHtml(p?.name || leadId)} <button type="button" class="crew-chip-x" data-crew-remove="teamlead" aria-label="Remove">×</button></span>`
    );
  }
  for (const id of members) {
    const p = person(id);
    const seat = crewSeatLabel(p?.role || "");
    chips.push(
      `<span class="crew-chip" data-crew-chip data-seat="${escapeHtml(p?.role || "designer")}" data-pid="${escapeHtml(id)}"><b>${escapeHtml(seat)}</b> ${escapeHtml(p?.name || id)} <button type="button" class="crew-chip-x" data-crew-remove="${escapeHtml(id)}" aria-label="Remove">×</button></span>`
    );
  }
  if (!chips.length) {
    return `<div class="crew-empty crew-offered">No crew yet</div>`;
  }
  return `<div class="crew-chips crew-offered">${chips.join("")}</div>`;
}

function crewOfferedHtml(saved) {
  const leadId = String(saved.leadId || "");
  const members = (saved.members || []).map(String);
  const ids = [...(leadId ? [leadId] : []), ...members.filter((id) => id !== leadId)];
  if (!ids.length) return `<div class="crew-empty crew-offered">No crew yet</div>`;
  const people = ids
    .map((id) => {
      const p = person(id);
      const name = p ? displayName(p) : id;
      const rm = id === leadId ? "teamlead" : id;
      return `<span class="crew-chip" data-crew-chip data-pid="${escapeHtml(id)}">${p ? avatarHtml(p) : ""}<span>${escapeHtml(name)}</span><button type="button" class="crew-chip-x" data-crew-remove="${escapeHtml(rm)}" aria-label="Remove">×</button></span>`;
    })
    .join("");
  return `<div class="crew-chips crew-offered">${people}</div>`;
}

function crewDirectionCardHtml(cid, direction, saved) {
  return `<article class="crew-dir-card crew-line-row" data-crew-board data-cid="${escapeHtml(cid)}" data-dir="${escapeHtml(direction.id)}" data-lead="${escapeHtml(String(saved.leadId || ""))}" data-members="${escapeHtml((saved.members || []).map(String).join(","))}">
      <span class="crew-line-name">${escapeHtml(direction.label)}</span>
      ${crewOfferedHtml(saved)}
      <button type="button" class="btn crew-add-btn" data-crew-add>+ Add</button>
    </article>`;
}

function renderCrew() {
  if (!canOps()) {
    state.view = "board";
    render();
    return;
  }
  // All clients, one row per line. Add still opens the existing seat → person pop.
  const cards = liveClients()
    .map((client) => {
      const dirs = clientDirections(client);
      if (!dirs.length) return "";
      const rows = dirs
        .map((direction) => {
          const saved = crewRows().find((r) => r.clientId === client.id && r.direction === direction.id) || {};
          return crewDirectionCardHtml(client.id, direction, saved);
        })
        .join("");
      return `<section class="crew-client-group">
        <div class="hours-group-h">${escapeHtml(client.label)}</div>
        <div class="crew-table">
          <div class="crew-table-head" aria-hidden="true"><span>Line</span><span>Offered first in Who</span><span></span></div>
          ${rows}
        </div>
      </section>`;
    })
    .filter(Boolean)
    .join("");
  const keep = crewAddSession ? { ...crewAddSession } : null;
  $("board").innerHTML = settingsPageChrome({
    body: `<div class="team-shell crew-shell settings-reading">
      ${cards || `<p class="ios-empty">Add a client first.</p>`}
      <div class="crew-add-pop" id="crewAddPop" hidden>
        <div class="crew-add-panel" role="dialog" aria-modal="true" aria-label="Add to crew">
          <header class="crew-add-h">
            <button type="button" class="btn ghost" id="crewAddBack" hidden>←</button>
            <strong id="crewAddTitle">Seat</strong>
            <button type="button" class="btn ghost" id="crewAddClose" aria-label="Close">×</button>
          </header>
          <div class="crew-add-body" id="crewAddBody"></div>
        </div>
      </div>
    </div>`,
  });
  bindCabinetSectionTabs();
  bindCrewBoard();
  if (keep?.cid && keep?.dir) {
    openCrewAddPop(keep.cid, keep.dir);
    if (keep.seat) paintCrewAddPeople(keep.seat);
  }
}

let crewAddSession = null; // { cid, dir, seat }
let crewDirtyGen = 0; // bumps on every local crew edit; sync must not clobber
let crewSavePending = 0;
let crewSaveQueue = Promise.resolve();
let crewSaveTimer = 0;

function cloneCrewRows(rows = crewRows()) {
  return (rows || []).map((r) => ({
    clientId: String(r.clientId || ""),
    direction: String(r.direction || ""),
    leadId: String(r.leadId || ""),
    members: [...(r.members || [])].map(String).filter(Boolean),
  }));
}

function crewPopOpen() {
  const pop = $("crewAddPop");
  return Boolean(crewAddSession) || Boolean(pop && !pop.hidden);
}

/** True while local crew edits are not fully ack'd by the server. */
function crewGuardingLocal() {
  return crewDirtyGen > 0 || crewSavePending > 0 || crewPopOpen();
}

function patchLocalCrewRow(cid, dir, leadId, members) {
  if (!state.db) return null;
  if (!state.db.meta) state.db.meta = {};
  const next = {
    clientId: String(cid || ""),
    direction: String(dir || ""),
    leadId: String(leadId || ""),
    members: [...(members || [])].map(String).filter(Boolean),
  };
  const kept = cloneCrewRows().filter(
    (r) => !(r.clientId === next.clientId && r.direction === next.direction)
  );
  state.db.meta.crews = [...kept, next];
  if (next.leadId || next.members.length) state.db.meta.crewOn = true;
  // Mark dirty BEFORE any await/microtask so live-sync cannot restore removed people.
  crewDirtyGen += 1;
  return next;
}

function paintCrewCard(card, saved) {
  if (!card) return;
  const leadId = String(saved?.leadId || "");
  const members = [...(saved?.members || [])].map(String).filter(Boolean);
  const memKey = members.join(",");
  if (card.dataset.lead === leadId && card.dataset.members === memKey && card.querySelector(".crew-chips, .crew-empty")) {
    return;
  }
  card.dataset.lead = leadId;
  card.dataset.members = memKey;
  const host = card.querySelector(".crew-chips, .crew-empty, .crew-offered");
  const html = crewOfferedHtml({ leadId, members });
  if (host) host.outerHTML = html;
  else card.insertAdjacentHTML("beforeend", html);
}

function refreshCrewCardsFromState() {
  const root = $("board")?.querySelector(".crew-shell");
  if (!root || state.view !== "crew") return;
  for (const card of root.querySelectorAll("[data-crew-board]")) {
    const saved =
      crewRows().find(
        (r) =>
          String(r.clientId || "") === String(card.dataset.cid || "") &&
          String(r.direction || "") === String(card.dataset.dir || "")
      ) || {};
    paintCrewCard(card, saved);
  }
}

/** Live sync / applyState must not wipe in-flight crew edits. */
function preserveLocalCrewsOver(db) {
  if (!crewGuardingLocal() || !state.db?.meta) return;
  const localCrews = cloneCrewRows();
  const localOn = state.db.meta.crewOn;
  const localRev = Number(state.db.meta.rev || 0) || 0;
  if (db?.meta && typeof db.meta === "object") {
    db.meta.crews = localCrews;
    db.meta.crewOn = localOn;
    const remoteRev = Number(db.meta.rev || 0) || 0;
    if (localRev > remoteRev) db.meta.rev = localRev;
  }
}

function closeCrewAddPop() {
  const pop = $("crewAddPop");
  crewAddSession = null;
  if (!pop) return;
  pop.hidden = true;
  delete pop.dataset.cid;
  delete pop.dataset.dir;
  delete pop.dataset.seat;
}

function paintCrewAddSeats() {
  const body = $("crewAddBody");
  const title = $("crewAddTitle");
  const back = $("crewAddBack");
  const pop = $("crewAddPop");
  if (!body) return;
  if (pop) delete pop.dataset.seat;
  if (crewAddSession) crewAddSession.seat = null;
  if (title) title.textContent = "Seat";
  if (back) back.hidden = true;
  body.innerHTML = `<div class="crew-seat-grid">${CREW_SEATS.map(
    (s) => `<button type="button" class="crew-seat-btn" data-crew-seat="${escapeHtml(s.id)}">${escapeHtml(s.label)}</button>`
  ).join("")}</div>`;
}

function crewAddSelectedIds() {
  return [...($("crewAddBody")?.querySelectorAll("[data-crew-toggle].is-on") || [])]
    .map((btn) => btn.dataset.crewToggle)
    .filter(Boolean);
}

function refreshCrewAddApplyBtn() {
  const btn = $("crewAddApply");
  if (!btn) return;
  const n = crewAddSelectedIds().length;
  const seat = CREW_SEATS.find((s) => s.id === ($("crewAddPop")?.dataset.seat || crewAddSession?.seat));
  const multi = seat && seat.id !== "teamlead";
  btn.disabled = n < 1;
  btn.textContent = n < 1 ? "Add" : multi && n > 1 ? `Add · ${n}` : "Add";
}

function paintCrewAddPeople(seatId) {
  const body = $("crewAddBody");
  const title = $("crewAddTitle");
  const back = $("crewAddBack");
  const pop = $("crewAddPop");
  if (!body || !pop) return;
  const seat = CREW_SEATS.find((s) => s.id === seatId) || CREW_SEATS[0];
  pop.dataset.seat = seat.id;
  if (crewAddSession) crewAddSession.seat = seat.id;
  if (title) title.textContent = seat.label;
  if (back) back.hidden = false;
  const cid = pop.dataset.cid || crewAddSession?.cid || "";
  const dir = pop.dataset.dir || crewAddSession?.dir || "";
  const saved =
    crewRows().find((r) => String(r.clientId || "") === String(cid) && String(r.direction || "") === String(dir)) ||
    {};
  const leadId = String(saved.leadId || "");
  const members = (saved.members || []).map(String);
  const taken = new Set([leadId, ...members].filter(Boolean));
  const pool = (state.db?.people || []).filter((p) => {
    if (p.role !== seat.role) return false;
    if (seat.id === "teamlead") return true;
    return !taken.has(p.id);
  });
  const multi = seat.id !== "teamlead";
  body.innerHTML = pool.length
    ? `<div class="crew-people-pick" data-crew-multi="${multi ? "1" : "0"}">${pool
        .map((p) => {
          const on = seat.id === "teamlead" && p.id === leadId;
          return `<button type="button" class="crew-person-btn${on ? " is-on" : ""}" data-crew-toggle="${escapeHtml(p.id)}" aria-pressed="${on ? "true" : "false"}">${escapeHtml(p.name || p.id)}</button>`;
        })
        .join("")}</div>
        <div class="crew-add-foot">
          <button type="button" class="btn primary" id="crewAddApply" data-crew-apply disabled>Add</button>
        </div>`
    : `<p class="crew-empty">No free ${escapeHtml(seat.label)} in Team.</p>`;
  refreshCrewAddApplyBtn();
}

function openCrewAddPop(cid, dir) {
  const pop = $("crewAddPop");
  if (!pop) return;
  crewAddSession = { cid: String(cid || ""), dir: String(dir || ""), seat: null };
  pop.dataset.cid = crewAddSession.cid;
  pop.dataset.dir = crewAddSession.dir;
  delete pop.dataset.seat;
  pop.hidden = false;
  paintCrewAddSeats();
}

function toggleCrewPerson(btn) {
  const multi = $("crewAddBody")?.querySelector(".crew-people-pick")?.dataset.crewMulti === "1";
  if (!btn) return;
  if (!multi) {
    $("crewAddBody")?.querySelectorAll("[data-crew-toggle].is-on").forEach((el) => {
      if (el !== btn) {
        el.classList.remove("is-on");
        el.setAttribute("aria-pressed", "false");
      }
    });
  }
  const on = !btn.classList.contains("is-on");
  btn.classList.toggle("is-on", on);
  btn.setAttribute("aria-pressed", on ? "true" : "false");
  refreshCrewAddApplyBtn();
}

function applyCrewPicks() {
  const pop = $("crewAddPop");
  if (!pop || pop.dataset.crewApplying === "1") return;
  const cid = pop.dataset.cid || crewAddSession?.cid;
  const dir = pop.dataset.dir || crewAddSession?.dir;
  const seat = pop.dataset.seat || crewAddSession?.seat;
  const ids = crewAddSelectedIds();
  if (!cid || !dir || !seat || !ids.length) return;
  pop.dataset.crewApplying = "1";
  try {
    const saved =
      crewRows().find((r) => String(r.clientId || "") === String(cid) && String(r.direction || "") === String(dir)) ||
      {};
    let leadId = String(saved.leadId || "");
    let members = (saved.members || []).map(String);
    if (seat === "teamlead") leadId = ids[0] || "";
    else {
      for (const id of ids) {
        if (!members.includes(id)) members = [...members, id];
      }
    }
    const next = patchLocalCrewRow(cid, dir, leadId, members);
    const card = $("board")?.querySelector(
      `[data-crew-board][data-cid="${CSS.escape(cid)}"][data-dir="${CSS.escape(dir)}"]`
    );
    paintCrewCard(card, next);
    paintCrewAddSeats();
    queueCrewSave({ quiet: true });
  } finally {
    delete pop.dataset.crewApplying;
  }
}

function removeCrewChip(card, removeKey) {
  if (!card) return;
  const cid = card.dataset.cid;
  const dir = card.dataset.dir;
  // Prefer live meta.crews — dataset can lag behind a prior optimistic edit.
  const saved = crewRows().find(
    (r) => String(r.clientId || "") === String(cid) && String(r.direction || "") === String(dir)
  );
  let leadId = saved ? String(saved.leadId || "") : String(card.dataset.lead || "");
  let members = saved
    ? [...(saved.members || [])].map(String).filter(Boolean)
    : String(card.dataset.members || "")
        .split(",")
        .map((s) => s.trim())
        .filter(Boolean);
  if (removeKey === "teamlead") leadId = "";
  else members = members.filter((id) => id !== removeKey);
  const next = patchLocalCrewRow(cid, dir, leadId, members);
  paintCrewCard(card, next);
  queueCrewSave({ quiet: true });
}

function bindCrewBoard() {
  const root = $("board")?.querySelector(".crew-shell");
  if (!root || root.dataset.bound) return;
  root.dataset.bound = "1";
  root.addEventListener("click", (e) => {
    const add = e.target.closest("[data-crew-add]");
    if (add) {
      e.preventDefault();
      e.stopPropagation();
      const card = add.closest("[data-crew-board]");
      if (!card) return;
      openCrewAddPop(card.dataset.cid, card.dataset.dir);
      return;
    }
    const rm = e.target.closest("[data-crew-remove]");
    if (rm) {
      e.preventDefault();
      e.stopPropagation();
      removeCrewChip(rm.closest("[data-crew-board]"), rm.dataset.crewRemove);
      return;
    }
    const pop = $("crewAddPop");
    if (pop && !pop.hidden) {
      if (e.target === pop || e.target.id === "crewAddClose") {
        closeCrewAddPop();
        return;
      }
      if (e.target.closest(".crew-add-panel")) {
        e.stopPropagation();
        if (e.target.id === "crewAddBack" || e.target.closest("#crewAddBack")) {
          paintCrewAddSeats();
          return;
        }
        const seat = e.target.closest("[data-crew-seat]");
        if (seat) {
          paintCrewAddPeople(seat.dataset.crewSeat);
          return;
        }
        const toggle = e.target.closest("[data-crew-toggle]");
        if (toggle) {
          toggleCrewPerson(toggle);
          return;
        }
        if (e.target.closest("[data-crew-apply]") || e.target.id === "crewAddApply") {
          applyCrewPicks();
        }
      }
    }
  });
}

function queueCrewSave(opts = {}) {
  clearTimeout(crewSaveTimer);
  // Coalesce rapid chip removes / multi-adds into one write.
  crewSaveTimer = setTimeout(() => {
    saveCrew(opts).catch(() => toast("Could not save crew"));
  }, 140);
}

function saveCrew(opts = {}) {
  const run = () => saveCrewNow(opts);
  crewSaveQueue = crewSaveQueue.then(run, run);
  return crewSaveQueue;
}

async function saveCrewNow(opts = {}) {
  if (!canOps()) return;
  const quiet = Boolean(opts.quiet);
  const genAtStart = crewDirtyGen;
  const rows = cloneCrewRows();
  crewSavePending++;
  try {
    const out = await api("/api/crew", { rows });
    if (out.error || !out.state) {
      toast(out.error || "Could not save crew");
      return;
    }
    // Snapshot any edits that landed while the request was in flight.
    const newerLocal = crewDirtyGen !== genAtStart ? cloneCrewRows() : null;
    const newerOn = newerLocal ? state.db?.meta?.crewOn : null;
    const serverCrews = cloneCrewRows(out.state?.meta?.crews || out.crews || []);
    applyState(out.state, { render: false });
    if (newerLocal && state.db?.meta) {
      state.db.meta.crews = newerLocal;
      if (newerOn != null) state.db.meta.crewOn = newerOn;
      // Flush the newer local rows — do not clear dirty yet.
      queueCrewSave({ quiet: true });
    } else if (state.db?.meta) {
      // This ack matches the edit we sent — take server crews and release the guard.
      state.db.meta.crews = serverCrews;
      crewDirtyGen = 0;
      if (state.view === "crew") refreshCrewCardsFromState();
    }
    if (!quiet && !crewPopOpen() && !newerLocal) {
      toast(out.crewOn ? "Crew saved" : "Crew saved · Team Lead visibility stays as it was");
      render();
    }
  } finally {
    crewSavePending = Math.max(0, crewSavePending - 1);
  }
}

function renderTeam() {
  if (!isFinance()) {
    state.view = "board";
    render();
    return;
  }
  // FIX2 §6: no Role filter — groups do that job. Add person keeps a compact seat pick.
  const people = [...studioPeople()];
  state.teamGroupFilter = "all";
  const body = `
      <div class="team-shell settings-reading">
        ${teamListHtml(people)}
      </div>
      `;
  $("board").innerHTML = settingsPageChrome({
    body,
    actions: `<select class="settings-select team-add-seat" id="addJob" aria-label="Seat for new person">${TEAM_JOBS.map((j) => `<option value="${j.id}">${j.label}</option>`).join("")}</select>
        <button class="btn primary" type="button" id="addPerson">+ Add person</button>`,
  });
  bindCabinetSectionTabs();
  $("board").querySelectorAll("[data-open-person]").forEach((btn) => {
    btn.addEventListener("click", () => openPersonCard(btn.dataset.openPerson));
  });
  $("addPerson").onclick = async () => {
    const job = $("addJob")?.value || "designer";
    const out = await api("/api/people/add", { role: me().role, job });
    if (out.error || !out.state) {
      toast(out.error || "Could not add");
      return;
    }
    applyState(out.state);
    const added = (out.person && out.person.id) || (out.state.people || []).slice().reverse().find((p) => p.role === job)?.id;
    if (added) openPersonCard(added);
  };
  const openId = String(state.teamOpenId || "").trim();
  state.teamOpenId = "";
  if (openId) openPersonCard(openId);
}

function assignedTo(id) {
  return (state.db.tasks || []).filter((t) => t.assigneeId === id);
}

function openDeletePerson(id) {
  const p = person(id);
  if (!p) return;
  if (id === me().id) {
    toast("You cannot delete the person you are logged in as");
    return;
  }
  if (p.role === "client") {
    toast("Client logins are in Cabinet · Client — not Team");
    return;
  }
  const held = assignedTo(id);
  $("delTitle").textContent = `Delete ${displayName(p)}?`;
  $("delProjects").innerHTML = held.length
    ? held.map((t) => `<li>${escapeHtml(t.name)}</li>`).join("")
    : "";
  $("delProjects").hidden = !held.length;
  const wrap = $("delMoveWrap");
  wrap.hidden = !held.length;
  if (held.length) {
    $("delIntro").textContent = `${held.length} project${held.length === 1 ? "" : "s"} — choose who takes them.`;
    const others = state.db.people
      .filter((x) => x.id !== id && x.role !== "client")
      .sort((a, b) => {
        const ra = a.role === p.role ? 0 : 1;
        const rb = b.role === p.role ? 0 : 1;
        if (ra !== rb) return ra - rb;
        return String(displayName(a)).localeCompare(String(displayName(b)));
      });
    $("delMove").innerHTML =
      `<option value="" disabled selected>Choose…</option>` +
      `<option value="__none__">Leave unassigned</option>` +
      others
        .map((x) => `<option value="${x.id}"${personOptionAttrs(x)}>${escapeHtml(displayName(x))} · ${jobMeta(x).code} ${escapeHtml(jobMeta(x).title)}</option>`)
        .join("");
    $("delConfirm").disabled = true;
  } else {
    $("delIntro").textContent = "";
    $("delConfirm").disabled = false;
  }
  $("delModal").dataset.id = id;
  $("delModal").classList.add("show");
}

async function confirmDeletePerson() {
  const id = $("delModal").dataset.id;
  const p = person(id);
  if (!p) return;
  const held = assignedTo(id);
  let reassignTo;
  if (held.length) {
    const raw = $("delMove").value;
    if (!raw) {
      toast("Choose where the projects go");
      return;
    }
    reassignTo = raw === "__none__" ? "" : raw;
  }
  const payload = { id, role: me().role, actorId: me().id };
  if (held.length) payload.reassignTo = reassignTo;
  const out = await api("/api/people/delete", payload);
  if (out.error || !out.state) {
    toast(out.error || "Could not delete");
    return;
  }
  delete state.teamDrafts[id];
  delete state.teamPins[id];
  if (state.designerFilter === id) state.designerFilter = null;
  $("delModal").classList.remove("show");
  applyState(out.state);
  const moved = held.length ? (reassignTo ? ` · ${held.length} moved` : ` · ${held.length} unassigned`) : "";
  toast(`Deleted ${displayName(p)}${moved}`);
}

function liveAssigneeId(t) {
  return $("stPerson") ? $("stPerson").value : t.assigneeId || "";
}
function helpPersonOptions(t, selectedId, assigneeId, fromTask) {
  const who = assigneeId !== undefined ? assigneeId : liveAssigneeId(t) || t.assigneeId || "";
  const fromDom = fromTask
    ? []
    : [
        ...($("helpRows")?.querySelectorAll(".help-person") || []),
        ...($("drawer")?.querySelectorAll(".playtika-crew .help-person") || []),
      ].map((el) => el.value);
  const source = fromDom.length ? fromDom : helpEntries(t).map((row) => row.id);
  const taken = new Set(source.filter((id) => id && id !== selectedId));
  if (who) taken.add(who);
  const entries = assignEntries(designers(), t, [selectedId]).filter(
    ({ person: p }) => p.id !== who && (p.id === selectedId || !taken.has(p.id))
  );
  return assignOptionsHtml(entries, selectedId === who ? "" : selectedId);
}
function playableRoleOptions(list, selected, taken, kind, t) {
  const skip = new Set([...(taken || [])].filter((id) => id && id !== selected));
  const label = kind === "dev" ? "pick DEV" : "pick AD";
  const entries = assignEntries(list, t, [selected]).filter(
    ({ person: p }) => p.id === selected || !skip.has(p.id)
  );
  return assignOptionsHtml(entries, selected, `— ${label}`);
}
function quoteOnDrive(t) {
  if (hrefOf(t?.quoteUrl || "")) return true;
  const st = String(t?.quoteStatus || "").trim().toLowerCase();
  return st === "sent" || st === "quoted" || st === "quote";
}
function moneyStatusOf(t) {
  if (!isSlotomania(t)) return "";
  const invoiced = String(t.invoiceStatus || "").toLowerCase();
  if (invoiced === "paid") return "paid";
  if (invoiced === "invoiced") return "invoiced";
  if (String(t.poNumber || "").trim()) return "has_po";
  // Drive quote folder (or quote hours) → Quoted before Invoiced.
  const quoted = Number(t.quoteHours) > 0 || quoteOnDrive(t) || String(t.quoteStatus || "").trim();
  if (quoted && !hoursApprovedOf(t)) return "quoted";
  if (quoted) return "waiting_po";
  return "no_quote";
}
function moneyLabelOf(t) {
  const key = moneyStatusOf(t);
  if (key === "has_po") return String(t.poNumber || "").trim() || "PO in";
  return {
    no_quote: "No quote",
    quoted: "Quoted",
    quote_pending: "Quoted",
    waiting_po: "Waiting PO",
    invoiced: "Invoiced",
    paid: "Paid",
  }[key] || "";
}
function moneyChipHtml(t) {
  if (!canOps()) return "";
  if (!isSlotomania(t) || isClient() || isHoursPage()) return "";
  const key = moneyStatusOf(t);
  const label = moneyLabelOf(t);
  if (!key || !label) return "";
  return `<span class="money-chip ${escapeHtml(key)}">${escapeHtml(label)}</span>`;
}
function slotomaniaMoneyHtml(t) {
  if (!isSlotomania(t) || !isFinance()) return "";
  const boardHours = Number(t.hours) || 0;
  const hours = Number(t.quoteHours) || 0;
  const amount = Number(t.quoteAmount) || hours * 40;
  const po = escapeHtml(t.poNumber || "");
  const approved = hoursApprovedOf(t);
  const status = moneyLabelOf(t);
  const invUrl = hrefOf(t.invoiceUrl || "");
  const quoteUrl = hrefOf(t.quoteUrl || "");
  const invMeta = [
    t.invoiceNumber ? `№ ${t.invoiceNumber}` : "",
    t.invoiceDate || "",
    t.invoiceAmount != null && t.invoiceAmount !== "" ? `$${Number(t.invoiceAmount)}` : "",
  ]
    .filter(Boolean)
    .join(" · ");
  const links = [
    quoteUrl ? `<a class="linkish" href="${escapeHtml(quoteUrl)}" target="_blank" rel="noreferrer">Quote PDF</a>` : "",
    invUrl ? `<a class="linkish" href="${escapeHtml(invUrl)}" target="_blank" rel="noreferrer">Invoice PDF</a>` : "",
  ]
    .filter(Boolean)
    .join(" · ");
  const amountHint = hours
    ? `quoted ${hours} h × $40 = $${amount}`
    : boardHours
      ? `board ${boardHours} h`
      : "";
  const moneyLine = [status, amountHint, invMeta].filter(Boolean).join(" · ");
  return `<section class="sl-money">
      <h3>Slotomania money</h3>
      ${moneyLine ? `<p class="status-hint">${escapeHtml(moneyLine)}</p>` : ""}
      ${links ? `<p class="status-hint">${links}</p>` : ""}
      <div class="field">
        <label for="stQuoteHours">Quote hours</label>
        <input id="stQuoteHours" type="text" inputmode="decimal" data-unit="h" placeholder="${boardHours || "0"}" value="${hoursFieldValue(hours)}" />
      </div>
      <label class="sl-approve">
        <input id="stHoursApproved" type="checkbox" ${approved ? "checked" : ""} />
        <span>Approve hours → Due for crew pay</span>
      </label>
      <div class="field">
        <label for="stPoNumber">PO</label>
        <input id="stPoNumber" type="text" spellcheck="false" placeholder="PO12020151" value="${po}" />
      </div>
    </section>`;
}
function playableOwnerHtml(id, empty) {
  return id && person(id) ? personCell(id) : `<span class="play-seat-empty">${empty}</span>`;
}
function playableSplitRowHtml(kind, row, taken, t) {
  const list = kind === "dev" ? programmers() : artDirectors();
  return `<div class="play-seat-row play-split-row" data-kind="${kind}">
      <select class="play-split-person" data-field="split-person">${playableRoleOptions(list, row.id, taken, kind, t)}</select>
      <input class="play-split-hours" data-field="split-hours" type="text" inputmode="decimal" data-unit="h" data-stepper value="${hoursFieldValue(row.hours)}" />
      <button type="button" class="btn ghost help-del" data-tip="Remove">×</button>
    </div>`;
}
function takePlayableOwner(ownerId, ownerHours, splits, extraIds) {
  const id = String(ownerId || "").trim();
  const hours = roundHours(ownerHours);
  const rest = Array.isArray(splits) ? splits.filter((row) => row && row.id) : [];
  if (id) return { ownerId: id, ownerHours: hours, splits: rest.filter((row) => row.id !== id) };
  const first = rest[0] || (extraIds?.[0] ? { id: extraIds[0], hours: 0 } : null);
  if (!first?.id) return { ownerId: "", ownerHours: hours, splits: rest };
  return {
    ownerId: first.id,
    ownerHours: hours || first.hours,
    splits: rest.filter((row) => row.id !== first.id),
  };
}
function readPlayableSplitIds(kind) {
  const box = kind === "dev" ? $("devSplitRows") : $("adSplitRows");
  const ids = [];
  const seen = new Set();
  box?.querySelectorAll(".play-split-person").forEach((sel) => {
    const id = sel.value || "";
    if (!id || seen.has(id)) return;
    seen.add(id);
    ids.push(id);
  });
  return ids;
}
function playableSeatHtml(kind, t, editable) {
  if (kind === "md") {
    const ownerId = String(t.motionId || "");
    const hours = roundHours(t.motionHours);
    if (!editable && !ownerId) return "";
    const title = "MD";
    const empty = "No MD";
    const roster = motionDesigners();
    const ownerPick = canAssignPlayable()
      ? `<select id="stMotion" class="play-owner-pick" aria-label="${title}">
          ${assignOptionsHtml(assignEntries(roster, t, [ownerId]), ownerId, `— ${title}`)}
        </select>`
      : `<div class="play-seat-who">${playableOwnerHtml(ownerId, empty)}</div>`;
    const ownerRow = editable
      ? `<div class="play-seat-row is-owner">
           ${ownerPick}
           <input id="stMotionHours" type="text" inputmode="decimal" data-unit="h" data-stepper value="${ownerId ? hoursFieldValue(hours) : ""}" aria-label="${title} hours" />
         </div>`
      : `<div class="play-seat-row is-owner">
           <div class="play-seat-who">${playableOwnerHtml(ownerId, empty)}</div>
           <span class="help-h">${ownerId ? `${fmtHour(hours)} h` : "—"}</span>
         </div>`;
    return `<div class="play-seat play-seat-md" data-pool="${String(hours)}">
        <div class="play-seat-head">
          <span class="job-badge job-md">${title}</span>
        </div>
        ${ownerRow}
      </div>`;
  }
  const isAd = kind === "ad";
  const ownerId = isAd ? playableAdId(t) : String(t.programmerId || "");
  const hours = isAd ? roundHours(t.assigneeHours) : roundHours(t.programmerHours);
  const splits = isAd ? playableAdSplits(t) : playableDevSplits(t);
  if (!editable && !ownerId && !splits.length) return "";
  const taken = [ownerId, ...splits.map((row) => row.id)];
  const given = splits.reduce((s, row) => s + row.hours, 0);
  const pool = roundHours(hours + given);
  const title = isAd ? "AD" : "DEV";
  const empty = isAd ? "No AD" : "No DEV";
  const hoursId = isAd ? "stAdHours" : "stProgHours";
  const rowsId = isAd ? "adSplitRows" : "devSplitRows";
  const addId = isAd ? "adSplitAdd" : "devSplitAdd";
  const sumId = isAd ? "playAdTotal" : "playDevTotal";
  const roster = isAd ? artDirectors() : programmers();
  const ownerPick = canAssignPlayable()
    ? `<select id="${isAd ? "stPerson" : "stProgrammer"}" class="play-owner-pick" aria-label="${title}">
        ${assignOptionsHtml(assignEntries(roster, t, [ownerId]), ownerId, `— ${title}`)}
      </select>`
    : `<div class="play-seat-who">${playableOwnerHtml(ownerId, empty)}</div>`;
  const ownerRow = editable
    ? `<div class="play-seat-row is-owner">
         ${ownerPick}
         <input id="${hoursId}" type="text" inputmode="decimal" data-unit="h" data-stepper value="${ownerId || splits.length ? hoursFieldValue(hours) : ""}" aria-label="${title} hours" />
       </div>`
    : `<div class="play-seat-row is-owner">
         <div class="play-seat-who">${playableOwnerHtml(ownerId, empty)}</div>
         <span class="help-h">${ownerId ? `${fmtHour(hours)} h` : "—"}</span>
       </div>`;
  const splitEdit = editable && canEditPlayableCrew();
  const splitRows = splits
    .map((row) =>
      splitEdit
        ? playableSplitRowHtml(kind, row, taken, t)
        : `<div class="play-seat-row"><span>${personCell(row.id)}</span><span class="help-h">${fmtHour(row.hours)} h</span></div>`
    )
    .join("");
  const add = splitEdit ? `<button type="button" class="play-seat-add" id="${addId}">Add ${title}</button>` : "";
  return `<div class="play-seat play-seat-${kind}" data-pool="${String(pool)}">
      <div class="play-seat-head">
        <span class="job-badge job-${kind}">${title}</span>
        <b class="play-seat-sum" id="${sumId}" ${splits.length ? "" : "hidden"}>${fmtHour(pool)} h</b>
      </div>
      ${ownerRow}
      <div id="${rowsId}">${splitRows}</div>
      ${add}
    </div>`;
}
function playableHoursHtml(t, editable) {
  const crew = playableCrewTotal(t);
  const buffer = playableStudioBuffer(t);
  const billed = roundHours(crew + buffer);
  const mine = onMyPlayable(t);
  const adId = playableAdId(t);
  const ads = playableAdSplits(t);
  const devs = playableDevSplits(t);
  const adHours = editable;
  const devHours = editable;
  if (!editable && !adId && !t.programmerId && !t.motionId && !ads.length && !devs.length) return "";
  if (!editable && isPerformer() && !mine) return "";
  const you =
    !editable && mine && hoursForPerson(t, me().id)
      ? `<span class="play-crew-you">you ${hoursForPerson(t, me().id)}h</span>`
      : "";
  const financeStrip = isFinance()
    ? `<section class="help-split play-finance">
      <label>Studio</label>
      <div class="ops-item"><label>Studio buffer</label>
        <input id="stStudioBuffer" type="text" inputmode="decimal" data-unit="h" value="${hoursFieldValue(buffer)}" /></div>
      <div class="help-owner"><span>Billed</span><b id="playBilled">${billed}h</b></div>
    </section>`
    : "";
  return `<section class="help-split play-crew">
      <label>Who · hours</label>
      ${playableSeatHtml("ad", t, adHours)}
      ${playableSeatHtml("dev", t, devHours)}
      ${playableSeatHtml("md", t, editable)}
      <div class="play-crew-foot"><span>Crew ${you}</span><b id="playCrew">${crew}h</b></div>
    </section>${financeStrip}`;
}
function readPlayableSplits(kind, ownerId) {
  const box = kind === "dev" ? $("devSplitRows") : $("adSplitRows");
  const rows = [];
  const seen = new Set();
  box?.querySelectorAll(".play-split-row").forEach((row) => {
    const id = row.querySelector(".play-split-person")?.value || "";
    const hours = roundHours(String(row.querySelector(".play-split-hours")?.value || "").replace(",", "."));
    if (!id || id === ownerId || hours <= 0 || seen.has(id)) return;
    seen.add(id);
    rows.push({ id, hours });
  });
  return rows;
}
function playableOwnerHoursEl(kind) {
  return kind === "dev" ? $("stProgHours") : $("stAdHours");
}
function playableSeatBox(kind) {
  return document.querySelector(`.play-seat-${kind}`);
}
function readPlayableOwnerHours(kind) {
  return roundHours(String(playableOwnerHoursEl(kind)?.value || "").replace(",", "."));
}
function playableSplitGiven(kind, ownerId) {
  return roundHours(readPlayableSplits(kind, ownerId).reduce((s, row) => s + row.hours, 0));
}
function readPlayableSeatPool(kind, ownerId) {
  const raw = playableSeatBox(kind)?.dataset.pool;
  // dataset.pool "0" is a real pool — do not treat falsy 0 as unset.
  if (raw != null && String(raw).trim() !== "") return roundHours(raw);
  return roundHours(readPlayableOwnerHours(kind) + playableSplitGiven(kind, ownerId));
}
function writePlayableSeatPool(kind, pool) {
  const box = playableSeatBox(kind);
  if (box) box.dataset.pool = String(roundHours(pool));
}
function playableSeatLive(kind, ownerId) {
  const given = playableSplitGiven(kind, ownerId);
  const pool = readPlayableSeatPool(kind, ownerId);
  const rest = roundHours(pool - given);
  return { pool, given, rest, owner: readPlayableOwnerHours(kind) };
}
function applyPlayablePoolToOwner(kind) {
  const ownerId = kind === "dev" ? $("stProgrammer")?.value || "" : $("stPerson")?.value || "";
  const el = playableOwnerHoursEl(kind);
  const box = playableSeatBox(kind);
  if (!el || !box) return;
  const given = playableSplitGiven(kind, ownerId);
  const raw = box.dataset.pool;
  let pool =
    raw != null && String(raw).trim() !== ""
      ? roundHours(raw)
      : roundHours(readPlayableOwnerHours(kind) + given);
  box.dataset.pool = String(pool);
  const rest = roundHours(pool - given);
  el.value = ownerId || given || pool ? String(Math.max(0, rest)) : "";
  el.classList.toggle("is-over", given > pool + 0.001);
}
function updatePlayablePoolFromOwner(kind) {
  const ownerId = kind === "dev" ? $("stProgrammer")?.value || "" : $("stPerson")?.value || "";
  writePlayableSeatPool(kind, readPlayableOwnerHours(kind) + playableSplitGiven(kind, ownerId));
}
function readPlayableCrewFromCard() {
  const ad = playableSeatLive("ad", $("stPerson")?.value || "");
  const dev = playableSeatLive("dev", $("stProgrammer")?.value || "");
  return roundHours(ad.pool + dev.pool);
}
function refreshPlayableCrew(t) {
  const ad = playableSeatLive("ad", $("stPerson")?.value || "");
  const dev = playableSeatLive("dev", $("stProgrammer")?.value || "");
  const crew = roundHours(ad.pool + dev.pool);
  if ($("playAdTotal")) {
    $("playAdTotal").textContent = `${ad.pool}h`;
    $("playAdTotal").hidden = !$("adSplitRows")?.querySelector(".play-split-row");
  }
  if ($("playDevTotal")) {
    $("playDevTotal").textContent = `${dev.pool}h`;
    $("playDevTotal").hidden = !$("devSplitRows")?.querySelector(".play-split-row");
  }
  $("stAdHours")?.classList.toggle("is-over", ad.given > ad.pool + 0.001);
  $("stProgHours")?.classList.toggle("is-over", dev.given > dev.pool + 0.001);
  const motionLive = $("stMotionHours")
    ? roundHours(String($("stMotionHours").value || "").replace(",", "."))
    : roundHours(t?.motionHours);
  const live = roundHours(crew + motionLive);
  if ($("playCrew")) $("playCrew").textContent = `${live}h`;
  const billedEl = $("playBilled");
  if (billedEl) {
    const buf = Math.max(0, $("stStudioBuffer") ? parseShifts($("stStudioBuffer").value) ?? 0 : playableStudioBuffer(t));
    billedEl.textContent = `${roundHours(live + buf)}h`;
  }
}
function refreshPlayableSplitSelects(t) {
  const adTaken = [$("stPerson")?.value, ...readPlayableSplits("ad", $("stPerson")?.value).map((row) => row.id)];
  const devTaken = [
    $("stProgrammer")?.value,
    ...readPlayableSplits("dev", $("stProgrammer")?.value).map((row) => row.id),
  ];
  $("adSplitRows")?.querySelectorAll(".play-split-row").forEach((row) => {
    const sel = row.querySelector(".play-split-person");
    const keep = sel?.value || "";
    if (!sel) return;
    sel.innerHTML = playableRoleOptions(artDirectors(), keep, adTaken, "ad", t);
    if (keep && [...sel.options].some((o) => o.value === keep && !o.disabled)) sel.value = keep;
    else if (keep && [...sel.options].some((o) => o.value === keep)) sel.value = keep;
    else if (keep && keep === $("stPerson")?.value) row.remove();
    else sel.value = keep || "";
  });
  $("devSplitRows")?.querySelectorAll(".play-split-row").forEach((row) => {
    const sel = row.querySelector(".play-split-person");
    const keep = sel?.value || "";
    if (!sel) return;
    sel.innerHTML = playableRoleOptions(programmers(), keep, devTaken, "dev", t);
    if (keep && [...sel.options].some((o) => o.value === keep && !o.disabled)) sel.value = keep;
    else if (keep && [...sel.options].some((o) => o.value === keep)) sel.value = keep;
    else if (keep && keep === $("stProgrammer")?.value) row.remove();
    else sel.value = keep || "";
  });
}
function bindPlayableCrew(t) {
  if (!canEditPlayableCrew()) return;
  const box = $("drawer")?.querySelector(".play-crew");
  if (!box) return;
  const paint = (e) => {
    const fromOwner = e?.target && (e.target.id === "stAdHours" || e.target.id === "stProgHours" || e.target.id === "stMotionHours");
    if (fromOwner) {
      updatePlayablePoolFromOwner("ad");
      updatePlayablePoolFromOwner("dev");
    } else {
      applyPlayablePoolToOwner("ad");
      applyPlayablePoolToOwner("dev");
    }
    refreshPlayableSplitSelects(t);
    refreshPlayableCrew(t);
    $("drawer")?.dispatchEvent(new Event("input", { bubbles: true }));
  };
  box.addEventListener("input", paint);
  box.addEventListener("change", paint);
  $("stStudioBuffer")?.addEventListener("input", paint);
  const keepOutgoing = (sel, rowsId, kind, prevId, prevHours) => {
    const next = sel?.value || "";
    const started = playableStatusKey(t) !== "new";
    if (!started || !prevId || !next || next === prevId) return;
    const taken = new Set([next, ...readPlayableSplits(kind, next).map((row) => row.id)]);
    if (taken.has(prevId)) return;
    $(rowsId)?.insertAdjacentHTML(
      "beforeend",
      playableSplitRowHtml(kind, { id: prevId, hours: prevHours || 0.5 }, [...taken, prevId], t)
    );
  };
  $("stPerson")?.addEventListener("change", () => {
    keepOutgoing($("stPerson"), "adSplitRows", "ad", playableAdId(t), roundHours(t.assigneeHours) || 0.5);
    paint();
  });
  $("stProgrammer")?.addEventListener("change", () => {
    keepOutgoing(
      $("stProgrammer"),
      "devSplitRows",
      "dev",
      t.programmerId,
      roundHours(t.programmerHours) || 0.5
    );
    paint();
  });
  $("stMotion")?.addEventListener("change", paint);
  const addSplit = (kind) => {
    const ownerSel = kind === "dev" ? $("stProgrammer") : $("stPerson");
    const rowsId = kind === "dev" ? "devSplitRows" : "adSplitRows";
    const title = kind === "dev" ? "DEV" : "AD";
    const list = kind === "dev" ? programmers() : artDirectors();
    if (!ownerSel?.value) {
      toast(`Assign ${title} first, then split onto another ${title}`);
      return;
    }
    applyPlayablePoolToOwner(kind);
    const seat = playableSeatLive(kind, ownerSel.value);
    if (seat.pool <= 0) {
      toast(`Set ${title} hours first, then split onto another ${title}`);
      return;
    }
    if (seat.rest <= 0) {
      toast(`No ${title} hours left to split — raise the seat hours or lower an existing row`);
      return;
    }
    const box = $(rowsId);
    const blank = [...(box?.querySelectorAll(".play-split-person") || [])].some((sel) => !sel.value);
    if (blank) {
      toast(`Pick the ${title} on the empty row first`);
      return;
    }
    const taken = new Set([ownerSel.value, ...readPlayableSplits(kind, ownerSel.value).map((row) => row.id)]);
    const pool = activeAssignPeople(list, t);
    const next = pool.find((p) => !taken.has(p.id));
    if (!next) {
      toast(
        pool.length
          ? `Only ${person(ownerSel.value)?.name || title} is on this board's crew as ${title}.`
          : `No ${title} on this board's crew yet. Add them in Crew.`
      );
      return;
    }
    const slice = Math.min(0.5, seat.rest);
    box?.insertAdjacentHTML(
      "beforeend",
      playableSplitRowHtml(kind, { id: next?.id || "", hours: next ? slice : "" }, [...taken, next?.id], t)
    );
    paint();
  };
  $("adSplitAdd")?.addEventListener("click", () => addSplit("ad"));
  $("devSplitAdd")?.addEventListener("click", () => addSplit("dev"));
  box.addEventListener("click", (e) => {
    const btn = e.target.closest(".help-del");
    if (!btn) return;
    btn.closest(".play-split-row")?.remove();
    paint();
  });
}
function helpSplitHtml(t, editable) {
  const help = helpEntries(t);
  const ownerH = hoursOwned(t);
  const ownerName = person(t.assigneeId)?.name || "Unassigned";
  if (!editable && !help.length) return "";
  const rows = help
    .map(
      (row) => `
      <div class="help-row">
        ${
          editable
            ? `<select class="help-person">${helpPersonOptions(t, row.id, t.assigneeId, true)}</select>
               <input class="help-hours" type="text" inputmode="decimal" data-unit="h" data-stepper value="${hoursFieldValue(row.hours)}" />
               <button type="button" class="btn ghost help-del" data-tip="Remove">×</button>`
            : `<span>${personCell(row.id)}</span><span class="help-h">${fmtHour(row.hours)} h</span>`
        }
      </div>`
    )
    .join("");
  return `<section class="help-split">
      <label>Hours split</label>
      <div class="help-owner"><span>${escapeHtml(ownerName)}</span><b id="helpRemainder">${ownerH}h</b></div>
      <div id="helpRows">${rows}</div>
      ${
        editable
          ? `<button type="button" class="btn ghost" id="helpAdd">Add help hours</button>`
          : ""
      }
    </section>`;
}
function playtikaLeadOptions(t, selectedId) {
  const selected = selectedId || "";
  return assignOptionsHtml(assignEntries(designers(), t, [selected]), selected, "— unassigned");
}
function playtikaLengthRowHtml(row, editable) {
  const sec = row?.sec != null ? row.sec : "";
  const hours = row?.hours != null && row.hours !== "" ? row.hours : "";
  if (!editable) {
    return `<div class="play-seat-row length-row is-ro">
        <span class="length-sec-label">${escapeHtml(String(sec))}s</span>
        <span class="help-h">${roundHours(hours)}h</span>
      </div>`;
  }
  return `<div class="help-row play-seat-row length-row">
      <input class="length-sec" type="text" inputmode="numeric" spellcheck="false" placeholder="30" value="${escapeHtml(String(sec))}" aria-label="Length seconds" />
      <span class="length-unit">s</span>
      <input class="length-hours" type="text" inputmode="decimal" data-unit="h" value="${hoursFieldValue(hours)}" aria-label="Hours for length" />
      <button type="button" class="btn ghost help-del length-del" data-tip="Remove">×</button>
    </div>`;
}
function readLengthRowsFrom(box) {
  const out = [];
  const seen = new Set();
  box?.querySelectorAll(".length-row").forEach((row) => {
    const sec = parseLengthSec(row.querySelector(".length-sec")?.value || row.querySelector(".length-sec-label")?.textContent);
    const hours = roundHours(
      String(row.querySelector(".length-hours")?.value || row.querySelector(".help-h")?.textContent || "").replace(",", "."),
    );
    if (sec == null || hours <= 0 || seen.has(sec)) return;
    seen.add(sec);
    out.push({ sec, hours });
  });
  out.sort((a, b) => b.sec - a.sec || a.hours - b.hours);
  return out;
}
function playtikaPersonBlockHtml({ t, kind, personId, hours, lengths, editable, leadOptionsHtml, leadId }) {
  const fromLengths = lengths.length > 0;
  const total = fromLengths ? lengthRowsTotal(lengths) : roundHours(hours);
  // Keep literal 0 visible — `total || ""` made a saved 0h look unsaved.
  const hoursVal = personId ? hoursFieldValue(total) || "0.0" : "";
  const hoursAttrs = fromLengths
    ? `value="${hoursVal}" readonly data-tip="Sum of this MD's lengths — clear +length rows to type a total"`
    : `value="${hoursVal}" ${personId ? "" : "disabled"} data-tip="${personId ? "Person total hours (no length breakdown)" : ""}"`;
  if (!editable) {
    return `<div class="pt-person" data-kind="${kind}">
        <div class="play-seat-row">
          <span>${personId ? personCell(personId) : `<span class="play-seat-empty">unassigned</span>`}</span>
          <span class="help-h">${personId ? `${total}h` : "—"}</span>
        </div>
        ${
          lengths.length
            ? `<div class="pt-lengths">${lengths.map((row) => playtikaLengthRowHtml(row, false)).join("")}</div>`
            : ""
        }
      </div>`;
  }
  const who =
    kind === "lead"
      ? `<select id="stPerson" class="pt-person-sel">
          <option value="" data-sep="before">— who works this</option>
          ${leadOptionsHtml}
        </select>`
      : `<select class="help-person pt-person-sel">${helpPersonOptions(t, personId, leadId || "", true)}</select>`;
  const del =
    kind === "help"
      ? `<button type="button" class="btn ghost help-del pt-person-del" data-tip="Remove">×</button>`
      : "";
  return `<div class="pt-person ${kind === "help" ? "help-row" : "playtika-lead"}" data-kind="${kind}">
      <div class="play-seat-row pt-person-main">
        ${who}
        <input class="${kind === "lead" ? "" : "help-hours " }pt-person-hours" id="${kind === "lead" ? "stAssigneeHours" : ""}" type="text" inputmode="decimal" data-unit="h" data-stepper ${hoursAttrs} />
        <button type="button" class="btn ghost pt-length-add" data-tip="Add length for this MD">+ length</button>
        ${del}
      </div>
      <div class="pt-lengths">${lengths.map((row) => playtikaLengthRowHtml(row, true)).join("")}</div>
    </div>`;
}
function playtikaHoursHtml(t, editable) {
  const help = helpEntries(t);
  const leadId = t.assigneeId || "";
  const leadLengths = normalizeLengthRows(t.lengthHours);
  const leadH = personHoursFromLengths(
    leadId && t.assigneeHours != null && t.assigneeHours !== "" ? t.assigneeHours : leadId ? hoursOwned(t) : 0,
    leadLengths,
  );
  const crewH = playtikaPeopleHours({
    ...t,
    assigneeId: leadId,
    assigneeHours: leadH,
    lengthHours: leadLengths,
    help,
  });
  if (!editable && !leadId && !help.length && !crewH) return "";
  const leadBlock = playtikaPersonBlockHtml({
    t,
    kind: "lead",
    personId: leadId,
    hours: leadH,
    lengths: leadLengths,
    editable,
    leadOptionsHtml: playtikaLeadOptions(t, leadId),
    leadId,
  });
  const helpBlocks = help
    .map((row) =>
      playtikaPersonBlockHtml({
        t,
        kind: "help",
        personId: row.id,
        hours: row.hours,
        lengths: normalizeLengthRows(row.lengthHours),
        editable,
        leadId,
      }),
    )
    .join("");
  return `<section class="help-split play-crew playtika-crew">
      <label>Who · hours</label>
      ${surfaceNoteHtml("Pick MD → total hours, or + length under that MD (30/15/10…). Add another MD if needed. Billed = sum of everyone.")}
      <div id="ptPeople">
        ${leadBlock}
        <div id="helpRows">${helpBlocks}</div>
      </div>
      ${editable ? `<button type="button" class="btn ghost" id="helpAdd">Add MD</button>` : ""}
      <div class="play-crew-foot">
        <span>Total <b id="ptCrew">${crewH}h</b></span>
        <span>Billed <b id="ptBilled">${crewH}h</b></span>
      </div>
    </section>`;
}
function readPlaytikaLeadHours() {
  return roundHours(String($("stAssigneeHours")?.value || "").replace(",", "."));
}
function syncPersonHoursFromLengths(personEl) {
  // Two modes for one MD: typed total OR length breakdown (never both as writers).
  // Clearing all +length rows unlocks the typed total again.
  if (!personEl) return { lengths: [], total: 0, fromLengths: false };
  const lengths = readLengthRowsFrom(personEl.querySelector(".pt-lengths"));
  const hoursEl = personEl.querySelector(".pt-person-hours");
  const who = personEl.querySelector(".pt-person-sel")?.value || "";
  const fromLengths = lengths.length > 0;
  const total = lengthRowsTotal(lengths);
  if (hoursEl) {
    if (fromLengths) {
      hoursEl.readOnly = true;
      hoursEl.disabled = !who;
      hoursEl.setAttribute("data-tip", "Sum of this MD's lengths — clear +length rows to type a total");
      hoursEl.value = who && total ? String(total) : "";
    } else {
      hoursEl.readOnly = false;
      hoursEl.disabled = !who;
      if (who) hoursEl.setAttribute("data-tip", "Person total hours (no length breakdown)");
      else hoursEl.removeAttribute("data-tip");
      if (!who) hoursEl.value = "";
    }
  }
  return { lengths, total, fromLengths, who };
}
function refreshPlaytikaCrew(t) {
  const lead = $("drawer")?.querySelector('.pt-person[data-kind="lead"]');
  syncPersonHoursFromLengths(lead);
  $("drawer")?.querySelectorAll('.pt-person[data-kind="help"]').forEach((el) => syncPersonHoursFromLengths(el));
  const assigneeId = $("stPerson")?.value || t.assigneeId || "";
  const leadH = assigneeId ? readPlaytikaLeadHours() : 0;
  const helpH = readHelpFromCard(assigneeId).reduce((s, row) => s + row.hours, 0);
  const crew = roundHours(leadH + helpH);
  if ($("ptCrew")) $("ptCrew").textContent = `${crew}h`;
  if ($("ptBilled")) $("ptBilled").textContent = `${crew}h`;
}
function bindPlaytikaCrew(t) {
  const box = $("drawer")?.querySelector(".playtika-crew");
  if (!box) return;
  if (!canEditHelp() && !canOps()) return;
  const paint = () => {
    refreshPlaytikaCrew(t);
    $("drawer")?.dispatchEvent(new Event("input", { bubbles: true }));
  };
  box.addEventListener("input", paint);
  box.addEventListener("change", paint);
  box.addEventListener("click", (e) => {
    const addLen = e.target.closest(".pt-length-add");
    if (addLen) {
      const personEl = addLen.closest(".pt-person");
      const who = personEl?.querySelector(".pt-person-sel")?.value || "";
      if (!who) {
        toast("Pick who works this first");
        return;
      }
      const wrap = personEl.querySelector(".pt-lengths");
      if (!wrap) return;
      const taken = new Set(readLengthRowsFrom(wrap).map((row) => row.sec));
      const pick = [60, 30, 15, 10, 5].find((sec) => !taken.has(sec)) || 30;
      wrap.insertAdjacentHTML("beforeend", playtikaLengthRowHtml({ sec: pick, hours: "" }, true));
      wrap.querySelector(".length-row:last-child .length-hours")?.focus();
      paint();
      return;
    }
    const delLen = e.target.closest(".length-del");
    if (delLen) {
      delLen.closest(".length-row")?.remove();
      paint();
      return;
    }
    const delPerson = e.target.closest(".pt-person-del");
    if (delPerson) {
      delPerson.closest(".pt-person")?.remove();
      paint();
    }
  });
  $("helpAdd")?.addEventListener("click", () => {
    const assigneeId = $("stPerson")?.value || t.assigneeId;
    if (!assigneeId) {
      toast("Pick the first MD first");
      return;
    }
    const taken = new Set(readHelpFromCard(assigneeId).map((row) => row.id));
    taken.add(assigneeId);
    const next = activeAssignPeople(designers(), t).find((p) => !taken.has(p.id));
    if (!next) {
      toast(
        crewMembersForTask(t)
          ? "Everyone on this board's crew already has hours"
          : "Everyone already has hours on this task"
      );
      return;
    }
    const wrap = $("helpRows");
    if (!wrap) return;
    wrap.insertAdjacentHTML(
      "beforeend",
      playtikaPersonBlockHtml({
        t,
        kind: "help",
        personId: next.id,
        hours: 0.5,
        lengths: [],
        editable: true,
        leadId: assigneeId,
      }),
    );
    paint();
  });
  $("stPerson")?.addEventListener("change", () => {
    const who = liveAssigneeId(t);
    $("helpRows")?.querySelectorAll(".pt-person").forEach((row) => {
      const sel = row.querySelector(".help-person");
      if (sel?.value === who) row.remove();
    });
    $("helpRows")?.querySelectorAll(".help-person").forEach((sel) => {
      const keep = sel.value === who ? "" : sel.value;
      sel.innerHTML = helpPersonOptions(t, keep, who);
      if (keep && [...sel.options].some((o) => o.value === keep)) sel.value = keep;
      else if (!sel.options.length) sel.closest(".pt-person")?.remove();
    });
    paint();
  });
  paint();
}
function readHelpFromCard(assigneeId) {
  // Playtika: .pt-person[data-kind=help]. MGX/SuperPlay: plain .help-row + .help-hours.
  // Reading only Playtika nodes sent help:[] and wiped MGX splits on every Save.
  const help = [];
  const seen = new Set();
  $("helpRows")?.querySelectorAll('.pt-person[data-kind="help"]').forEach((row) => {
    const id = row.querySelector(".help-person")?.value || "";
    const synced = syncPersonHoursFromLengths(row);
    const hours = synced.fromLengths
      ? synced.total
      : roundHours(String(row.querySelector(".pt-person-hours")?.value || "").replace(",", "."));
    if (!id || id === assigneeId || hours <= 0 || seen.has(id)) return;
    seen.add(id);
    const item = { id, hours };
    if (synced.lengths.length) item.lengthHours = synced.lengths;
    help.push(item);
  });
  $("helpRows")?.querySelectorAll(".help-row").forEach((row) => {
    if (row.matches?.('.pt-person[data-kind="help"]') || row.classList.contains("pt-person")) return;
    const id = row.querySelector(".help-person")?.value || "";
    const hours = roundHours(String(row.querySelector(".help-hours")?.value || "").replace(",", "."));
    if (!id || id === assigneeId || hours <= 0 || seen.has(id)) return;
    seen.add(id);
    help.push({ id, hours });
  });
  return help;
}
function readLengthHoursFromCard() {
  // Lead MD lengths (task.lengthHours).
  const lead = $("drawer")?.querySelector('.pt-person[data-kind="lead"]');
  return readLengthRowsFrom(lead?.querySelector(".pt-lengths"));
}
function refreshHelpRemainder(t) {
  const hint = $("helpRemainder");
  if (!hint) return;
  const assigneeId = $("stPerson")?.value || t.assigneeId;
  const total = $("stHours")
    ? parseShifts($("stHours").value) || 0
    : $("stShifts")
      ? hoursFromShifts(parseShifts($("stShifts").value) || 0)
      : hoursOf(t);
  const given = readHelpFromCard(assigneeId).reduce((s, row) => s + row.hours, 0);
  const rest = Math.max(0, roundHours(total - given) || 0);
  const name = person(assigneeId)?.name || "Unassigned";
  hint.closest(".help-owner")?.querySelector("span") &&
    (hint.closest(".help-owner").querySelector("span").textContent = name);
  hint.textContent = `${rest}h`;
  hint.classList.toggle("is-over", given > total + 0.001);
}
function bindHelpSplit(t) {
  const box = $("drawer")?.querySelector(".help-split");
  if (!box || !canEditHelp()) return;
  const paint = () => {
    refreshHelpRemainder(t);
    $("drawer")?.dispatchEvent(new Event("input", { bubbles: true }));
  };
  box.addEventListener("input", paint);
  box.addEventListener("change", paint);
  $("helpAdd")?.addEventListener("click", () => {
    const assigneeId = $("stPerson")?.value || t.assigneeId;
    const taken = new Set(readHelpFromCard(assigneeId).map((row) => row.id));
    if (assigneeId) taken.add(assigneeId);
    const next = activeAssignPeople(designers(), t).find((p) => !taken.has(p.id));
    if (!next) {
      toast(
        crewMembersForTask(t)
          ? "Everyone on this board's crew already has hours"
          : "Everyone already has hours on this task"
      );
      return;
    }
    const draft = { ...t, assigneeId, help: [...readHelpFromCard(assigneeId), { id: next.id, hours: 0.5 }] };
    const wrap = $("helpRows");
    if (!wrap) return;
    wrap.insertAdjacentHTML(
      "beforeend",
      `<div class="help-row">
        <select class="help-person">${helpPersonOptions(draft, next.id)}</select>
        <input class="help-hours" type="text" inputmode="decimal" data-unit="h" data-stepper value="0.5" />
        <button type="button" class="btn ghost help-del" data-tip="Remove">×</button>
      </div>`
    );
    paint();
  });
  box.addEventListener("click", (e) => {
    const btn = e.target.closest(".help-del");
    if (!btn) return;
    btn.closest(".help-row")?.remove();
    paint();
  });
  $("stPerson")?.addEventListener("change", () => {
    const who = liveAssigneeId(t);
    $("helpRows")?.querySelectorAll(".help-row").forEach((row) => {
      const sel = row.querySelector(".help-person");
      if (sel?.value === who) row.remove();
    });
    $("helpRows")?.querySelectorAll(".help-person").forEach((sel) => {
      const keep = sel.value === who ? "" : sel.value;
      sel.innerHTML = helpPersonOptions(t, keep, who);
      if (keep && [...sel.options].some((o) => o.value === keep)) sel.value = keep;
      else if (!sel.options.length) sel.closest(".help-row")?.remove();
    });
    paint();
  });
  $("stShifts")?.addEventListener("input", paint);
  $("stHours")?.addEventListener("input", paint);
}

function cardRemoteStamp(t) {
  if (!t) return "";
  return JSON.stringify({
    name: t.name || "",
    studioStatus: t.studioStatus || "",
    assigneeId: t.assigneeId || "",
    programmerId: t.programmerId || "",
    motionId: t.motionId || "",
    hours: t.hours || 0,
    shifts: t.shifts || 0,
    assigneeHours: t.assigneeHours || 0,
    programmerHours: t.programmerHours || 0,
    motionHours: t.motionHours || 0,
    studioBuffer: t.studioBuffer || 0,
    help: t.help || [],
    programmerHelp: t.programmerHelp || [],
    resultUrl: t.resultUrl || "",
    sequenceUrl: t.sequenceUrl || "",
    sequenceReady: Boolean(t.sequenceReady),
    deadline: t.deadline || "",
    month: t.month || "",
    urgent: Boolean(t.urgent),
    brief: t.brief || "",
  });
}
function othersOnOpenCard() {
  const id = state.openId;
  if (!id) return [];
  return (state.presence?.[id] || []).filter((row) => !row.self);
}
function paintCardWatch() {
  const el = $("cardWatch");
  if (!el) return;
  const names = othersOnOpenCard()
    .map((row) => row.name || row.role)
    .filter(Boolean);
  const uniq = [...new Set(names)];
  const bits = [];
  if (uniq.length) {
    bits.push(
      uniq.length === 1
        ? `${uniq[0]} is on this card`
        : `${uniq.join(", ")} are on this card`
    );
  }
  if (state.cardStale) {
    const live = state.db?.tasks?.find((row) => row.id === state.openId);
    const who = cardChangedByName(live) || "someone";
    bits.push(`Changed by ${who}`);
  }
  el.hidden = !bits.length;
  el.classList.toggle("is-stale", Boolean(state.cardStale));
  el.textContent = bits.join(". ");
}
let presenceTimer = 0;
function stopCardPresence() {
  clearInterval(presenceTimer);
  presenceTimer = 0;
  if (isClient() || isHoursPage()) return;
  api("/api/presence", { id: "" });
}
function startCardPresence(id) {
  if (!id || isClient()) return;
  api("/api/presence", { id }).then((out) => {
    if (out?.presence) {
      state.presence = out.presence;
      paintCardWatch();
    }
  });
  if (!presenceTimer) {
    presenceTimer = window.setInterval(() => {
      if (!state.openId) return;
      api("/api/presence", { id: state.openId }).then((out) => {
        if (out?.presence) {
          state.presence = out.presence;
          paintCardWatch();
        }
      });
    }, 8000);
  }
}

/* ============================================================
   FIX 9 · Task card D3 — post-render layout for #drawer
   Add to app.js and call paintCardD3(t) as the LAST line of openTask(id)
   (after all binds; `t` is the task object openTask already has).
   Pure layout: moves existing nodes and adds file tags.
   No new data fields, no new saves, statuses / rights / money untouched.
   ============================================================ */

/* --- file tags (display only), derived from the existing status helpers --- */
function cardFileTags(t) {
  const tags = {};
  if (!t) return tags;
  if (!isPlayables(t)) {
    // MGX: one Result file.
    const st = t.studioStatus || "new";
    if (["paused", "cancelled"].includes(st)) return tags;
    tags.result = st === "closed" || st === "approve" ? "done" : st === "revision" ? "fix" : "now";
    return tags;
  }
  const st = playableStatusKey(t);
  if (["paused", "cancelled"].includes(st)) return tags;
  const has = {
    sb: Boolean(hrefOf(playableArtUrl(t) || t.storyboardUrl || "")),
    seq: Boolean(hrefOf(t.sequenceUrl || "")),
    html: Boolean(hrefOf(t.htmlUrl || playableHtmlUrl(t) || "")),
  };
  const withMd = Boolean(String(t.motionId || "").trim()) || has.seq;
  if (st === "closed") {
    tags.sb = "done";
    if (withMd) tags.seq = "done";
    tags.html = "done";
    return tags;
  }
  const fix = st === "revision";
  const both = playableBothFix(t);
  if (!playableInHtml(t)) {
    // Art phase — also an Art fix that came back from the HTML / DEV phase:
    // files already made after Art keep their links and show WAITS.
    tags.sb = fix || both ? "fix" : "now";
    if (withMd) tags.seq = has.seq ? "waits" : "next";
    tags.html = both ? "fix" : has.html ? "waits" : withMd ? "later" : "next";
    return tags;
  }
  // HTML phase.
  const md = playableMdPending(t);
  tags.sb = both ? "fix" : "done";
  if (withMd) tags.seq = md ? (fix ? "fix" : "now") : has.seq ? "done" : "next";
  tags.html = md ? "next" : fix || both ? "fix" : "now";
  return tags;
}

const CARD_TAG_TEXT = { now: "NOW", fix: "FIX", waits: "WAITS", done: "DONE", next: "NEXT", later: "LATER" };

function cardTagHtml(tag) {
  return tag ? `<span class="d3-tag is-${tag}">${CARD_TAG_TEXT[tag]}</span>` : "";
}

/* --- layout --- */
function paintCardD3(t) {
  const d = $("drawer");
  if (!d || !t) return;
  d.classList.add("d3");
  const body = d.querySelector(".drawer-body");
  const head = d.querySelector(".drawer-head");
  const strip = d.querySelector(".drawer-meta-strip");
  if (!body || !head) return;
  const ops = canOps();

  // 1. Head: status · dead line · flag sit in the head. Empty dead line = ghost chip.
  if (strip) {
    const statusBtn = strip.querySelector("#stMetaStatus");
    const dueChip = strip.querySelector(".meta-stat");
    const flagChip = strip.querySelector(".urgent-flag");
    if (statusBtn) strip.appendChild(statusBtn);
    if (dueChip) strip.appendChild(dueChip);
    if (flagChip) strip.appendChild(flagChip);
    head.appendChild(strip);
    const hist = d.querySelector(".tl-strip");
    if (hist) strip.after(hist);
  }
  const due = strip?.querySelector(".meta-stat");
  if (due && due.textContent.trim() === "—") {
    due.classList.add("is-ghost");
    due.textContent = "+ Dead line";
  }
  // DL / LP: the dead line chip opens the calendar on the existing date input. Flag stays on the chip.
  const cardOps = body.querySelector(".card-ops");
  if (strip && cardOps && ops) {
    const deadItem = $("stDeadline")?.closest(".ops-item");
    const flagItem = $("stUrgentBtn")?.closest(".ops-item");
    const paintDue = () => {
      if (!due) return;
      const inp = $("stDeadline");
      const iso = String(inp?.value || "");
      const m = iso.match(/^(\d{4})-(\d{2})-(\d{2})$/);
      const mon = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
      const mark = m ? deadlineMark({ ...t, deadline: iso }) : null;
      const late = mark?.cls === "late";
      due.classList.remove("is-late", "is-ghost");
      due.querySelector(".late-dot")?.remove();
      [...due.childNodes].forEach((n) => {
        if (n !== inp && !(n.nodeType === 1 && n.id === "stDeadline") && !(n.nodeType === 1 && n.classList?.contains("lg-date"))) n.remove();
      });
      if (late) {
        const dot = document.createElement("i");
        dot.className = "late-dot";
        dot.setAttribute("aria-hidden", "true");
        due.appendChild(dot);
        due.classList.add("is-late");
      }
      const label = m ? dueLine({ ...t, deadline: iso }).text : "+ Dead line";
      due.appendChild(document.createTextNode(label));
      if (!m) due.classList.add("is-ghost");
      if (inp && due && inp.parentElement !== due) due.appendChild(inp);
    };
    if (due && $("stDeadline")) {
      due.setAttribute("data-date-anchor", "");
      due.appendChild($("stDeadline"));
      if (deadItem && !deadItem.querySelector("input, select, button")) deadItem.remove();
    }
    if (flagItem) flagItem.hidden = true;
    let flag = strip.querySelector(".urgent-flag");
    if (!flag) {
      flag = document.createElement("span");
      flag.className = "urgent-flag is-ghost";
      flag.textContent = "+ Flag";
      strip.appendChild(flag);
    }
    if (due) {
      due.classList.add("d3-editable");
      due.setAttribute("role", "button");
      due.tabIndex = 0;
      const openDead = (e) => {
        e.preventDefault();
        e.stopPropagation();
        $("stDeadline")?.showPicker();
      };
      due.addEventListener("click", openDead);
      due.addEventListener("keydown", (e) => {
        if (e.key === "Enter" || e.key === " ") openDead(e);
      });
    }
    if (flag) {
      flag.classList.add("d3-editable");
      flag.setAttribute("role", "button");
      flag.tabIndex = 0;
      flag.addEventListener("click", () => $("stUrgentBtn")?.click());
    }
    $("stDeadline")?.addEventListener("change", paintDue);
    $("stUrgentBtn")?.addEventListener("click", () => {
      setTimeout(() => {
        const on = $("stUrgent")?.value === "1";
        flag.classList.toggle("is-ghost", !on);
        flag.innerHTML = on ? `${urgentMark(t)} Urgent` : "+ Flag";
      }, 0);
    });
  }

  // Header Save follows the unsaved bar: visible only while the form is dirty.
  if ($("saveTaskNav")) $("saveTaskNav").hidden = isPhone() || !(typeof state.cardChanged === "function" && state.cardChanged());
  const navEl = d.querySelector(".drawer-nav");
  const closeBtn = $("closeOne");
  const delBtn = $("deleteTask");
  if (navEl && (closeBtn || delBtn)) {
    const wrap = document.createElement("div");
    wrap.className = "d3-more";
    wrap.innerHTML = `<button type="button" class="d3-more-btn" aria-haspopup="true" aria-expanded="false" aria-label="More">⋯</button><div class="d3-more-pop" hidden></div>`;
    const pop = wrap.querySelector(".d3-more-pop");
    [closeBtn, delBtn].filter(Boolean).forEach((b) => {
      b.className = `d3-more-item${b === delBtn ? " danger" : ""}`;
      pop.appendChild(b);
    });
    const btn = wrap.querySelector(".d3-more-btn");
    const home = d.querySelector(".card-ops-actions") || d.querySelector(".drawer-actions-main") || d;
    const parkMore = () => {
      [closeBtn, delBtn].filter(Boolean).forEach((b) => home.appendChild(b));
    };
    const fillMore = () => {
      [closeBtn, delBtn].filter(Boolean).forEach((b) => pop.appendChild(b));
    };
    if (isPhone()) parkMore();
    btn.addEventListener("click", (e) => {
      e.stopPropagation();
      pop.hidden = !pop.hidden;
      if (isPhone()) {
        if (pop.hidden) parkMore();
        else fillMore();
      }
      btn.setAttribute("aria-expanded", pop.hidden ? "false" : "true");
    });
    d.addEventListener("click", (e) => {
      if (!wrap.contains(e.target)) {
        pop.hidden = true;
        if (isPhone()) parkMore();
      }
    });
    navEl.appendChild(wrap);
  }
  if (isPhone() && navEl) {
    if ($("saveTaskNav")) $("saveTaskNav").hidden = true;
  }

  // 3. Status lives in the head only (the head pill opens the status popup) — hide the in-body status grid.
  if (d.querySelector("#stMetaStatus[data-status-pop]")) {
    body.querySelectorAll(".who-block").forEach((w) => {
      const status = w.querySelector(".who-status");
      if (w.querySelector(".who-assign") && status) status.classList.add("d3-hide");
      else w.classList.add("d3-hide");
    });
  }

  // 4. Brief opens by default (text + folders + attachments). Client notes keep their fold.
  const pin = $("pinFold");
  if (pin) {
    pin.classList.remove("is-folded");
    const pinBtn = $("pinFoldBtn");
    pinBtn?.setAttribute("aria-expanded", "true");
    const cue = pinBtn?.querySelector(".pin-fold-cue");
    if (isPhone() && !canOps()) {
      pin.classList.add("is-folded");
      pinBtn?.setAttribute("aria-expanded", "false");
      if (cue) cue.textContent = "Show";
      const brief = $("stBrief");
      if (brief) brief.readOnly = true;
    } else if (cue) cue.textContent = "Edit";
  }

  // 5. Files: one timeline with tags.
  const io = body.querySelector(".io-stack");
  if (io) {
    const tags = cardFileTags(t);
    const keyOf = (name) => {
      const n = String(name || "").toLowerCase();
      if (n.startsWith("storyboard")) return "sb";
      if (n.startsWith("sequence")) return "seq";
      if (n.startsWith("html")) return "html";
      if (n.startsWith("result")) return "result";
      return "";
    };
    const items = [];
    const item = (name, nodes) => {
      const key = keyOf(name);
      const tag = tags[key] || "";
      const it = document.createElement("div");
      it.className = `d3-it${tag ? ` is-${tag}` : ""}`;
      it.dataset.file = key || "source";
      it.innerHTML = `<div class="d3-it-head"><span class="d3-it-name">${escapeHtml(name)}</span>${cardTagHtml(tag)}</div>`;
      nodes.forEach((n) => it.appendChild(n));
      items.push({ key, it });
    };
    io.querySelectorAll(":scope > section.io").forEach((sec) => {
      const h3 = sec.querySelector(":scope > h3");
      const own = [...sec.children].filter((c) => c !== h3 && !c.classList.contains("link-sub"));
      item((h3?.textContent || "").replace(/\s*·.*$/, ""), own);
      sec.querySelectorAll(":scope > .link-sub").forEach((sub) => {
        const h4 = sub.querySelector("h4");
        item((h4?.textContent || "").replace(/\s*·.*$/, ""), [...sub.children].filter((c) => c !== h4));
      });
    });
    // Placeholder rows for Playables stages that have no field on the card yet (NEXT / LATER only).
    if (isPlayables(t)) {
      const have = new Set(items.map((x) => x.key));
      [
        ["seq", "Sequence", "after Art"],
        ["html", "HTML", "DEV stage"],
      ].forEach(([key, name, sub]) => {
        if (have.has(key) || !tags[key]) return;
        const it = document.createElement("div");
        it.className = `d3-it is-${tags[key]} is-ghost`;
        it.dataset.file = key;
        it.innerHTML = `<div class="d3-it-head"><span class="d3-it-name">${name}</span>${cardTagHtml(tags[key])}</div><div class="d3-it-sub">${sub}</div>`;
        items.push({ key, it });
      });
    }
    const order = { source: 0, sb: 1, seq: 2, html: 3, result: 4 };
    items.sort((a, b) => (order[a.key || "source"] ?? 9) - (order[b.key || "source"] ?? 9));
    const files = document.createElement("section");
    files.className = "d3-files";
    files.innerHTML = `<div class="d3-lbl">Files</div><div class="d3-tl"></div>`;
    items.forEach((x) => files.querySelector(".d3-tl").appendChild(x.it));
    io.replaceWith(files);
  }

  // 6. Studio · DL: the billing month joins the studio block (created for MGX if missing).
  const month = body.querySelector(".ops-fix-month");
  if (month && ops) {
    let fin = body.querySelector(".help-split.play-finance");
    if (!fin) {
      fin = document.createElement("section");
      fin.className = "help-split play-finance d3-made";
      fin.innerHTML = `<label>Studio · DL</label>`;
      const h = body.querySelector(".status-history");
      h ? body.insertBefore(fin, h) : body.appendChild(fin);
    }
    const lbl = fin.querySelector(":scope > label");
    if (lbl) lbl.textContent = "Studio · DL";
    lbl ? lbl.after(month) : fin.prepend(month);
  }
  const finHead = body.querySelector(".help-split.play-finance > label");
  if (finHead) finHead.textContent = "Studio · DL";
  // Whatever is left in card-ops (e.g. Shifts for SuperPlay MGX) is billing too — same block.
  const finEl = body.querySelector(".help-split.play-finance");
  if (cardOps && finEl && ops) cardOps.querySelectorAll(":scope > .ops-item").forEach((it) => finEl.appendChild(it));
  if (cardOps && !cardOps.querySelector("input, select, button")) cardOps.classList.add("d3-hide");

  // 7. Team · hours: role sums always visible; read-only rows get a 2-column grid.
  body.querySelectorAll(".play-seat-sum").forEach((s) => s.removeAttribute("hidden"));
  body.querySelectorAll(".play-seat-row").forEach((r) => {
    if (!r.querySelector("select, input")) r.classList.add("d3-ro");
  });

  // 8. History heading.
  const hist = body.querySelector(".status-history");
  if (hist && !hist.querySelector(".d3-lbl")) hist.insertAdjacentHTML("afterbegin", `<div class="d3-lbl">History</div>`);

  // 9. Performer: say what unlocks a disabled hand-off button.
  const hand = $("handOff");
  if (hand && hand.disabled) {
    const need =
      hand.textContent.trim() === "Send to DEV"
        ? "Sequence first"
        : !isPlayables(t)
          ? "Result first"
          : playableInHtml(t)
            ? "HTML first"
            : "Storyboard first";
    hand.insertAdjacentHTML("afterend", `<small class="d3-hand-hint">${need}</small>`);
    hand.parentElement?.classList.add("d3-hand-wrap");
  }
}

/* ============================================================
   FIX 10 · Task card — approved design (29 Dec), 1:1 with the mockup
   Replaces the earlier unsent fix10 polish. Load AFTER the fix9 code.
   Call paintCardD3Final(t) right AFTER paintCardD3(t) at the end of openTask(id).
   DISPLAY ONLY: no values, saves, statuses, rights or money logic change.
   Every original control stays in the DOM with its id and listeners;
   we only move nodes, add classes, add read-only labels and a note popup.
   ============================================================ */

const D3F_ROLE_SUFFIX = /\s*·\s*(AD|DEV|MD|TL|LP|FN|DL)\s*$/;

function d3fAvatarHtml(id, group) {
  const p = id ? person(id) : null;
  if (!p) return `<span class="d3-av is-empty" aria-hidden="true">+</span>`;
  const label = displayName(p) || p.name || "?";
  const bg = personSwatch(p);
  const ch = p.avatarStar ? "🌟" : monogramForGroup(label, bg, group);
  return `<span class="d3-av${personSwatchLight(bg) ? " is-light" : ""}" style="background:${escapeHtml(bg)}" aria-hidden="true">${escapeHtml(ch)}</span>`;
}

/* header counter (read-only text) */
function d3fCount(head, text) {
  if (!head) return;
  let c = head.querySelector(":scope > .d3-cnt");
  if (!text) {
    c?.remove();
    return;
  }
  if (!c) {
    c = document.createElement("span");
    c.className = "d3-cnt";
    const anchor = head.querySelector(":scope > .notes-drive");
    anchor ? head.insertBefore(c, anchor) : head.appendChild(c);
  }
  if (c.textContent !== text) c.textContent = text;
}

/* the client-notes block: #notesFold on desktop, a plain .notes block in the phone card */
function d3fNotesBox(body) {
  return body.querySelector("#notesFold") || body.querySelector(":scope > .notes");
}

/* ---------- blocks: one card each, tinted CAPS header ---------- */
function d3fBlocks(body) {
  const mark = (el, tone, headSel) => {
    if (!el) return;
    el.classList.add("d3-blk", `d3-t-${tone}`);
    const h = headSel ? el.querySelector(headSel) : null;
    h?.classList.add("d3-bh");
  };
  mark(body.querySelector("#pinFold"), "brief", ":scope > .pin-head");
  const notes = d3fNotesBox(body);
  notes?.classList.add("d3-notes");
  mark(notes, "notes", ":scope > .notes-head");
  mark(body.querySelector(".d3-files"), "flow", ":scope > .d3-lbl");
  body.querySelectorAll(":scope > section.help-split").forEach((s) => {
    const tone = s.classList.contains("play-finance") ? "plain" : "who";
    mark(s, tone, ":scope > label:first-child");
  });
  mark(body.querySelector(".status-history"), "plain", ":scope > .d3-lbl");
}

/* ---------- Brief ---------- */
function d3fBrief(body) {
  const pin = body.querySelector("#pinFold");
  if (!pin) return;
  if (!(isPhone() && !canOps())) pin.classList.remove("is-folded"); // always open, like live
  const files = [...pin.querySelectorAll(".notes-files .notes-file")];
  if (!files.length) return d3fCount(pin.querySelector(".d3-bh"), "");
  const exts = [...new Set(files.map((f) => (f.querySelector(".notes-file-ext")?.textContent || "").trim().toUpperCase()).filter(Boolean))];
  d3fCount(pin.querySelector(".d3-bh"), exts.length === 1 ? `${exts[0]} · ${files.length}` : `${files.length} files`);
}

/* ---------- Client notes: numbered top→down, latest = NEW, popup on click ---------- */
function d3fNotes(body) {
  const box = d3fNotesBox(body);
  if (!box) return;
  if (box.classList.contains("is-folded")) {
    box.classList.remove("is-folded");
    box.querySelector("#notesFoldBtn")?.setAttribute("aria-expanded", "true");
  }
  const items = [...box.querySelectorAll(".notes-item")];
  const real = items.filter((it) => !it.classList.contains("is-ping"));
  const latest = real[real.length - 1] || null;
  items.forEach((it) => {
    const isNew = it === latest;
    it.classList.toggle("d3-latest", isNew);
    it.classList.toggle("d3-old", !isNew);
    const meta = it.querySelector(".notes-meta");
    if (!meta) return;
    let tag = meta.querySelector(".d3-new");
    if (isNew && !tag) {
      tag = document.createElement("span");
      tag.className = "d3-new";
      tag.textContent = "NEW";
      meta.appendChild(tag);
    } else if (!isNew && tag) tag.remove();
    if (!meta.querySelector(".d3-chev")) {
      const ch = document.createElement("span");
      ch.className = "d3-chev";
      ch.setAttribute("aria-hidden", "true");
      ch.textContent = "›";
      meta.appendChild(ch);
    } else if (meta.lastElementChild !== meta.querySelector(".d3-chev")) meta.appendChild(meta.querySelector(".d3-chev")); // keep it last
    it.tabIndex = 0;
    it.setAttribute("role", "button");
    it.setAttribute("aria-label", "Open note");
  });
  d3fCount(box.querySelector(".d3-bh"), real.length ? `${real.length} · 1 new` : "");

  if (box.dataset.d3fBound === "1") return;
  box.dataset.d3fBound = "1";
  const openFrom = (e) => {
    const it = e.target.closest(".notes-item");
    if (!it || !box.contains(it) || it.classList.contains("is-editing")) return;
    if (e.target.closest("a, button, input, textarea, select, .notes-edit-box")) return;
    if (e.type === "keydown" && e.key !== "Enter" && e.key !== " ") return;
    e.preventDefault();
    d3fOpenNote(it);
  };
  box.addEventListener("click", openFrom);
  box.addEventListener("keydown", openFrom);
}

function d3fCloseNote() {
  document.querySelector("#drawer .d3-note-ov")?.remove();
  document.removeEventListener("keydown", d3fNoteKeys, true);
}
function d3fNoteKeys(e) {
  if (e.key === "Escape") {
    e.stopPropagation();
    d3fCloseNote();
  }
}

function d3fOpenNote(item) {
  const d = document.getElementById("drawer");
  if (!d || !item) return;
  d3fCloseNote();
  const all = [...d.querySelectorAll(".d3-notes .notes-item")];
  const i = all.indexOf(item);
  const meta = item.querySelector(".notes-meta");
  const ov = document.createElement("div");
  ov.className = "d3-note-ov";
  ov.innerHTML = `<div class="d3-note-pp" role="dialog" aria-modal="true" aria-label="Client note">
      <div class="d3-note-ph"></div>
      <div class="d3-note-pb"><div class="d3-note-tx"></div></div>
      <div class="d3-note-pf">
        <button type="button" class="btn d3-note-prev"></button>
        <span class="d3-note-pos">${i + 1} of ${all.length}</span>
        <button type="button" class="btn d3-note-next" aria-label="Next note">→</button>
        <span class="d3-sp"></span>
        <button type="button" class="btn d3-note-edit">Edit</button>
        <button type="button" class="btn d3-note-del">Delete</button>
      </div></div>`;
  const ph = ov.querySelector(".d3-note-ph");
  // header: number · loop · author · date · NEW · close (clones, read-only)
  meta?.querySelectorAll(":scope > .notes-num, :scope > .notes-loop, :scope > strong, :scope > .notes-ping-to, :scope > span:not([class])").forEach((n) => ph.appendChild(n.cloneNode(true)));
  ph.insertAdjacentHTML("beforeend", `<span class="d3-sp"></span>${item.classList.contains("d3-latest") ? '<span class="d3-new">NEW</span>' : ""}<button type="button" class="d3-note-x" aria-label="Close note">✕</button>`);
  // body: full text
  const tx = ov.querySelector(".d3-note-tx");
  tx.innerHTML = item.querySelector(".notes-body")?.innerHTML || "";
  // attachments: big previews; a click on a shot runs the original button (same viewer / save)
  const pb = ov.querySelector(".d3-note-pb");
  const shots = item.querySelector(".notes-shots");
  const open = item.querySelector(".notes-open");
  const nFiles = shots ? shots.children.length : 0;
  if (nFiles || open) {
    const att = document.createElement("div");
    att.className = "d3-note-att";
    att.innerHTML = `<div class="d3-note-lb">Attachments${nFiles ? ` · ${nFiles}` : ""}</div>`;
    [...(shots?.children || [])].forEach((orig) => {
      const c = orig.cloneNode(true);
      if (orig.matches(".notes-shot")) {
        const src = orig.querySelector("img")?.src;
        if (src && c.querySelector("img")) c.querySelector("img").src = src;
        c.addEventListener("click", (e) => {
          e.preventDefault();
          orig.click();
        });
      }
      att.appendChild(c);
    });
    if (open) {
      const a = open.cloneNode(true);
      a.className = "btn d3-note-folder";
      a.textContent = "Open folder";
      att.appendChild(a);
    }
    pb.appendChild(att);
  }
  // footer: ← prev · i of n · next → · Edit · Delete (original buttons do the work)
  const prev = ov.querySelector(".d3-note-prev");
  const next = ov.querySelector(".d3-note-next");
  const pNum = all[i - 1]?.querySelector(".notes-num")?.textContent || "";
  prev.textContent = pNum ? `← ${pNum}` : "←";
  prev.setAttribute("aria-label", "Previous note");
  prev.disabled = i <= 0;
  next.disabled = i >= all.length - 1;
  prev.addEventListener("click", () => all[i - 1] && d3fOpenNote(all[i - 1]));
  next.addEventListener("click", () => all[i + 1] && d3fOpenNote(all[i + 1]));
  const origEdit = item.querySelector(".notes-edit");
  const origDel = item.querySelector(".notes-del");
  const edit = ov.querySelector(".d3-note-edit");
  const del = ov.querySelector(".d3-note-del");
  if (origEdit) {
    edit.addEventListener("click", () => {
      d3fCloseNote();
      item.scrollIntoView({ block: "center" });
      origEdit.click();
    });
  } else edit.remove();
  if (origDel) {
    del.addEventListener("click", () => {
      d3fCloseNote();
      origDel.click();
    });
  } else del.remove();
  ov.querySelector(".d3-note-x").addEventListener("click", d3fCloseNote);
  ov.addEventListener("click", (e) => {
    if (e.target === ov) d3fCloseNote();
  });
  d.appendChild(ov);
  document.addEventListener("keydown", d3fNoteKeys, true);
  ov.querySelector(".d3-note-x").focus();
}

/* ---------- Workflow: "ART Storyboard" side by side; no "DEV stage" sub ---------- */
function d3fWorkflow(body, t) {
  const files = body.querySelector(".d3-files");
  if (!files) return;
  const lbl = files.querySelector(":scope > .d3-lbl");
  // the counter lives inside the label, so rename only its own text node
  if (lbl && lbl.firstChild && lbl.firstChild.nodeType === 3 && lbl.firstChild.textContent !== "Workflow") lbl.firstChild.textContent = "Workflow";
  const stage = { sb: "ART", seq: "ART", html: "HTML" };
  files.querySelectorAll(".d3-it").forEach((it) => {
    it.querySelector(".d3-it-sub")?.classList.add("d3-hide");
    const name = it.querySelector(".d3-it-name");
    if (!name || name.dataset.d3f === "1" || !isPlayables(t)) return;
    name.dataset.d3f = "1";
    const st = stage[it.dataset.file];
    const what = name.textContent.trim();
    if (!st || st.toLowerCase() === what.toLowerCase()) return;
    name.innerHTML = `${escapeHtml(st)}<span class="d3-it-what">${escapeHtml(what)}</span>`;
  });
  const now = files.querySelector(".d3-it.is-now, .d3-it.is-fix");
  const nowName = now?.querySelector(".d3-it-name")?.firstChild?.textContent?.trim() || "";
  const nowTag = now?.querySelector(".d3-tag")?.textContent?.trim().toLowerCase() || "";
  d3fCount(lbl, nowName && nowTag ? `${nowName} · ${nowTag}` : "");
}

/* ---------- Who · hours: role | avatar | name | hours (| ×), one add row, Total ---------- */
function d3fDecorateSelect(sel) {
  if (!sel || sel.dataset.d3 === "1") return;
  sel.dataset.d3 = "1";
  [...sel.options].forEach((o) => {
    if (o.value) o.textContent = o.textContent.replace(D3F_ROLE_SUFFIX, "");
  });
  const row = sel.closest(".play-seat-row");
  if (!row) return;
  row.classList.add("d3-has-av");
  const holder = document.createElement("span");
  holder.className = "d3-av-wrap";
  const crewGroup = () => [...(sel.closest(".help-split")?.querySelectorAll(".play-seat-row select") || [])]
    .map((item) => person(item.value))
    .filter(Boolean)
    .map((p) => ({ name: displayName(p) || p.name || "?", color: personSwatch(p) }));
  holder.innerHTML = d3fAvatarHtml(sel.value, crewGroup());
  sel.before(holder);
  sel.addEventListener("change", () => {
    holder.innerHTML = d3fAvatarHtml(sel.value, crewGroup());
  });
}

function d3fCrew(body) {
  const crew = body.querySelector(".help-split.play-crew, .help-split.playtika-crew");
  if (!crew) return;
  const pass = () => {
    crew.querySelectorAll(".play-seat-row select").forEach(d3fDecorateSelect);
    // Playables: role badge moves into the owner row; split rows get an empty role cell
    crew.querySelectorAll(".play-seat").forEach((seat) => {
      const badge = seat.querySelector(":scope > .play-seat-head .job-badge");
      const owner = seat.querySelector(":scope > .play-seat-row.is-owner");
      if (badge && owner && !owner.querySelector(".d3-role")) {
        const cell = document.createElement("span");
        cell.className = "d3-role";
        cell.appendChild(badge);
        owner.insertBefore(cell, owner.firstChild);
      }
      // every non-owner row (edit split rows and read-only performer rows) gets an empty role cell
      seat.querySelectorAll(".play-seat-row:not(.is-owner)").forEach((r) => {
        if (!r.querySelector(".d3-role")) {
          const cell = document.createElement("span");
          cell.className = "d3-role";
          r.insertBefore(cell, r.firstChild);
        }
      });
    });
    // all "+ Add …" buttons in one row above the total
    const foot = crew.querySelector(":scope > .play-crew-foot");
    let addRow = crew.querySelector(":scope > .d3-add-row");
    const adds = [...crew.querySelectorAll(".play-seat-add, .pt-length-add, #helpAdd")].filter((b) => !b.closest(".d3-add-row") && !b.closest(".play-seat-row"));
    if (adds.length) {
      if (!addRow) {
        addRow = document.createElement("div");
        addRow.className = "d3-add-row";
        foot ? crew.insertBefore(addRow, foot) : crew.appendChild(addRow);
      }
      // the "+ " comes from the text, not from a ::before (hidden in CSS for this row)
      adds.forEach((b) => {
        if (!/^\+/.test(b.textContent.trim())) b.textContent = `+ ${b.textContent.trim()}`;
        addRow.appendChild(b);
      });
    }
    // read-only header counter: people · hours
    const sel = [...crew.querySelectorAll(".play-seat-row select")].map((s) => s.value).filter(Boolean);
    const names = [...crew.querySelectorAll(".play-seat-row .person")].map((p) => p.textContent.trim()); // read-only view
    const ids = new Set(sel.length ? sel : names);
    const total = (crew.querySelector("#playCrew")?.textContent || crew.querySelector(".play-crew-foot b")?.textContent || "").trim().replace(/h$/, " h");
    d3fCount(crew.querySelector(".d3-bh"), ids.size ? `${ids.size} ${ids.size === 1 ? "person" : "people"}${total ? ` · ${total}` : ""}` : "");
  };
  pass();
  if (crew.dataset.d3fObs !== "1") {
    crew.dataset.d3fObs = "1";
    let busy = false;
    new MutationObserver(() => {
      if (busy) return;
      busy = true;
      requestAnimationFrame(() => {
        pass();
        busy = false;
      });
    }).observe(crew, { childList: true, subtree: true, characterData: true });
  }
  // empty MD seat: hidden row + "+ Add MD" in the add row
  const md = document.getElementById("stMotion");
  const mdRow = md?.closest(".play-seat-row");
  if (md && mdRow && !md.value && !md.disabled && !crew.querySelector(".d3-add-md")) {
    mdRow.closest(".play-seat")?.classList.add("d3-hide");
    const add = document.createElement("button");
    add.type = "button";
    add.className = "play-seat-add d3-add-md";
    add.textContent = "+ Add MD";
    add.addEventListener("click", () => {
      mdRow.closest(".play-seat")?.classList.remove("d3-hide");
      add.remove();
      md.focus();
      try {
        md.showPicker?.();
      } catch (_) {
        /* focus is enough */
      }
    });
    let addRow = crew.querySelector(":scope > .d3-add-row");
    if (!addRow) {
      addRow = document.createElement("div");
      addRow.className = "d3-add-row";
      const foot = crew.querySelector(":scope > .play-crew-foot");
      foot ? crew.insertBefore(addRow, foot) : crew.appendChild(addRow);
    }
    addRow.appendChild(add);
  }
  // footer label "Crew" → "Total" (text node only; "you 7h" and the numbers stay)
  const footLbl = crew.querySelector(":scope > .play-crew-foot > span:first-child");
  const tn = footLbl && [...footLbl.childNodes].find((n) => n.nodeType === 3 && n.textContent.trim());
  if (tn && tn.textContent.trim() === "Crew") tn.textContent = "Total ";
}

function paintCardD3Final(t) {
  const d = document.getElementById("drawer");
  if (!d || !t || !d.classList.contains("d3")) return;
  const body = d.querySelector(".drawer-body");
  if (!body) return;
  d3fCloseNote();
  const run = () => {
    d3fBlocks(body);
    d3fBrief(body);
    d3fNotes(body);
    d3fWorkflow(body, t);
    paintPhoneCardLinks(d);
  };
  run();
  d3fCrew(body);
  // notes / brief / workflow can re-render without openTask (new note, attach, edit) — re-apply
  if (body.dataset.d3fObs !== "1") {
    body.dataset.d3fObs = "1";
    let busy = false;
    new MutationObserver(() => {
      if (busy) return;
      busy = true;
      requestAnimationFrame(() => {
        const cur = window.__d3fTask;
        if (cur) {
          d3fBlocks(body);
          d3fBrief(body);
          d3fNotes(body);
          d3fWorkflow(body, cur);
        }
        busy = false;
      });
    }).observe(body, { childList: true, subtree: true });
  }
  window.__d3fTask = t;
}
window.paintCardD3Final = paintCardD3Final;

function openTask(id) {
  if (isClient()) return;
  if (state.openId && state.openId !== id && $("drawerBg")?.classList.contains("show") && !cardLeaveBypass) {
    if (deferCardLeave(() => openTask(id))) return;
  }
  closeStatusPop();
  closeWhoPop();
  if (state.cabinetsOpenId) {
    state.cabinetsOpenId = "";
    document.documentElement.classList.remove("cab-drawer-open");
  }
  const t = state.db.tasks.find((x) => x.id === id);
  if (!t) return;
  const taskClient = clientOf(t);
  if (taskClient && taskClient !== activeClientId() && !isClient()) {
    setBoardClient(taskClient);
    const wantDir = isPlayables(t) ? "playables" : "mgx";
    if (clientDirections(clientMeta(taskClient)).some((d) => d.id === wantDir)) {
      state.direction = wantDir;
      localStorage.setItem(DIR_KEY, wantDir);
    }
  }
  const keepFiles =
    state.openId === id
      ? [...($("drawer")?.querySelector(".notes-files")?.children || [])]
      : [];
  keepFiles.forEach((el) => el.remove());
  state.openId = id;
  state.openCard = t;
  state.cardOpenedStamp = cardRemoteStamp(t);
  state.cardStale = false;
  const mine = onMyPlayable(t);
  const canEdit = canOps() || canAssign() || mine;
  const lockedStatus =
    (t.studioStatus === "approve" || t.studioStatus === "closed" || t.studioStatus === "cancelled" || t.studioStatus === "paused") &&
    !canOps();
  const job = withUrgentCue(t, cardJob(t));
  const play = isPlayables(t);
  const performer = mine && (isDesigner() || isTeamLead() || isArtDirector() || isProgrammer());
  const canPaste = canPasteResult(t);
  const pt = isPlaytika(t);
  const assignHero = isTeamLead() && !t.assigneeId && !play && !pt;
  const mayAssign = play ? canAssignPlayable() : canAssign();
  const assignSelect = !play && mayAssign
    ? `<select id="stPerson">
        ${assignOptionsHtml(assignEntries(designers(), t, [t.assigneeId]), t.assigneeId, "— unassigned")}
      </select>`
    : personCell(t.assigneeId);
  const heroAssign = assignHero
    ? `<div class="field field-focus">
        <label>Who works this</label>
        ${assignSelect}
      </div>`
    : "";
  // Playtika puts the lead into Who · hours (like Playables), not a separate Who row.
  const showAssignee = !isPerformer() && !assignHero && !play && !pt;
  const whoAssign = showAssignee
    ? `<div class="who-assign"><label>Who works this</label>${mayAssign ? assignSelect : personCell(t.assigneeId)}</div>`
    : "";
  const opsUrgent = canMarkUrgent()
    ? `<div class="ops-item">
        <label>Flag</label>
        <button type="button" class="urgent-toggle${isUrgent(t) ? " is-on" : ""}" id="stUrgentBtn" aria-pressed="${isUrgent(t) ? "true" : "false"}">
          <span class="urgent-mark" aria-hidden="true">!</span> URGENT
        </button>
        <input type="hidden" id="stUrgent" value="${isUrgent(t) ? "1" : "0"}" />
      </div>`
    : "";
  const monthPick = canOps()
    ? `<div class="ops-item ops-fix-month"><label>Month</label>
        <select id="stMonth">${nearbyMonths()
          .map(
            (ym) =>
              `<option value="${escapeHtml(ym)}"${taskMonth(t) === ym ? " selected" : ""}${ym < calendarMonth() ? ' data-sub="past"' : ""}>${escapeHtml(monthLabel(ym))}</option>`,
          )
          .join("")}</select>
      </div>`
    : "";
  // Playtika: no SuperPlay-style Time/Shifts. Hours live in Who · hours.
  const opsTime = canEditTime() && !play && pt
    ? `<div class="ops-item"><label>Dead Line</label>
        <input id="stDeadline" type="date" value="${parseDeadlineIso(t.deadline)}" />
        </div>${monthPick}${opsUrgent}`
    : canEditTime() && !play
    ? `<div class="ops-item"><label>Shifts</label>
        <input id="stShifts" type="number" min="0" step="0.1" data-unit="h" value="${t.shifts ?? ""}" />
        <p class="status-hint" id="stHoursHint">${fmtHour(hoursFromShifts(t.shifts || 0))} h</p></div>
       <div class="ops-item"><label>Dead Line</label>
        <input id="stDeadline" type="date" value="${parseDeadlineIso(t.deadline)}" />
        </div>${monthPick}${opsUrgent}`
    : canEditTime() && play
      ? `<div class="ops-item"><label>Dead Line</label>
        <input id="stDeadline" type="date" value="${parseDeadlineIso(t.deadline)}" />
        </div>${monthPick}${opsUrgent}`
      : `${monthPick}${opsUrgent}`;
  const statusKeys = statusActions(t);
  const statusReceipt = statusLogHtml(t);
  const statusChrome = statusKeys.length
    ? `<div class="who-status">
        <label>Status</label>
        ${statusButtonsHtml(t, canEdit, lockedStatus)}
      </div>`
    : `<input type="hidden" id="stStatus" value="${escapeHtml(t.studioStatus || "new")}" />
      <p class="status-hint" id="stDoneHint" hidden></p>`;
  const whoBlock = whoAssign || statusKeys.length
    ? `<section class="who-block">
      ${whoAssign}
      ${statusChrome}
    </section>`
    : statusChrome;
  const st = STATUS[t.studioStatus] || STATUS.new;
  const sourceBlock = sourceHtml(t);
  const resultBlock = resultHtml(t, performer, canPaste);
  const phone = isPhone();
  const hoursBlock = play
    ? playableHoursHtml(t, canEditPlayableCrew())
    : pt
      ? playtikaHoursHtml(t, canEditHelp() || mayAssign || canOps())
      : helpSplitHtml(t, canEditHelp());
  const moneyBlock = slotomaniaMoneyHtml(t);
  const ioStack = sourceBlock || resultBlock ? `<div class="io-stack">${sourceBlock}${resultBlock}</div>` : "";
  const assignStack = `${whoBlock}${hoursBlock}${moneyBlock}`;
  // Brief first (then notes, then storyboard/result, then Who/hours). No phone hoists.
  const stickyOps = [
    canOps() && isPlaytika(t) && !isPlayables(t) && t.studioStatus === "preview"
      ? `<button type="button" class="btn primary" id="finalizeOne">Finalize · MD</button>`
      : "",
    canOps() && isSendable(t) ? `<button type="button" class="btn green" id="exportOne">Send this to client</button>` : "",
  ]
    .filter(Boolean)
    .join("");
  const moreItems = [
    canOps() && t.studioStatus !== "closed" ? `<button type="button" class="drawer-more-item" id="closeOne">Mark Closed</button>` : "",
    canOps() && isDeletableTask(t) ? `<button type="button" class="drawer-more-item danger" id="deleteTask">Delete</button>` : "",
  ].filter(Boolean);
  const moreMenu = moreItems.length
    ? `<div class="drawer-more">
        <button type="button" class="btn ghost" id="drawerMore" aria-haspopup="true" aria-expanded="false">More ⋯</button>
        <div class="drawer-more-pop" id="drawerMorePop" hidden>${moreItems.join("")}</div>
      </div>`
    : "";
  const bodyOps = [
    canOps() && isClientCopyable(t) ? `<button type="button" class="btn" id="copyOne">Copy for client</button>` : "",
  ]
    .filter(Boolean)
    .join("");
  const opsMain = [moreMenu, stickyOps, bodyOps].filter(Boolean).join("");
  const handLabel = handoffLabel(t);
  const handReady =
    handLabel === "SFX in"
      ? true
      : handLabel === "Send to DEV"
        ? Boolean(hrefOf(t.sequenceUrl || ""))
        : Boolean(
            hrefOf(
              isPlayables(t) && playableInHtml(t) ? playableHtmlUrl(t) : t.resultUrl || t.htmlUrl || "",
            ),
          );
  const endActions = handLabel
    ? `<button type="button" class="btn green card-save" id="handOff" ${handReady ? "" : "disabled"}>${escapeHtml(handLabel)}</button>`
    : hidePerformerSave(t)
      ? ""
      : canEdit || canOps()
        ? `<button type="button" class="btn ghost" id="cancelTask" disabled>Cancel</button>
        <button type="button" class="btn primary card-save" id="saveTask" disabled>Save</button>`
        : "";
  const cardParts = pipeTaskParts(t);
  const cardCode = cardParts.code || (String(t.name || "").match(/^(\d{2,4})[-_]/) || [])[1] || "";
  const cardLine = isPlayables(t) ? "Playables" : "MGX";
  const cardKicker = [cardCode, clientMeta(taskClient || activeClientId()).label, cardLine].filter(Boolean).join(" · ");
  const shownName = phone ? phoneShortTitle(t) : t.name || cardParts.title;
  const titleHtml = canOps()
    ? `<h2 class="task-name-display" id="stNameDisplay" data-tip="Click to edit" tabindex="0">${escapeHtml(shownName)}</h2>
      ${phone ? `<p class="drawer-full-name">${escapeHtml(t.name || "")}</p>` : ""}
      <input id="stName" class="task-name-edit" value="${escapeHtml(t.name)}" spellcheck="false" aria-label="Project name" hidden />`
    : `<h2>${escapeHtml(shownName)}</h2>${phone ? `<p class="drawer-full-name">${escapeHtml(t.name || "")}</p>` : ""}`;
  const due = deadlineMark(t);
  const dueBits = String(due.iso || "").match(/^(\d{4})-(\d{2})-(\d{2})/);
  const dueMonths = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const dueDayLabel = dueBits ? dueLine(t).text : due.label || "—";
  const billedH = play ? playableDeskTotal(t) : hoursOf(t);
  const crewH = play ? playableCrewTotal(t) : Number(t.hours) || 0;
  const whoFaces = whoIds(t).map((id) => whoFaceHtml(id, whoGroup(whoIds(t)))).join("");
  const metaBits = [
    phone
      ? ""
      : `<button type="button" id="stMetaStatus" class="pill ${statusPillClass(t)} status-pop-btn" data-id="${escapeHtml(t.id)}" data-status-pop="1">${statusText(t.studioStatus || "new", t)}</button>`,
    isUrgent(t) ? `<span class="urgent-flag">${urgentMark(t)} Urgent</span>` : "",
    `<span class="meta-stat${dueLine(t).cls === "late" || dueLine(t).cls === "soon" ? " is-late" : ""}">${dueLine(t).cls === "late" || dueLine(t).cls === "soon" ? `<i class="late-dot" aria-hidden="true"></i>` : ""}${escapeHtml(dueDayLabel)}</span>`,
  ]
    .filter(Boolean)
    .join(" ");
  const phoneCanSave = phone && (canEdit || canOps()) && !handLabel && !hidePerformerSave(t);
  $("drawer").innerHTML = `
    ${phone ? `<div class="lg-sheet-grab phone-card-grab" aria-hidden="true"><i class="lg-sheet-bar"></i></div>` : ""}
    <div class="drawer-nav${phone ? " lg-sheet-head" : ""}">
      ${phone ? "" : `<button type="button" class="drawer-x" id="closeCard" aria-label="Close">×</button>`}
      <strong>${phone ? escapeHtml(phoneShortTitle(t)) : "Task"}</strong>
      ${phone ? `<span class="lg-sheet-hint">swipe down to close</span>` : ""}
      <button type="button" class="drawer-nav-save" id="saveTaskNav" hidden>Save</button>
    </div>
    ${phone ? `<div class="lg-sheet-body">` : ""}
    <div class="drawer-head">
      <p class="drawer-kicker">${escapeHtml(cardKicker)}</p>
      <span class="pill line-${escapeHtml(taskLine(t) || t.line || "")} drawer-line-tag">${escapeHtml(taskLine(t) || t.line || "")}</span>
      ${titleHtml}
    </div>
    <div class="meta drawer-meta-strip">${metaBits}</div>
    ${historyStripHtml(t)}
    ${!phone && stickyOps ? `<div class="drawer-send">${stickyOps}</div>` : ""}
    <p class="card-watch" id="cardWatch" hidden></p>
    <div class="drawer-body">
    <div class="card-job tone-${job.tone}${isBoardActive(t) ? " is-turn" : " is-wait"}">
      ${jobBadgeHtml(me())}
      <div>
        <strong>${escapeHtml(job.title)}</strong>
        ${job.body ? `<p>${escapeHtml(job.body)}</p>` : ""}
        ${clientCue(t) && job.tone === "fix" ? `<p class="client-cue">${escapeHtml(clientCue(t))}</p>` : ""}
      </div>
    </div>
    ${heroAssign}
    ${pinHtml(t)}
    ${notesHtml(t)}
    ${ioStack}
    ${assignStack}
    ${opsTime ? `<div class="card-ops">${opsTime}</div>` : ""}
    ${statusReceipt ? `<section class="status-history">${statusReceipt}</section>` : ""}
    ${phone && moreItems.length ? `<div class="card-ops-actions">${moreItems.join("")}</div>` : ""}
    </div>
    <div class="drawer-actions">
      ${phone ? (stickyOps || (handLabel ? endActions : "") ? `<div class="drawer-actions-main">${stickyOps}${handLabel ? endActions : ""}</div>` : "") : `<div class="drawer-actions-main">${[
        canOps() && isClientCopyable(t) ? `<button type="button" class="btn" id="copyOne">Copy for client</button>` : "",
        canOps() && t.studioStatus !== "closed" ? `<button type="button" class="btn ghost" id="closeOne">Mark Closed</button>` : "",
        canOps() && isDeletableTask(t) ? `<button type="button" class="btn ghost drawer-del" id="deleteTask">Delete</button>` : "",
      ].filter(Boolean).join("")}</div>`}
      <div class="drawer-actions-end">
        <span class="unsaved-label" id="unsavedLabel" hidden>Unsaved changes</span>
        <span class="save-wait" id="saveWait" hidden></span>
        ${phone ? "" : endActions}
      </div>
    </div>
    ${phone ? `</div>` : ""}
    ${
      phone
        ? `<div class="phone-card-bar">
        <div class="phone-card-idle">
          <button type="button" class="pill ${statusPillClass(t)} phone-card-status-btn" id="stMetaStatus" data-id="${escapeHtml(t.id)}" data-status-pop="1">${escapeHtml(statusMark(t).label)} ▾</button>
          ${canOps() && isClientCopyable(t) ? `<button type="button" class="btn" id="copyOne">Copy for client</button>` : ""}
        </div>
        <div class="phone-card-dirty">
          <span class="phone-card-unsaved">Unsaved changes</span>
          ${phoneCanSave ? `<button type="button" class="btn ghost" id="cancelTask">Cancel</button><button type="button" class="btn primary card-save" id="saveTask">Save</button>` : ""}
        </div>
      </div>`
        : ""
    }
  `;
  if (keepFiles.length) {
    const grid = ensureNotesFilesGrid();
    const have = new Set(
      keepFiles.map((el) => el.getAttribute("data-video-id") || "").filter(Boolean),
    );
    const extra = [...grid.children].filter((el) => {
      const vid = el.getAttribute("data-video-id") || "";
      return vid && !have.has(vid);
    });
    grid.replaceChildren(...keepFiles, ...extra);
  }
  bindCardVideoButtons();
  function bindPhoneFold(btnId, rootId) {
    const btn = $(btnId);
    const root = $(rootId);
    if (!btn || !root) return;
    btn.addEventListener("click", (e) => {
      if (e.target.closest("a")) return;
      const open = root.classList.contains("is-folded");
      root.classList.toggle("is-folded", !open);
      btn.setAttribute("aria-expanded", open ? "true" : "false");
      const cue = btn.querySelector(".pin-fold-cue");
      if (cue) cue.textContent = open ? "Hide" : "Show";
      if (open && rootId === "pinFold") $("stBrief")?.focus();
    });
  }
  bindPhoneFold("pinFoldBtn", "pinFold");
  bindPhoneFold("notesFoldBtn", "notesFold");
  const pendingShots = [];
  const MAX_COMMENT_FILE = 8 * 1024 * 1024;
  function cardFieldKey(el, index) {
    if (el.id) return el.id;
    const row = el.closest(".play-split-row, .help-row, .pt-person, .play-seat-row");
    const role = el.dataset.field || (el.matches("select") ? "person" : el.type === "number" || el.dataset.unit ? "hours" : el.type || "value");
    if (row) {
      const kind = row.dataset.kind || row.dataset.role || (row.classList.contains("play-split-row") ? "split" : row.classList.contains("pt-person") ? "pt" : "help");
      const slot = row.parentElement ? [...row.parentElement.children].indexOf(row) : index;
      const personId = row.querySelector("select")?.value || "";
      return `${kind}:${slot}:${personId}:${role}`;
    }
    if (el.dataset.field) return el.dataset.field;
    return `field:${index}:${role}`;
  }
  function cardFormSkip(el) {
    if (!el || el.type === "file" || el.type === "hidden" || el.readOnly || el.disabled) return true;
    if (el.id === "stComment" || el.id === "stMonth" || el.id === "stUrgent" || el.id === "stStatus") return true;
    if (el.classList.contains("link-row-input") || el.closest(".link-row")) return true;
    if (el.id === "stHtml" || el.id === "stResult" || el.id === "stSequence") return true;
    return false;
  }
  function cardFingerprint() {
    const d = $("drawer");
    if (!d) return "";
    const vals = [...d.querySelectorAll("input, textarea, select")]
      .filter((el) => !cardFormSkip(el))
      .map((el, index) => `${cardFieldKey(el, index)}=${el.type === "checkbox" ? (el.checked ? "1" : "0") : el.value}`)
      .sort();
    return JSON.stringify({
      vals,
      splits: d.querySelectorAll(".help-row, .play-split-row").length,
    });
  }
  let cardBaseline = "";
  function noteDraft() {
    return Boolean(String($("stComment")?.value || "").trim() || pendingShots.length);
  }
  function briefDraft() {
    return canOps() && String($("stBrief")?.value ?? "") !== String(t.brief || "");
  }
  function refreshSendNote() {
    setIdleEnabled($("sendNote"), noteDraft());
  }
  function refreshSendBrief() {
    setIdleEnabled($("sendBrief"), briefDraft());
  }
  function refreshCardSave() {
    const dirty = cardFingerprint() !== cardBaseline;
    const btn = $("saveTask");
    const cancel = $("cancelTask");
    setIdleEnabled(btn, dirty);
    setIdleEnabled(cancel, dirty);
    btn?.classList.toggle("is-ready", dirty);
    const navSave = $("saveTaskNav");
    if (navSave) {
      navSave.disabled = !dirty;
      navSave.hidden = isPhone() || !dirty;
    }
    const label = $("unsavedLabel");
    if (label) label.hidden = !dirty;
    $("drawer")?.classList.toggle("is-dirty", dirty);
  }
  let linkTimer = 0;
  const savePerformerLink = () => {
    if (state.openId && state.openId !== t.id) return Promise.resolve();
    const patch = { role: me().role };
    if ($("stHtml")) {
      const url = String($("stHtml").value || "").trim();
      if (url !== String(t.htmlUrl || "").trim()) patch.htmlUrl = url;
    }
    if ($("stResult")) {
      const url = String($("stResult").value || "").trim();
      // HTML-loop cards show playableHtmlUrl in this field, which can differ from resultUrl.
      const storedResult = isPlayables(t) && playableInHtml(t)
        ? String(playableHtmlUrl(t) || "").trim()
        : String(t.resultUrl || "").trim();
      const resultEdited = url !== storedResult;
      if (resultEdited) patch.resultUrl = url;
      // Copy into htmlUrl only after a real edit, and only when htmlUrl would change.
      if (resultEdited && isPlayables(t) && playableInHtml(t) && url !== String(t.htmlUrl || "").trim()) {
        patch.htmlUrl = url;
      }
    }
    if ($("stSequence") && canPasteSequence(t)) {
      const url = String($("stSequence").value || "").trim();
      if (url !== String(t.sequenceUrl || "").trim()) patch.sequenceUrl = url;
    }
    if (!("htmlUrl" in patch) && !("resultUrl" in patch) && !("sequenceUrl" in patch)) return Promise.resolve();
    const prev = {
      htmlUrl: t.htmlUrl || "",
      resultUrl: t.resultUrl || "",
      sequenceUrl: t.sequenceUrl || "",
    };
    return updateTask(t.id, patch, {
      quiet: true,
      stay: true,
      toast: "",
    }).then((ok) => {
      if (ok === false) return false;
      if (patch.htmlUrl != null) t.htmlUrl = patch.htmlUrl;
      if (patch.resultUrl != null) t.resultUrl = patch.resultUrl;
      if (patch.sequenceUrl != null) t.sequenceUrl = patch.sequenceUrl;
      refreshCardSave();
      toastSaved(() => undoLinkPatch(t.id, prev, patch));
      return true;
    }).catch(() => {
      toast("Could not save link", { feel: "err" });
      return false;
    });
  };
  state.flushPerformerLink = savePerformerLink;
  function refreshCardActions() {
    refreshSendNote();
    refreshSendBrief();
    refreshCardSave();
    if (!$("stHtml") && !$("stResult") && !$("stSequence")) return;
    clearTimeout(linkTimer);
    linkTimer = setTimeout(savePerformerLink, 400);
    state.linkSaveTimer = linkTimer;
  }
  state.noteDraft = noteDraft;
  state.cardChanged = () => Boolean($("drawer")) && cardFingerprint() !== cardBaseline;
  state.cardDirty = () => Boolean(state.cardChanged?.());
  state.revertCardForm = () => {
    const note = $("stComment")?.value || "";
    cardLeaveBypass = true;
    openTask(t.id);
    cardLeaveBypass = false;
    if ($("stComment") && note) {
      $("stComment").value = note;
      $("stComment").dispatchEvent(new Event("input", { bubbles: true }));
    }
  };
  function renderPendingShots() {
    const box = $("stCommentShots");
    if (!box) return;
    box.innerHTML = pendingShots
      .map((s, i) => {
        const face = s.kind === "image" && s.data
          ? `<img src="${s.data}" alt="" />`
          : `<span class="notes-pending-file">${escapeHtml(s.name || "file")}</span>`;
        return `<button type="button" class="notes-pending" data-i="${i}" aria-label="Remove file">
          ${face}
          <span class="notes-pending-x" aria-hidden="true">×</span>
        </button>`;
      })
      .join("");
    box.querySelectorAll(".notes-pending").forEach((btn) => {
      btn.addEventListener("click", () => {
        pendingShots.splice(Number(btn.dataset.i), 1);
        renderPendingShots();
      });
    });
    refreshCardActions();
  }
  function readCommentFile(file) {
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () =>
        resolve({
          name: file.name,
          mime: file.type || "",
          data: reader.result,
          kind: isImageFile(file) ? "image" : "file",
        });
      reader.onerror = () => reject(new Error("could not read file"));
      reader.readAsDataURL(file);
    });
  }
  async function addCommentFiles(files) {
    for (const file of files || []) {
      if (!(isImageFile(file) || isDocFile(file) || isVideoFile(file))) {
        toast("Use an image, video, or a document");
        continue;
      }
      if (file.size > MAX_COMMENT_FILE) {
        toast(`${file.name} is over 8 MB for a client note`);
        continue;
      }
      if (pendingShots.length >= 8) {
        toast("Up to 8 files on one note");
        break;
      }
      try {
        pendingShots.push(await readCommentFile(file));
      } catch {
        toast(`Could not read ${file.name}`);
      }
    }
    renderPendingShots();
  }
  function isImageFile(file) {
    const type = String(file?.type || "");
    const name = String(file?.name || "");
    return type.startsWith("image/") || /\.(png|jpe?g|gif|webp|bmp)$/i.test(name);
  }
  function isVideoFile(file) {
    const type = String(file?.type || "");
    const name = String(file?.name || "");
    return type.startsWith("video/") || /\.(mp4|mov|webm|m4v)$/i.test(name);
  }
  function isDocFile(file) {
    return /\.(pdf|docx?|xlsx?|pptx?|zip|txt|csv|rtf|odt)$/i.test(file?.name || "");
  }
  function liveFileCount() {
    const saved = Array.isArray(t.videos) ? t.videos.length : 0;
    const uploading = $("drawer")?.querySelectorAll(".is-uploading").length || 0;
    return saved + uploading;
  }
  async function addPendingFiles(files) {
    const drive = [];
    for (const file of files || []) {
      if (isImageFile(file) || isVideoFile(file) || isDocFile(file)) drive.push(file);
      else toast("Use an image, video, or a document");
    }
    if (drive.length) await queueDriveUploads(drive);
  }
  let noteBusy = false;
  let noteLoop = isPlayables(t) ? defaultNoteLoop(t) : "";
  function paintNoteLoop() {
    document.querySelectorAll(".notes-loop-btn").forEach((btn) => {
      const on = btn.dataset.loop === noteLoop;
      btn.classList.toggle("is-on", on);
      btn.setAttribute("aria-pressed", on ? "true" : "false");
    });
  }
  document.querySelectorAll(".notes-loop-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const loop = btn.dataset.loop;
      noteLoop = loop === "html" || loop === "both" ? loop : "art";
      paintNoteLoop();
    });
  });
  paintNoteLoop();
  const canWriteNote = canWriteNotes();
  const mentionPicked = new Set();
  async function postClientNote({ reopen } = { reopen: true }) {
    const body = String($("stComment")?.value || "").trim();
    const toIds = [...new Set([...parseNoteMentionIds(body, t), ...mentionPicked])];
    if (!body && !pendingShots.length) return true;
    if (!canWriteNote) {
      if (!toIds.length) {
        toast("Type @ and pick someone to ping");
        return false;
      }
      const out = await api("/api/tasks/ping", {
        id: t.id,
        toIds,
        body,
        actorId: me().id,
        role: me().role,
      });
      if (out.error || !out.state) {
        toast(out.error || "Could not ping");
        return false;
      }
      mentionPicked.clear();
      applyState(out.state, { render: reopen !== false });
      if (reopen) openTask(t.id);
      else if ($("stComment")) $("stComment").value = "";
      return true;
    }
    const rawBytes = pendingShots.reduce((n, s) => n + String(s.data || "").length, 0);
    if (rawBytes > MAX_NOTE_BYTES) {
      toast(noteError("payload too large"), 5000);
      return false;
    }
    const out = await api(
      "/api/tasks/comment",
      {
        id: t.id,
        body,
        loop: isPlayables(t) ? noteLoop : "",
        toIds,
        attachments: pendingShots.map((s) => ({ name: s.name, mime: s.mime, data: s.data })),
        actorId: me().id,
        role: me().role,
      },
      { timeout: 90000 },
    );
    if (out.error || !out.state) {
      toast(noteError(out.error), 5000);
      return false;
    }
    const sentId = String(out.comment?.id || "").trim();
    pendingShots.length = 0;
    mentionPicked.clear();
    applyState(out.state, { render: reopen !== false });
    const bounced = isPlayables(out.task) && playableStatusKey(out.task) === "revision" && playableStatusKey(t) !== "revision";
    if (out.drive && out.drive.ok === false) toast(`Note on the card. Drive: ${out.drive.error}`, 6000);
    else if (bounced) {
      const loop = commentLoopKey(out.comment, out.task) || (playableBothFix(out.task) ? "both" : playableInHtml(out.task) ? "html" : "art");
      toast(
        loop === "both"
          ? "Need Fixing · Art/HTML · note on the card"
          : loop === "html"
            ? "Need Fixing · HTML · note on the card"
            : "Need Fixing · Art · note on the card"
      );
    }
    if (reopen) openTask(t.id);
    else {
      if ($("stComment")) $("stComment").value = "";
      renderPendingShots();
    }
    if (!bounced) {
      toastSaved(sentId ? async () => {
        const undone = await api("/api/tasks/comment", {
          id: t.id,
          deleteId: sentId,
          actorId: me().id,
          role: me().role,
        });
        if (undone.error || !undone.state) {
          toast(undone.error || "Could not undo", 5000);
          return;
        }
        applyState(undone.state, { render: false });
        if (state.openId === t.id && !(typeof state.cardChanged === "function" && state.cardChanged())) openTask(t.id);
        toast("Undone");
      } : null);
    }
    return true;
  }
  async function flushNote(opts = {}) {
    if (noteBusy) return true;
    if (!noteDraft()) return true;
    noteBusy = true;
    try {
      return await postClientNote({ reopen: true, ...opts });
    } finally {
      noteBusy = false;
    }
  }
  state.flushNote = flushNote;
  $("sendNote")?.addEventListener("click", () => {
    if ($("sendNote")?.disabled) return;
    flushNote();
  });
  const noteMentions = bindAtMentions({
    input: $("stComment"),
    menu: $("stMentionMenu"),
    task: t,
    picked: mentionPicked,
  });
  $("stComment")?.addEventListener("keydown", (e) => {
    // Enter = new paragraph. ⌘/Ctrl+Enter sends when the @ menu is closed.
    if (!$("stMentionMenu")?.hidden) return;
    if (e.key !== "Enter" || !(e.metaKey || e.ctrlKey)) return;
    e.preventDefault();
    if (noteDraft()) flushNote();
  });
  const briefMentions = bindAtMentions({
    input: $("stBrief"),
    menu: $("stBriefMentionMenu"),
    task: t,
    picked: new Set(),
  });
  $("sendBrief")?.addEventListener("click", async () => {
    if ($("sendBrief")?.disabled || !briefDraft()) return;
    await commitCard();
  });
  $("stCommentFiles")?.addEventListener("change", async (e) => {
    await addCommentFiles([...e.target.files]);
    e.target.value = "";
  });
  $("stBriefFiles")?.addEventListener("change", async (e) => {
    await addPendingFiles([...e.target.files]);
    e.target.value = "";
  });
  function startUploadTile({ name, poster, video, image }) {
    const grid = ensureNotesFilesGrid();
    const el = document.createElement("div");
    const label = escapeHtml(name || "file");
    const photo = Boolean(video || image);
    el.className = photo ? `card-video is-uploading${image ? " is-image" : ""}` : `notes-file ${fileKindClass(name)} is-uploading`;
    el.setAttribute("data-file-name", name || "");
    if (photo) {
      const face = poster?.data
        ? `<img src="${poster.data}" alt="">`
        : `<span class="card-video-fallback">${label}</span>`;
      el.innerHTML = `<a class="card-video-play">
          ${face}
          <span class="card-video-icon notes-upload-spin" aria-hidden="true"></span>
          <span class="notes-upload-pct"></span>
        </a>
        <div class="notes-upload-bar is-wait" role="progressbar" aria-valuemin="0" aria-valuemax="100" aria-valuenow="0"><span></span></div>
        <p class="card-video-name">Waiting · ${label}</p>`;
    } else {
      const ext = escapeHtml(fileExtOf(name).slice(0, 4));
      el.innerHTML = `<a class="notes-file-link">
          <span class="notes-file-face">
            <span class="notes-file-ext">${ext}</span>
            <span class="card-video-icon notes-upload-spin" aria-hidden="true"></span>
            <span class="notes-upload-pct"></span>
          </span>
        </a>
        <div class="notes-upload-bar is-wait" role="progressbar" aria-valuemin="0" aria-valuemax="100" aria-valuenow="0"><span></span></div>
        <p class="notes-file-name">Waiting · ${label}</p>`;
    }
    grid.appendChild(el);
    refreshCardActions();
    const bar = el.querySelector(".notes-upload-bar");
    const fill = bar?.querySelector("span");
    const status = el.querySelector(".card-video-name, .notes-file-name");
    const pctLabel = el.querySelector(".notes-upload-pct");
    const spin = el.querySelector(".notes-upload-spin");
    return {
      el,
      setPoster(shot) {
        if (!shot?.data) return;
        const play = el.querySelector(".card-video-play");
        if (!play) return;
        const img = play.querySelector("img");
        if (img) img.src = shot.data;
        else {
          play.querySelector(".card-video-fallback")?.remove();
          play.insertAdjacentHTML("afterbegin", `<img src="${shot.data}" alt="">`);
        }
      },
      setBusy(labelText) {
        bar?.classList.add("is-wait");
        if (fill) fill.style.width = "40%";
        if (bar) bar.setAttribute("aria-valuenow", "0");
        if (pctLabel) {
          pctLabel.textContent = "";
          pctLabel.classList.remove("is-on");
        }
        spin?.classList.remove("is-off");
        if (status) status.textContent = labelText || `Uploading · ${name}`;
      },
      setProgress(pct, labelText) {
        const n = Math.max(0, Math.min(100, Math.round(pct || 0)));
        const shown = Math.min(99, n);
        if (shown <= 0) {
          this.setBusy(labelText);
          return;
        }
        bar?.classList.remove("is-wait");
        if (fill) fill.style.width = `${shown}%`;
        if (bar) bar.setAttribute("aria-valuenow", String(shown));
        if (pctLabel) {
          pctLabel.textContent = `${shown}%`;
          pctLabel.classList.add("is-on");
        }
        spin?.classList.add("is-off");
        if (status) status.textContent = labelText || `Uploading ${shown}% · ${name}`;
      },
      setError(msg) {
        el.classList.add("is-error");
        el.classList.remove("is-uploading");
        if (status) status.textContent = msg || "Upload failed";
        refreshCardActions();
      },
      finish(row) {
        el.classList.remove("is-uploading", "is-error");
        el.dataset.videoId = row?.id || "";
        bar?.remove();
        pctLabel?.remove();
        spin?.remove();
        const href = String(row?.driveUrl || "").trim();
        const link = el.querySelector(".card-video-play, .notes-file-link");
        if (link && href) {
          link.setAttribute("href", href);
          link.setAttribute("target", "_blank");
          link.setAttribute("rel", "noopener noreferrer");
        }
        if (status) status.textContent = row?.name || name;
        if (video && !el.querySelector(".card-video-icon")) {
          el.querySelector(".card-video-play")?.insertAdjacentHTML(
            "beforeend",
            `<span class="card-video-icon" aria-hidden="true">▶</span>`,
          );
        }
        if (canWriteNotes() && !el.querySelector("[data-del-video]")) {
          const btn = document.createElement("button");
          btn.type = "button";
          btn.className = "card-video-del";
          btn.setAttribute("data-del-video", row?.id || "");
          btn.dataset.boundDel = "1";
          btn.setAttribute("aria-label", "Remove file");
          btn.textContent = "×";
          btn.addEventListener("click", (e) => {
            e.preventDefault();
            e.stopPropagation();
            deleteCardVideo(el.getAttribute("data-video-id") || "");
          });
          el.appendChild(btn);
        }
        const poster = drivePoster(row);
        const img = el.querySelector(".card-video-play img");
        if (poster && img) {
          const prev = img.src;
          const probe = new Image();
          probe.onload = () => {
            img.src = poster;
            if (prev.startsWith("blob:")) URL.revokeObjectURL(prev);
          };
          probe.src = poster;
        }
        refreshCardActions();
      },
    };
  }
  async function runPool(items, limit, worker) {
    const queue = [...items];
    const n = Math.max(1, Math.min(limit, queue.length));
    await Promise.all(
      Array.from({ length: n }, async () => {
        while (queue.length) {
          const item = queue.shift();
          if (item) await worker(item);
        }
      }),
    );
  }
  async function watchDriveProgress(uploadId, tile, size) {
    const tick = { stop: false };
    const loop = (async () => {
      while (!tick.stop) {
        const out = await api(`/api/tasks/video/progress?uploadId=${encodeURIComponent(uploadId)}`);
        if (tick.stop) break;
        const total = Number(out?.size) || size || 0;
        const sent = Number(out?.sent) || 0;
        if (total && sent > 0) {
          tile.setProgress(Math.min(99, Math.round((sent / total) * 100)));
        }
        await new Promise((resolve) => setTimeout(resolve, 280));
      }
    })();
    return {
      stop() {
        tick.stop = true;
      },
      done: loop,
    };
  }
  function putDriveSession(url, file, onProgress) {
    return new Promise((resolve) => {
      const xhr = new XMLHttpRequest();
      xhr.open("PUT", url);
      xhr.timeout = 600000;
      xhr.responseType = "text";
      xhr.setRequestHeader("Content-Type", file.type || "application/octet-stream");
      if (onProgress && xhr.upload) {
        xhr.upload.onprogress = (e) => {
          const max = e.lengthComputable ? e.total : file.size;
          onProgress(e.loaded, max);
        };
      }
      xhr.onload = () => {
        if (xhr.status < 200 || xhr.status >= 300) {
          resolve({ error: `Drive ${xhr.status}` });
          return;
        }
        let data = {};
        try {
          data = JSON.parse(xhr.responseText || "{}");
        } catch {
          data = {};
        }
        resolve({ ok: true, file: data });
      };
      xhr.onerror = () => resolve({ error: "cors" });
      xhr.ontimeout = () => resolve({ error: "timed out" });
      xhr.send(file);
    });
  }
  async function pipeFileThroughBoard(uploadId, file, tile, size) {
    const watch = await watchDriveProgress(uploadId, tile, size);
    const out = await xhrSend(`/api/tasks/video/bytes?uploadId=${encodeURIComponent(uploadId)}`, {
      body: file,
      timeout: 600000,
      onProgress: (loaded, total) => {
        const max = total || size;
        const pct = max ? Math.min(99, Math.round((loaded / max) * 100)) : 0;
        if (loaded > 0 && pct > 0) tile.setProgress(Math.max(pct, 1));
      },
    });
    watch.stop();
    return out;
  }
  async function addCardDriveFile(job) {
    const { file, video, tile } = job;
    tile.setBusy(`Uploading · ${file.name}`);
    const start = await xhrSend("/api/tasks/video/start", {
      json: {
        id: t.id,
        name: file.name,
        mime: file.type || "",
        size: file.size,
        poster: job.video ? job.poster || null : null,
        actorId: me().id,
        role: me().role,
      },
      timeout: 60000,
    });
    if (start.error || !start.uploadId) {
      if (job.previewUrl) URL.revokeObjectURL(job.previewUrl);
      tile.setError(videoError(start.error));
      return false;
    }
    const size = Number(file.size) || 0;
    let out = { error: "Drive file missing" };
    // File already lives in the project folder — link it, never upload a twin.
    if (start.existing && start.driveId) {
      tile.setProgress(100, `Linked · ${file.name}`);
      out = await xhrSend("/api/tasks/video/finish", {
        json: {
          uploadId: start.uploadId,
          driveId: start.driveId,
          actorId: me().id,
          role: me().role,
        },
        timeout: 60000,
      });
    } else {
      tile.setBusy(`Uploading · ${file.name}`);
      const mark = (loaded, total) => {
        const max = total || size;
        const pct = max ? Math.min(99, Math.round((loaded / max) * 100)) : 0;
        if (loaded > 0 && pct > 0) tile.setProgress(Math.max(pct, 1));
      };
      if (start.sessionUrl) {
        const put = await putDriveSession(start.sessionUrl, file, mark);
        const driveId = String(put.file?.id || "").trim();
        if (put.ok && driveId) {
          out = await xhrSend("/api/tasks/video/finish", {
            json: {
              uploadId: start.uploadId,
              driveId,
              actorId: me().id,
              role: me().role,
            },
            timeout: 60000,
          });
        } else if (!put.ok) {
          out = await pipeFileThroughBoard(start.uploadId, file, tile, size);
        }
      } else {
        out = await pipeFileThroughBoard(start.uploadId, file, tile, size);
      }
    }
    if (out.error || !out.state) {
      if (job.previewUrl) URL.revokeObjectURL(job.previewUrl);
      tile.setError(videoError(out.error));
      return false;
    }
    applyState(out.state, { render: false });
    const fresh = state.db?.tasks?.find((row) => row.id === t.id);
    if (fresh) Object.assign(t, fresh);
    const row = out.video || (t.videos || []).slice(-1)[0];
    if (row) tile.finish(row);
    else tile.setError("Upload finished, refresh the card");
    if (row?.id) {
      const addedId = row.id;
      toastSaved(async () => {
        const undone = await api("/api/tasks/video/delete", {
          id: t.id,
          videoId: addedId,
          actorId: me().id,
          role: me().role,
        });
        if (undone.error || !undone.state) {
          toast(undone.error || "Could not undo", 5000);
          return;
        }
        applyState(undone.state, { render: false });
        $("drawer")?.querySelector(`[data-video-id="${CSS.escape(addedId)}"]`)?.remove();
        toast("Undone");
      });
    } else if (start.existing) toast("Linked existing file from Drive — no duplicate upload");
    return true;
  }
  async function queueDriveUploads(files) {
    if (!canWriteNotes()) return;
    const jobs = [];
    for (const file of files) {
      if (file.size > 500 * 1024 * 1024) {
        toast(`${file.name} is over 500 MB`);
        continue;
      }
      if (liveFileCount() >= 8) {
        toast("Up to 8 files on one card");
        break;
      }
      const video = isVideoFile(file);
      const image = isImageFile(file);
      const previewUrl = image ? URL.createObjectURL(file) : "";
      jobs.push({
        file,
        video,
        image,
        poster: null,
        previewUrl,
        tile: startUploadTile({
          name: file.name,
          poster: previewUrl ? { data: previewUrl } : null,
          video,
          image,
        }),
      });
    }
    if (!jobs.length) return;
    await Promise.all(
      jobs.map(async (job) => {
        if (!job.video) return;
        job.poster = await videoPoster(job.file);
        job.tile.setPoster(job.poster);
      }),
    );
    let ok = 0;
    await runPool(jobs, 3, async (job) => {
      if (await addCardDriveFile(job)) ok += 1;
    });
  }
  $("stComment")?.addEventListener("paste", async (e) => {
    const files = [];
    for (const item of e.clipboardData?.items || []) {
      if (String(item.type || "").startsWith("image/")) {
        const file = item.getAsFile();
        if (file) files.push(file);
      }
    }
    if (!files.length) return;
    e.preventDefault();
    const text = e.clipboardData.getData("text/plain");
    if (text && $("stComment")) {
      const el = $("stComment");
      const start = el.selectionStart ?? el.value.length;
      const end = el.selectionEnd ?? start;
      el.value = el.value.slice(0, start) + text + el.value.slice(end);
    }
    await addCommentFiles(files);
  });
  [
    ["stCommentBox", addCommentFiles],
    ["stBriefBox", addPendingFiles],
  ].forEach(([id, add]) => {
    const dropBox = $(id);
    if (!dropBox) return;
    dropBox.addEventListener("dragover", (e) => {
      e.preventDefault();
      dropBox.classList.add("is-drop");
    });
    dropBox.addEventListener("dragleave", () => dropBox.classList.remove("is-drop"));
    dropBox.addEventListener("drop", async (e) => {
      e.preventDefault();
      dropBox.classList.remove("is-drop");
      await add([...(e.dataTransfer?.files || [])]);
    });
  });
  $("stMonth")?.addEventListener("change", async (e) => {
    const ym = String(e.target.value || "");
    const cur = taskMonth(t);
    if (!ym || ym === cur) return;
    const ok = await LG.confirm({
      title: `Move to ${monthLabel(ym)}?`,
      text: `Move this project to ${monthLabel(ym)}?\n\nUse this only if the card was created in the wrong month. Excel, Drive, and hours follow. Do not use it to roll live work into the next month.`,
      ok: "Move",
    });
    if (!ok) {
      e.target.value = cur;
      return;
    }
    const out = await api("/api/tasks/move-month", {
      id: t.id,
      month: ym,
      role: me().role,
      actorId: me().id,
    });
    if (out.error || !out.state) {
      e.target.value = cur;
      toast(out.error || "Could not move the project", 5000);
      return;
    }
    applyState(out.state);
    if (ym !== state.month) setMonth(ym);
    toast(`Moved to ${monthLabel(ym)}. Drive folder catches up in the background.`);
    openTask(t.id);
  });
  $("drawer")?.querySelectorAll(".notes-del").forEach((btn) => {
    btn.addEventListener("click", async (e) => {
      e.preventDefault();
      e.stopPropagation();
      const out = await api("/api/tasks/comment", {
        id: t.id,
        deleteId: btn.dataset.id,
        actorId: me().id,
        role: me().role,
      });
      if (out.error || !out.state) {
        toast(out.error || "Could not remove note");
        return;
      }
      const wasFix = isPlayables(t) && playableStatusKey(t) === "revision";
      applyState(out.state);
      const fresh = state.db?.tasks?.find((x) => x.id === t.id) || out.task;
      if (out.drive && out.drive.ok === false) toast(`Note off the card. Drive: ${out.drive.error}`, 6000);
      else if (wasFix && fresh && playableStatusKey(fresh) !== "revision") toast(`${statusText(playableStatusKey(fresh), fresh)} · note gone`);
      openTask(t.id);
    });
  });
  function paintNoteBody(item, row) {
    const box = item.querySelector(".notes-edit-box, .notes-body");
    if (!box) return;
    const next = document.createElement("div");
    next.className = "notes-body";
    next.innerHTML = linkifyNoteBody(row.body || "", t);
    box.replaceWith(next);
    item.classList.remove("is-editing");
    const meta = item.querySelector(".notes-meta");
    if (meta) {
      let ping = meta.querySelector(".notes-ping-to");
      const ids = Array.isArray(row.notifyIds) ? row.notifyIds : [];
      const label = ids.map((id) => `@${person(id)?.name || id}`).join(" ");
      if (label) {
        if (!ping) {
          ping = document.createElement("span");
          ping.className = "notes-ping-to";
          const when = meta.querySelector("span:not(.notes-num):not(.notes-loop):not(.notes-ping-to)");
          if (when) meta.insertBefore(ping, when);
          else meta.appendChild(ping);
        }
        ping.textContent = label;
      } else if (ping) {
        ping.remove();
      }
    }
  }
  async function saveNoteEdit(item, row, body, toIds, attachments) {
    const files = attachments || [];
    const rawBytes = files.reduce((n, s) => n + String(s.data || "").length, 0);
    if (rawBytes > MAX_NOTE_BYTES) {
      toast(noteError("payload too large"), 5000);
      return false;
    }
    const out = await api(
      "/api/tasks/comment",
      {
        id: t.id,
        editId: row.id,
        body,
        toIds: toIds || [],
        attachments: files.map((s) => ({ name: s.name, mime: s.mime, data: s.data })),
        actorId: me().id,
        role: me().role,
      },
      { timeout: files.length ? 90000 : 12000 },
    );
    if (out.error || !out.state) {
      toast(out.error || "Could not update note", 5000);
      return false;
    }
    applyState(out.state, { render: false });
    const fresh = state.db?.tasks?.find((x) => x.id === t.id);
    if (fresh) Object.assign(t, fresh);
    const updated = clientComments(t).find((x) => x.id === row.id) || out.comment || { ...row, body };
    paintNoteBody(item, updated);
    item.querySelector(".notes-shots")?.remove();
    const shots = notesShotsHtml(updated);
    if (shots) item.insertAdjacentHTML("beforeend", shots);
    bindNoteShots(t);
    const when = [...item.querySelectorAll(".notes-meta > span")].find(
      (el) => !el.classList.contains("notes-num") && !el.classList.contains("notes-loop") && !el.classList.contains("notes-ping-to")
    );
    if (when) when.textContent = `${commentWhen(updated.editedAt || updated.at)}${updated.editedAt ? " · edited" : ""}`;
    if (out.drive && out.drive.ok === false) toast(`Note on the card. Drive: ${out.drive.error}`, 6000);
    return true;
  }
  $("drawer")?.querySelectorAll(".notes-edit").forEach((btn) => {
    btn.addEventListener("click", (e) => {
      e.preventDefault();
      e.stopPropagation();
      const id = btn.dataset.id;
      const row = clientComments(t).find((x) => x.id === id);
      const item = btn.closest(".notes-item");
      if (!row || !item || item.classList.contains("is-editing")) return;
      const bodyEl = item.querySelector(".notes-body");
      if (!bodyEl) return;
      const box = document.createElement("div");
      box.className = "notes-edit-box";
      const editFileId = `notesEditFiles-${row.id}`;
      box.innerHTML = `<div class="notes-draft notes-edit-draft"></div>
        <div class="notes-compose-editor">
          <textarea class="notes-edit-text" rows="3" placeholder="Edit note · @name to ping"></textarea>
          <div class="notes-at-menu notes-edit-mention" hidden role="listbox" aria-label="Mention"></div>
        </div>
        <div class="notes-compose-actions">
          ${attachChipHtml(editFileId)}
          <button type="button" class="btn ghost notes-edit-cancel">Cancel</button>
          <button type="button" class="btn primary notes-edit-ok">OK</button>
        </div>`;
      const area = box.querySelector(".notes-edit-text");
      const menu = box.querySelector(".notes-edit-mention");
      const draft = box.querySelector(".notes-edit-draft");
      const fileInput = box.querySelector(`#${CSS.escape(editFileId)}`);
      const editFiles = [];
      const savedCount = (row.attachments || []).filter((a) => a?.url || a?.driveUrl || a?.name).length;
      area.value = row.body || "";
      bodyEl.replaceWith(box);
      item.classList.add("is-editing");
      const paintEditFiles = () => {
        if (!draft) return;
        draft.innerHTML = editFiles
          .map((s, i) => {
            const face = s.kind === "image" && s.data
              ? `<img src="${s.data}" alt="" />`
              : `<span class="notes-pending-file">${escapeHtml(s.name || "file")}</span>`;
            return `<button type="button" class="notes-pending" data-i="${i}" aria-label="Remove file">
              ${face}
              <span class="notes-pending-x" aria-hidden="true">×</span>
            </button>`;
          })
          .join("");
        draft.querySelectorAll(".notes-pending").forEach((btn) => {
          btn.addEventListener("click", () => {
            editFiles.splice(Number(btn.dataset.i), 1);
            paintEditFiles();
          });
        });
      };
      const addEditFiles = async (files) => {
        for (const file of files || []) {
          if (!(isImageFile(file) || isDocFile(file) || isVideoFile(file))) {
            toast("Use an image, video, or a document");
            continue;
          }
          if (file.size > MAX_COMMENT_FILE) {
            toast(`${file.name} is over 8 MB for a client note`);
            continue;
          }
          if (savedCount + editFiles.length >= 8) {
            toast("Up to 8 files on one note");
            break;
          }
          try {
            editFiles.push(await readCommentFile(file));
          } catch {
            toast(`Could not read ${file.name}`);
          }
        }
        paintEditFiles();
      };
      const editMentions = bindAtMentions({
        input: area,
        menu,
        task: t,
        picked: new Set(Array.isArray(row.notifyIds) ? row.notifyIds : []),
      });
      const finish = (nextRow) => {
        editMentions.destroy();
        paintNoteBody(item, nextRow || row);
      };
      let editBusy = false;
      const save = async () => {
        if (editBusy) return;
        const body = area.value;
        const toIds = [...new Set([...parseNoteMentionIds(body, t), ...editMentions.picked])];
        editBusy = true;
        const ok = await saveNoteEdit(item, row, body, toIds, editFiles);
        editBusy = false;
        if (ok) editMentions.destroy();
      };
      area.focus();
      area.setSelectionRange(area.value.length, area.value.length);
      box.querySelector(".notes-edit-cancel")?.addEventListener("click", () => finish(row));
      box.querySelector(".notes-edit-ok")?.addEventListener("click", save);
      fileInput?.addEventListener("change", async (ev) => {
        await addEditFiles([...ev.target.files]);
        ev.target.value = "";
      });
      area.addEventListener("paste", async (ev) => {
        const files = [];
        for (const clip of ev.clipboardData?.items || []) {
          if (String(clip.type || "").startsWith("image/")) {
            const file = clip.getAsFile();
            if (file) files.push(file);
          }
        }
        if (!files.length) return;
        ev.preventDefault();
        const text = ev.clipboardData.getData("text/plain");
        if (text) {
          const start = area.selectionStart ?? area.value.length;
          const end = area.selectionEnd ?? start;
          area.value = area.value.slice(0, start) + text + area.value.slice(end);
        }
        await addEditFiles(files);
      });
      box.addEventListener("dragover", (ev) => {
        ev.preventDefault();
        box.classList.add("is-drop");
      });
      box.addEventListener("dragleave", () => box.classList.remove("is-drop"));
      box.addEventListener("drop", async (ev) => {
        ev.preventDefault();
        box.classList.remove("is-drop");
        await addEditFiles([...(ev.dataTransfer?.files || [])]);
      });
      area.addEventListener("keydown", (ev) => {
        if (!menu.hidden) return;
        if (ev.key === "Escape") {
          ev.preventDefault();
          finish(row);
        }
        // Enter = new paragraph while editing. ⌘/Ctrl+Enter saves.
        if (ev.key === "Enter" && (ev.metaKey || ev.ctrlKey)) {
          ev.preventDefault();
          save();
        }
      });
    });
  });
  bindNoteShots(t);
  const N = window.LGNotices;
  if (N && N.forPerson(state.db, me().id, true).some((n) => n.taskId === id)) {
    ackNotices({ taskId: id });
  }
  const syncDoneOption = () => {
    const hint = $("stDoneHint");
    const typed = $("stResult")?.value || $("stHtml")?.value || "";
    const hasResult = hasResultLink(t, typed);
    // Preview · Client also needs the result link — keep the chip in sync when pasting.
    ["tlcheck", "check", "done", "preview"].forEach((key) => {
      const btn = $("drawer")?.querySelector(`.status-btn[data-status="${key}"]`);
      if (btn && (t.studioStatus || "new") !== key) {
        btn.disabled = statusButtonDisabled(t, key, {
          canEdit,
          locked: lockedStatus,
          typedResult: typed,
        });
      }
    });
    if (hint) hint.textContent = "";
    const hand = $("handOff");
    if (hand) {
      if (handoffLabel(t) === "SFX in") {
        hand.disabled = false;
      } else if (handoffLabel(t) === "Send to DEV") {
        hand.disabled = !hrefOf($("stSequence")?.value || t.sequenceUrl || "");
      } else {
        hand.disabled = !hrefOf(typed || (isPlayables(t) && playableInHtml(t) ? playableHtmlUrl(t) : t.resultUrl || t.htmlUrl || ""));
      }
    }
  };
  bindLinkRows($("drawer"), syncDoneOption);
  bindStatusPop($("drawer"));
  $("handOff")?.addEventListener("click", () => {
    const key = handoffStatus(t);
    if (!key) return;
    if (handoffLabel(t) === "Send to DEV") {
      const seq = hrefOf($("stSequence")?.value || t.sequenceUrl || "");
      if (!seq) {
        toast("Paste the sequence link, then Send to DEV");
        return;
      }
      commitCard({ fromChip: true, status: key, handed: false, sequenceUrl: seq });
      return;
    }
    if (handoffLabel(t) === "SFX in") {
      commitCard({ fromChip: true, status: key, handed: false });
      return;
    }
    const typed = $("stResult")?.value || $("stHtml")?.value || "";
    if (!hrefOf(typed || (isPlayables(t) && playableInHtml(t) ? playableHtmlUrl(t) : t.resultUrl || t.htmlUrl || ""))) {
      toast("Paste the link, then Send to LP");
      return;
    }
    if (handoffLeavesStatus(t, key)) {
      commitCard({ fromChip: true, handed: true, notifyLp: true });
      return;
    }
    commitCard({ fromChip: true, status: key, handed: true });
  });
  $("drawer")?.querySelectorAll(".status-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const key = btn.dataset.status;
      if (!key || btn.disabled) return;
      // Preferred path is Send to client; LP/DL may still force Client as override.
      if (key === "approve" && !canOps()) {
        toast(isPlayables(t) ? "HTML · Client is set only when you Send to client" : "Client is set only when you Send to client");
        return;
      }
      if (key === "closed" && t.studioStatus !== "closed" && !canOps()) {
        toast("Only LP can mark Closed");
        return;
      }
      if (isPlayables(t) && key === "check" && handoffLabel(t) === "Send to DEV") {
        if (!hrefOf($("stSequence")?.value || t.sequenceUrl || "")) {
          toast("Paste the sequence link before Send to DEV");
          return;
        }
      } else if (isPlayables(t) && key === "check" && !canOps()) {
        const typed = String($("stResult")?.value || $("stHtml")?.value || "").trim();
        const have = hrefOf(
          typed ||
            (playableInHtml(t) ? playableHtmlUrl(t) : t.resultUrl || t.storyboardUrl || "")
        );
        if (!have) {
          toast(playableInHtml(t) ? "Paste the HTML link, then Send to LP" : "Paste the storyboard link before Check");
          return;
        }
      }
      if (isPlayables(t) && key === "done" && !canOps() && !($("stResult")?.value || t.resultUrl || "").trim()) {
        toast("Paste the HTML link before Done");
        return;
      }
      if (key === "tlcheck" && !($("stResult")?.value || t.resultUrl || "").trim() && !canOps()) {
        toast("Paste the result link before TL Check");
        return;
      }
      if (
        !isPlayables(t) &&
        !isPlaytika(t) &&
        key === "done" &&
        t.studioStatus !== "tlcheck" &&
        $("stStatus")?.value !== "tlcheck" &&
        !canOps()
      ) {
        toast("Done is after TL Check");
        return;
      }
      if (isPlaytika(t) && !isPlayables(t) && key === "done" && !canOps() && !($("stResult")?.value || t.resultUrl || "").trim()) {
        toast("Paste the result link, then Send to LP");
        return;
      }
      if (
        isPlaytika(t) &&
        !isPlayables(t) &&
        key === "preview" &&
        !canOps() &&
        !($("stResult")?.value || t.resultUrl || "").trim()
      ) {
        toast("Paste the result link before Preview · Client");
        return;
      }
      if (key !== t.studioStatus && !canSetStatus(key, t) && !(key === "closed" && canOps())) {
        toast("This role cannot set " + (STATUS[key]?.label || key));
        return;
      }
      paintStatusButtons(key);
      commitCard({
        fromChip: true,
        status: key,
        artBounce: btn.dataset.artBounce === "1",
        htmlWip: btn.dataset.htmlWip === "1",
        bothFix: btn.dataset.bothFix === "1",
      });
    });
  });
  syncDoneOption();
  const drawerBg = $("drawerBg");
  if (drawerBg) drawerBg.setAttribute("aria-hidden", "false");
  if (window.Feel) Feel.open(drawerBg);
  else drawerBg?.classList.add("show");
  document.documentElement.classList.add("card-open");
  syncDrawerKeyboard();
  $("stHours")?.addEventListener("input", () => {
    const hours = parseShifts($("stHours").value);
    const hint = $("stHoursHint");
    if (!hint) return;
    if (hours === null) {
      hint.textContent = "Enter a number, 0 or more.";
      return;
    }
    hint.textContent = `${hours} h`;
  });
  $("stShifts")?.addEventListener("input", () => {
    const shifts = parseShifts($("stShifts").value);
    const hint = $("stHoursHint");
    if (!hint) return;
    if (shifts === null) {
      hint.textContent = "Enter a number, 0 or more.";
      return;
    }
    hint.textContent = `${hoursFromShifts(shifts)} h`;
  });
  $("closeCard")?.addEventListener("click", closeDrawer);
  $("cancelTask")?.addEventListener("click", () => {
    if ($("cancelTask")?.disabled) return;
    state.revertCardForm?.();
  });
  async function commitCard(opts = {}) {
    const fromChip = Boolean(opts.fromChip);
    const saveBtn = $("saveTask");
    if (!fromChip && (saveBtn?.disabled || saveBtn?.classList.contains("is-busy"))) return;
    if (fromChip && saveBtn?.classList.contains("is-busy")) return;
    if (state.cardStale) {
      const who = cardChangedByName(state.db?.tasks?.find((row) => row.id === t.id) || t) || "someone";
      const over = cardOverwriteSummary(t);
      if (
        !(await LG.confirm({
          title: `Changed by ${who}`,
          text: `Save will overwrite ${over}.`,
          ok: "Save anyway",
          danger: true,
        }))
      ) {
        return;
      }
    }
    const actionBtns = () => $("drawer")?.querySelectorAll(".drawer-actions button, .status-btn") || [];
    const hint = $("saveWait");
    const startBusy = (label) => {
      if (hint) {
        hint.hidden = false;
        hint.textContent = label || "Saving…";
      }
      actionBtns().forEach((btn) => setBusy(btn, true, btn.id === "saveTask" ? "Saving…" : undefined));
    };
    const stopBusy = () => {
      if (hint) hint.hidden = true;
      actionBtns().forEach((btn) => setBusy(btn, false));
    };
    try {
    const resultUrl = $("stResult")
      ? String($("stResult").value || "").trim()
      : String(t.resultUrl || "").trim();
    const htmlTyped = $("stHtml")
      ? String($("stHtml").value || "").trim()
      : String(t.htmlUrl || "").trim();
    const studioStatus = opts.notifyLp
      ? t.studioStatus || "new"
      : opts.status || $("stStatus")?.value || t.studioStatus;
    if (studioStatus !== t.studioStatus && !canSetStatus(studioStatus, t)) {
      toast("This role cannot set " + (STATUS[studioStatus]?.label || studioStatus));
      return;
    }
    // Non-ops cannot force Client. LP/DL may set Client as override; preferred path is Send to client.
    if (studioStatus === "approve" && !canOps()) {
      toast(isPlayables(t) ? "HTML · Client is set only when you Send to client" : "Client is set only when you Send to client");
      return;
    }
    if (
      isPlayables(t) &&
      studioStatus === "approve" &&
      t.studioStatus !== "approve" &&
      !hrefOf(htmlTyped || playableHtmlUrl({ ...t, htmlUrl: htmlTyped || t.htmlUrl, resultUrl }))
    ) {
      toast("Paste the HTML link before HTML · Client");
      return;
    }
    if (studioStatus === "closed" && t.studioStatus !== "closed" && !canOps()) {
      toast("Only LP can mark Closed");
      return;
    }
    if (
      isPlayables(t) &&
      studioStatus === "check" &&
      !canOps() &&
      handoffLabel(t) !== "Send to DEV"
    ) {
      // HTML loop must have a build link (html/result). Storyboard alone is not enough.
      const htmlLoop =
        playableInHtml(t) || ["artready", "done", "approve"].includes(playableStatusKey(t));
      const handLink = htmlLoop
        ? hrefOf(htmlTyped || playableHtmlUrl({ ...t, htmlUrl: htmlTyped || t.htmlUrl, resultUrl }))
        : hrefOf(resultUrl || playableArtUrl(t));
      if (!handLink) {
        toast(htmlLoop ? "Paste the HTML link, then Send to LP" : "Paste the storyboard link before Check");
        return;
      }
    }
    if (isPlayables(t) && studioStatus === "done" && !resultUrl && !canOps()) {
      toast("Paste the HTML link before Done");
      return;
    }
    if (studioStatus === "tlcheck" && !resultUrl && !canOps()) {
      toast("Paste the result link before TL Check");
      return;
    }
    if (!isPlayables(t) && studioStatus === "done" && !resultUrl && !canOps()) {
      toast("Paste the result link before Done");
      return;
    }
    if (
      !isPlayables(t) &&
      !isPlaytika(t) &&
      studioStatus === "done" &&
      t.studioStatus !== "tlcheck" &&
      t.studioStatus !== "done" &&
      !canOps()
    ) {
      toast("Done is after TL Check");
      return;
    }
    if (
      isPlaytika(t) &&
      !isPlayables(t) &&
      studioStatus === "preview" &&
      !resultUrl &&
      !canOps()
    ) {
      toast("Paste the result link before Preview · Client");
      return;
    }
    const mayAssign = isPlayables(t) ? canAssignPlayable() : canAssign();
    let assigneeId = mayAssign && $("stPerson") ? $("stPerson").value : isPlayables(t) ? playableAdId(t) : t.assigneeId;
    // Status CAS only when status actually moves or a handoff fires — Who/hours/PO
    // saves must not 409 against a parallel status change on the desk.
    const statusMoving = String(studioStatus || "") !== String(t.studioStatus || "");
    const patch = { studioStatus, role: me().role };
    if (statusMoving || opts.handed || opts.notifyLp) {
      patch.fromStatus = t.studioStatus || "new";
    }
    if (opts.artBounce) patch.artBounce = true;
    if (opts.mdWip) {
      const motionId = mayAssign && $("stMotion") ? $("stMotion").value : t.motionId;
      if (!String(motionId || "").trim()) {
        toast("Assign MD in Who · hours first");
        return;
      }
      patch.mdWip = true;
    }
    if (opts.htmlWip) patch.htmlWip = true;
    if (opts.bothFix) patch.bothFix = true;
    if (isPlayables(t) && mayAssign && $("stProgrammer")) patch.programmerId = $("stProgrammer").value;
    if (isPlayables(t) && mayAssign && $("stMotion")) patch.motionId = $("stMotion").value;
    if (isPlayables(t) && isFinance() && $("stStudioBuffer")) {
      const buf = parseShifts($("stStudioBuffer").value);
      if (buf === null) {
        toast("Studio buffer must be 0 or more");
        return;
      }
      patch.studioBuffer = buf;
    }
    if (isPlayables(t) && canEditPlayableCrew() && $("stAdHours")) {
      applyPlayablePoolToOwner("ad");
      applyPlayablePoolToOwner("dev");
      const adSplits = readPlayableSplits("ad", assigneeId);
      const adLive = playableSeatLive("ad", assigneeId);
      if (adLive.given > adLive.pool + 0.001) {
        toast("Split hours cannot exceed the AD hours on this task");
        return;
      }
      const adSeat = takePlayableOwner(
        assigneeId,
        adLive.rest,
        adSplits,
        readPlayableSplitIds("ad")
      );
      assigneeId = adSeat.ownerId;
      patch.assigneeHours = adSeat.ownerHours;
      patch.help = adSeat.splits;
      const programmerId = patch.programmerId !== undefined ? patch.programmerId : t.programmerId;
      const devSplits = readPlayableSplits("dev", programmerId);
      const devLive = playableSeatLive("dev", programmerId);
      if (devLive.given > devLive.pool + 0.001) {
        toast("Split hours cannot exceed the DEV hours on this task");
        return;
      }
      const devSeat = takePlayableOwner(
        programmerId,
        devLive.rest,
        devSplits,
        readPlayableSplitIds("dev")
      );
      patch.programmerId = devSeat.ownerId;
      patch.programmerHours = devSeat.ownerHours;
      patch.programmerHelp = devSeat.splits;
      if ($("stMotionHours")) {
        const motionId = patch.motionId !== undefined ? patch.motionId : t.motionId;
        const motionHours = roundHours(String($("stMotionHours").value || "").replace(",", "."));
        patch.motionId = motionId || "";
        patch.motionHours = motionId ? motionHours : 0;
      }
    }
    if (
      isPlayables(t) &&
      assigneeId &&
      (assigneeId === (patch.programmerId !== undefined ? patch.programmerId : t.programmerId) ||
        (person(assigneeId)?.role && person(assigneeId).role !== "art_director"))
    ) {
      assigneeId = "";
    }
    if (mayAssign) patch.assigneeId = assigneeId;
    if (!isPlayables(t) && canEditHelp()) {
      const help = readHelpFromCard(assigneeId);
      const given = help.reduce((s, row) => s + row.hours, 0);
      if (isPlaytika(t) && ($("stAssigneeHours") || $("drawer")?.querySelector(".playtika-crew"))) {
        const leadEl = $("drawer")?.querySelector('.pt-person[data-kind="lead"]');
        const leadSync = syncPersonHoursFromLengths(leadEl);
        const leadH = assigneeId
          ? leadSync.fromLengths
            ? leadSync.total
            : readPlaytikaLeadHours()
          : 0;
        patch.assigneeHours = assigneeId ? leadH : 0;
        patch.lengthHours = leadSync.lengths;
        // Billed = sum of every MD; lengths only break down one MD's hours.
      } else {
        const total =
          patch.hours !== undefined
            ? Number(patch.hours) || 0
            : patch.shifts !== undefined
              ? hoursFromShifts(patch.shifts)
              : hoursOf(t);
        if (given > total + 0.001) {
          toast("Help hours cannot exceed the client hours on this task");
          return;
        }
      }
      patch.help = help;
    } else if (isPlaytika(t) && (canOps() || canAssign()) && ($("stAssigneeHours") || $("drawer")?.querySelector(".playtika-crew"))) {
      const leadEl = $("drawer")?.querySelector('.pt-person[data-kind="lead"]');
      const leadSync = syncPersonHoursFromLengths(leadEl);
      const leadH = assigneeId
        ? leadSync.fromLengths
          ? leadSync.total
          : readPlaytikaLeadHours()
        : 0;
      const help = readHelpFromCard(assigneeId);
      patch.assigneeHours = assigneeId ? leadH : 0;
      patch.lengthHours = leadSync.lengths;
      patch.help = help;
    }
    if ($("stResult")) patch.resultUrl = resultUrl;
    if ($("stHtml")) patch.htmlUrl = String($("stHtml").value || "").trim();
    if ($("stSequence")) patch.sequenceUrl = String($("stSequence").value || "").trim();
    if (opts.sequenceUrl != null) patch.sequenceUrl = String(opts.sequenceUrl || "").trim();
    // HTML loop: keep the pasted link in htmlUrl even when it matches the storyboard
    // (one Drive folder for both). Old code wiped that paste and blocked Send to LP.
    if (isPlayables(t) && playableInHtml(t) && $("stResult") && resultUrl) {
      patch.htmlUrl = resultUrl;
    }
    if (opts.handed) patch.handed = true;
    if (canEditTime() && $("stShifts") && !(isPlaytika(t) && !isPlayables(t))) {
      const shifts = parseShifts($("stShifts").value);
      if (shifts === null) {
        toast("Shifts must be 0 or more");
        return;
      }
      patch.shifts = shifts;
    }
    const nextName = canOps() && $("stName") ? String($("stName").value || "").replace(/\s+/g, " ").trim() : null;
    if (nextName != null && nextName !== t.name) {
      if (!nextName) {
        toast("Paste the full project name");
        return;
      }
      const alsoExcel = t.source && t.source !== "portal" ? " and the Excel row" : "";
      if (
        !(await LG.confirm({
          title: "Rename project?",
          text: `Rename this project on the board, the Drive folder, and the brief Doc${alsoExcel}?\n\n${t.name}\n→\n${nextName}`,
          ok: "Rename",
        }))
      ) {
        return;
      }
      patch.name = nextName;
    }
    const nextBrief = canOps() && $("stBrief") ? $("stBrief").value : null;
    const briefToDrive = nextBrief != null && nextBrief !== (t.brief || "");
    if (nextBrief != null) patch.brief = nextBrief;
    if (canEditTime() && $("stDeadline")) {
      const deadline = parseDeadlineIso($("stDeadline").value);
      if ($("stDeadline").value && !deadline) {
        toast("Deadline must be a date");
        return;
      }
      patch.deadline = deadline;
    }
    if (canMarkUrgent() && $("stUrgent")) {
      patch.urgent = $("stUrgent").value === "1";
    }
    if (isFinance() && $("stPoNumber")) {
      patch.poNumber = String($("stPoNumber").value || "").trim();
    }
    if (isFinance() && isSlotomania(t) && $("stQuoteHours")) {
      const qh = parseShifts($("stQuoteHours").value);
      if ($("stQuoteHours").value && qh === null) {
        toast("Quote hours must be 0 or more");
        return;
      }
      patch.quoteHours = qh == null ? 0 : qh;
      patch.quoteAmount = roundHours(patch.quoteHours * 40);
      if (patch.quoteHours > 0 && !String(t.quoteStatus || "").trim()) patch.quoteStatus = "sent";
    }
    if (isFinance() && isSlotomania(t) && $("stHoursApproved")) {
      patch.hoursApproved = Boolean($("stHoursApproved").checked);
    }
    if (studioStatus === "closed" || studioStatus === "cancelled") patch.urgent = false;
    const helpNote = patch.help
      ? patch.help.map((row) => `${person(row.id)?.name || row.id} ${row.hours}h`).join(", ")
      : "";
    const prevHelp = JSON.stringify(helpEntries(t));
    const nextHelp = JSON.stringify(patch.help || helpEntries(t));
    const note =
      patch.help && prevHelp !== nextHelp
        ? helpNote
          ? `${me().name} split hours: ${person(assigneeId)?.name || "Who"} keeps the rest · ${helpNote}`
          : `${me().name} cleared help hours`
        : patch.hours !== undefined && patch.hours !== Number(t.hours) && isPlaytika(t)
        ? `${me().name} set ${patch.hours} h`
        : patch.shifts !== undefined && patch.shifts !== Number(t.shifts)
        ? `${me().name} set ${patch.shifts} shifts → ${hoursFromShifts(patch.shifts)} h`
        : patch.deadline !== undefined && patch.deadline !== parseDeadlineIso(t.deadline)
          ? patch.deadline
            ? `${me().name} set deadline ${excelDate(patch.deadline)}`
            : `${me().name} cleared deadline`
        : studioStatus === "closed" && t.studioStatus !== "closed"
          ? `${me().name} marked Closed (client accepted)`
        : studioStatus === "cancelled" && t.studioStatus !== "cancelled"
          ? `${me().name} cancelled this project`
        : studioStatus === "paused" && t.studioStatus !== "paused"
          ? `${me().name} put this project On Pause`
        : opts.mdWip
          ? `${me().name} set WIP · MD`
        : opts.htmlWip && studioStatus === "wip"
          ? `${me().name} set WIP · DEV`
        : opts.htmlWip && studioStatus === "check"
          ? `${me().name} set HTML · LP`
        : opts.bothFix && studioStatus === "revision"
          ? `${me().name} set Need Fixing · Art/HTML`
        : opts.htmlWip && studioStatus === "revision"
          ? `${me().name} set Need Fixing · HTML`
        : opts.artBounce && studioStatus === "wip"
          ? `${me().name} set WIP · Art`
        : opts.artBounce && studioStatus === "check"
          ? `${me().name} set Art · LP`
        : opts.artBounce && studioStatus === "revision"
          ? `${me().name} set Need Fixing · Art`
        : patch.urgent !== undefined && Boolean(patch.urgent) !== Boolean(t.urgent)
          ? patch.urgent
            ? `${me().name} marked URGENT`
            : `${me().name} cleared URGENT`
          : htmlTyped && htmlTyped !== String(t.htmlUrl || "").trim()
            ? `${me().name} pasted the HTML draft`
          : patch.sequenceUrl && patch.sequenceUrl !== String(t.sequenceUrl || "").trim()
            ? `${me().name} pasted the sequence`
          : resultUrl && resultUrl !== t.resultUrl
            ? `${me().name} pasted the result`
            : `${me().name} updated status`;
    startBusy("Saving…");
      const handed = Boolean(opts.handed);
      const handKey = handoffStatus(t);
      const toTl = handoffLabel(t) === "Send to TL";
      const savedHtmlDraft =
        !handed &&
        Boolean($("stHtml")) &&
        htmlTyped &&
        htmlTyped !== String(t.htmlUrl || "").trim() &&
        studioStatus === (t.studioStatus || "new");
      const savedLinkOnly =
        !handed &&
        Boolean(handKey) &&
        resultUrl &&
        resultUrl !== String(t.resultUrl || "").trim() &&
        studioStatus === (t.studioStatus || "new");
      const handNote = handed
        ? toTl
          ? `${me().name} handed the file to TL`
          : `${me().name} handed the link to LP`
        : note;
      const prevStatus = t.studioStatus || "new";
      const prevUrgent = Boolean(t.urgent);
      if (fromChip) {
        [
          "brief",
          "deadline",
          "name",
          "help",
          "programmerHelp",
          "hours",
          "shifts",
          "assigneeHours",
          "programmerHours",
          "motionHours",
          "assigneeId",
          "programmerId",
          "motionId",
          "quoteHours",
          "quoteAmount",
          "poNumber",
          "studioBuffer",
          "hoursApproved",
          "lengthHours",
        ].forEach((key) => {
          delete patch[key];
        });
      }
      const saved = await updateTask(
        t.id,
        { ...patch, note: handNote },
        {
          close: false,
          stay: true,
          // Chip / status move: pill already shows the new state — no echo popup.
          quiet: fromChip || statusMoving || handed,
          toast: "",
        },
      );
      if (saved === false) return;
      const live = state.db?.tasks?.find((row) => row.id === t.id);
      if (live) Object.assign(t, live);
      if (fromChip) {
        state.cardOpenedStamp = cardRemoteStamp(live || t);
        state.cardStale = false;
        paintCardWatch();
        const savedLabel = statusMark(live || t).label;
        toastStatusSaved(savedLabel, async () => {
          const ok = await updateTask(
            t.id,
            { studioStatus: prevStatus, fromStatus: live?.studioStatus || prevStatus, urgent: prevUrgent, role: me().role },
            { quiet: true, stay: true, toast: "" },
          );
          if (ok === false) return;
          paintStatusButtons(prevStatus);
          if ($("stUrgent")) $("stUrgent").value = prevUrgent ? "1" : "0";
          $("stUrgentBtn")?.classList.toggle("is-on", prevUrgent);
        });
      } else {
        cardBaseline = cardFingerprint();
        state.cardOpenedStamp = cardRemoteStamp(live || t);
        state.cardStale = false;
        refreshCardSave();
        paintCardWatch();
        toast("Saved");
        const briefNow = $("stBrief")?.value ?? "";
        const prevIds = parseNoteMentionIds(t.brief, t);
        const nextIds = [...new Set([...parseNoteMentionIds(briefNow, t), ...(briefMentions?.picked || [])])];
        const freshIds = nextIds.filter((id) => !prevIds.includes(id));
        if (briefToDrive && freshIds.length && isPlayables(t)) {
          const ping = await api("/api/tasks/ping", {
            id: t.id,
            toIds: freshIds,
            body: briefNow,
            actorId: me().id,
            role: me().role,
          });
          if (ping.error || !ping.state) toast(ping.error || "Brief saved · ping failed");
          else applyState(ping.state, { render: false });
        }
        briefMentions?.picked?.clear();
        return true;
      }
    } catch (err) {
      toast(err?.message || "Could not save", 5000);
    } finally {
      stopBusy();
    }
  }
  $("saveTask")?.addEventListener("click", () => commitCard());
  $("saveTaskNav")?.addEventListener("click", () => $("saveTask")?.click());
  $("finalizeOne")?.addEventListener("click", () => {
    if (!canOps() || !isPlaytika(t) || isPlayables(t) || t.studioStatus !== "preview") return;
    if (!canSetStatus("finalize", t)) {
      toast("This role cannot set Finalize · MD");
      return;
    }
    paintStatusButtons("finalize");
    commitCard({ fromChip: true, status: "finalize" });
  });
  $("exportOne")?.addEventListener("click", async () => {
    const btn = $("exportOne");
    setBusy(btn, true, "Copying…");
    try {
      await sendToClient([t.id]);
    } finally {
      setBusy(btn, false);
    }
  });
  $("drawerMore")?.addEventListener("click", (e) => {
    e.stopPropagation();
    const pop = $("drawerMorePop");
    const btn = $("drawerMore");
    if (!pop || !btn) return;
    const open = pop.hidden;
    pop.hidden = !open;
    btn.setAttribute("aria-expanded", open ? "true" : "false");
  });
  if (state._drawerMoreAbort) state._drawerMoreAbort.abort();
  state._drawerMoreAbort = new AbortController();
  document.addEventListener(
    "pointerdown",
    (ev) => {
      const wrap = $("drawer")?.querySelector(".drawer-more");
      if (!wrap || wrap.contains(ev.target)) return;
      const pop = $("drawerMorePop");
      const btn = $("drawerMore");
      if (pop) pop.hidden = true;
      if (btn) btn.setAttribute("aria-expanded", "false");
    },
    { signal: state._drawerMoreAbort.signal },
  );
  const nameDisplay = $("stNameDisplay");
  const nameInput = $("stName");
  if (nameDisplay && nameInput) {
    const reveal = () => {
      nameDisplay.hidden = true;
      nameInput.hidden = false;
      nameInput.focus();
      nameInput.select();
    };
    nameDisplay.addEventListener("click", reveal);
    nameDisplay.addEventListener("keydown", (ev) => {
      if (ev.key === "Enter" || ev.key === " ") {
        ev.preventDefault();
        reveal();
      }
    });
    nameInput.addEventListener("blur", () => {
      const next = nameInput.value || t.name;
      nameDisplay.textContent = isPhone()
        ? phoneShortTitle({ name: next })
        : pipeTaskParts({ name: next }).title || next;
      const navName = $("drawer")?.querySelector(".drawer-nav strong");
      if (isPhone() && navName) navName.textContent = phoneShortTitle({ name: next });
      const full = $("drawer")?.querySelector(".drawer-full-name");
      if (full) full.textContent = next;
      nameInput.hidden = true;
      nameDisplay.hidden = false;
    });
  }
  $("deleteTask")?.addEventListener("click", () => askDeleteTasks([t.id]));
  $("closeOne")?.addEventListener("click", () => {
    const prevStatus = t.studioStatus || "new";
    const prevUrgent = Boolean(t.urgent);
    updateTask(
      t.id,
      {
        studioStatus: "closed",
        fromStatus: prevStatus,
        urgent: false,
        role: me().role,
        note: `${me().name} marked Closed (client accepted)`,
      },
      { stay: true, quiet: true, toast: "" }
    ).then((ok) => {
      if (ok === false) return;
      paintStatusButtons("closed");
      toastSaved(async () => {
        const undone = await updateTask(
          t.id,
          { studioStatus: prevStatus, fromStatus: "closed", urgent: prevUrgent, role: me().role },
          { quiet: true, stay: true, toast: "" },
        );
        if (undone === false) return;
        paintStatusButtons(prevStatus);
        toast("Undone");
      });
    });
  });
  if (isPlayables(t)) bindPlayableCrew(t);
  else if (isPlaytika(t)) bindPlaytikaCrew(t);
  else bindHelpSplit(t);
  const writeAssign = () => refreshCardActions();
  $("stPerson")?.addEventListener("change", writeAssign);
  $("stProgrammer")?.addEventListener("change", writeAssign);
  // Playables MD must autosave like AD / DEV — otherwise WIP · MD sees empty motionId.
  $("stMotion")?.addEventListener("change", writeAssign);
  state.commitCard = commitCard;
  $("ensureDrive")?.addEventListener("click", () => retryDrivePack(t));
  fillDrivePackIfMissing(t);
  $("copyOne")?.addEventListener("click", async () => {
    const btn = $("copyOne");
    setBusy(btn, true, "Copying…");
    try {
      await copyForClient(mondayReply(t));
    } finally {
      setBusy(btn, false);
    }
  });
  cardBaseline = cardFingerprint();
  $("stUrgentBtn")?.addEventListener("click", (e) => {
    e.preventDefault();
    e.stopPropagation();
    const on = $("stUrgent")?.value !== "1";
    if ($("stUrgent")) $("stUrgent").value = on ? "1" : "0";
    $("stUrgentBtn").classList.toggle("is-on", on);
    $("stUrgentBtn").setAttribute("aria-pressed", on ? "true" : "false");
    refreshCardActions();
    commitCard({ fromChip: true });
  });
  $("drawer")?.addEventListener("input", refreshCardActions);
  $("drawer")?.addEventListener("change", refreshCardActions);
  $("stComment")?.addEventListener("input", refreshCardActions);
  refreshCardActions();
  paintCardWatch();
  startCardPresence(id);
  paintCardD3(t);
  paintCardD3Final(t);
  if (isPhone() && window.LG?.sheet) {
    const drawer = $("drawer");
    const body = drawer?.querySelector(".lg-sheet-body");
    const already = drawer?.classList.contains("is-open");
    const opts = {
      full: true,
      scroll: body,
      beforeClose: () => {
        const dirty = typeof state.cardChanged === "function" && state.cardChanged();
        const notePending = typeof state.noteDraft === "function" && state.noteDraft();
        return !(dirty || notePending);
      },
      onBlocked: () => closeDrawer(),
      onClose: () => closeDrawer({ force: true, fromSheet: true }),
    };
    if (already) LG.sheet.hold(drawer, opts);
    else LG.sheet.open(drawer, opts);
  }
  if (isPhone()) paintPhoneCardLinks($("drawer"));
  if (isPhone()) {
    $("drawer")?.querySelectorAll(".play-seat-row input[type='number']").forEach((inp) => {
      inp.readOnly = true;
    });
    const copy = $("copyOne");
    const pinActs = $("drawer")?.querySelector(".pin-actions");
    if (copy && pinActs && copy.parentElement !== pinActs && !copy.closest(".phone-card-bar")) pinActs.appendChild(copy);
    const attach = $("drawer")?.querySelector(".pin-compose .notes-attach, #pinFold .notes-attach");
    if (attach && pinActs && attach.parentElement !== pinActs) pinActs.appendChild(attach);
    $("drawer")?.querySelector(".card-ops-actions")?.classList.toggle(
      "is-empty",
      !$("drawer")?.querySelector(".card-ops-actions")?.querySelector("button, a"),
    );
  }
  cardBaseline = cardFingerprint();
  refreshCardActions();
  requestAnimationFrame(() => {
    if (state.openId !== id) return;
    cardBaseline = cardFingerprint();
    refreshCardActions();
  });
}

let drawerKbdTimer = 0;
function clearDrawerKeyboardInset() {
  clearTimeout(drawerKbdTimer);
  drawerKbdTimer = 0;
  document.documentElement.style.setProperty("--kbd-inset", "0px");
  document.documentElement.classList.remove("card-kbd");
}
function syncDrawerKeyboard() {
  const root = document.documentElement;
  const open = root.classList.contains("card-open") && $("drawerBg")?.classList.contains("show");
  if (!open || !isPhone()) {
    clearDrawerKeyboardInset();
    return;
  }
  const vv = window.visualViewport;
  if (!vv) {
    clearDrawerKeyboardInset();
    return;
  }
  const inset = Math.max(0, Math.round(window.innerHeight - vv.height - vv.offsetTop));
  root.style.setProperty("--kbd-inset", `${inset}px`);
  root.classList.toggle("card-kbd", inset > 40);
  const active = document.activeElement;
  const body = $("drawer")?.querySelector(".drawer-body");
  if (
    inset > 40 &&
    body &&
    active &&
    body.contains(active) &&
    /^(INPUT|TEXTAREA|SELECT)$/.test(active.tagName)
  ) {
    clearTimeout(drawerKbdTimer);
    drawerKbdTimer = setTimeout(() => {
      try {
        active.scrollIntoView({ block: "center", inline: "nearest", behavior: "smooth" });
      } catch (_) {
        active.scrollIntoView(true);
      }
    }, 80);
  }
}
let drawerKbdBound = false;
function bindDrawerKeyboard() {
  if (drawerKbdBound) return;
  drawerKbdBound = true;
  const bump = () => syncDrawerKeyboard();
  const vv = window.visualViewport;
  if (vv) {
    vv.addEventListener("resize", bump);
    vv.addEventListener("scroll", bump);
  }
  window.addEventListener("resize", bump);
  window.addEventListener("focusin", bump);
  window.addEventListener("focusout", () => setTimeout(bump, 50));
}
bindDrawerKeyboard();

async function closeDrawer(opts = {}) {
  closeShot();
  closeStatusPop();
  const phoneDrawer = $("drawer");
  if (!opts.fromSheet && isPhone() && phoneDrawer?.classList.contains("is-open") && window.LG?.sheet && $("drawerBg")?.classList.contains("show")) {
    const dirty = typeof state.cardChanged === "function" && state.cardChanged();
    const notePending = typeof state.noteDraft === "function" && state.noteDraft();
    if (!opts.force && (dirty || notePending)) {
      /* fall through to the existing unsaved dialog */
    } else if (!opts.force) {
      await new Promise((resolve) => LG.sheet.close(phoneDrawer, resolve));
      opts = { ...opts, force: true, fromSheet: true };
    }
  }
  if (state.cabinetsOpenId) {
    state.cabinetsOpenId = "";
    document.documentElement.classList.remove("cab-drawer-open");
    $("board")?.querySelectorAll("[data-open-cabinet].is-on").forEach((el) => el.classList.remove("is-on"));
  }
  if (state.linkSaveTimer) {
    clearTimeout(state.linkSaveTimer);
    state.linkSaveTimer = 0;
  }
  if (state.flushPerformerLink) await state.flushPerformerLink();
  if (!opts.force && $("drawerBg")?.classList.contains("show")) {
    const uploading = Boolean($("drawer")?.querySelector(".is-uploading"));
    const formDirty = typeof state.cardChanged === "function" && state.cardChanged();
    const notePending = typeof state.noteDraft === "function" && state.noteDraft();
    if (uploading) {
      const choice = await LG.choose({
        title: "Close the card?",
        text: "A file is still uploading.",
        buttons: [
          { id: "keep", label: "Wait", kind: "primary" },
          { id: "discard", label: "Close anyway", kind: "danger" },
        ],
      });
      if (choice !== "discard") return false;
    } else if (formDirty) {
      const choice = await LG.choose({
        title: "Unsaved changes",
        text: "Save and close, discard the changes, or keep editing.",
        buttons: [
          { id: "save", label: "Save and close", kind: "primary" },
          { id: "discard", label: "Discard" },
          { id: "keep", label: "Keep editing" },
        ],
      });
      if (choice === "keep" || !choice) return false;
      if (choice === "save") {
        const saved = await state.commitCard?.({ stayOpen: true });
        if (saved === false) return false;
        if (typeof state.cardChanged === "function" && state.cardChanged()) return false;
      }
    } else if (notePending) {
      const choice = await LG.choose({
        title: "Note not sent",
        text: "Send the note and close, discard it, or keep editing.",
        buttons: [
          { id: "save", label: "Send and close", kind: "primary" },
          { id: "discard", label: "Discard" },
          { id: "keep", label: "Keep editing" },
        ],
      });
      if (choice === "keep" || !choice) return false;
      if (choice === "save") {
        const sent = await state.flushNote?.({ reopen: false });
        if (sent === false) return false;
      }
    }
  }
  const drawerBg = $("drawerBg");
  if (isPhone() && phoneDrawer?.classList.contains("is-open") && window.LG?.sheet) {
    await new Promise((resolve) => LG.sheet.close(phoneDrawer, resolve));
  }
  if (window.Feel) await Feel.close(drawerBg);
  else drawerBg?.classList.remove("show");
  if (drawerBg) drawerBg.setAttribute("aria-hidden", "true");
  releaseChromePointer();
  document.documentElement.classList.remove("card-open");
  clearDrawerKeyboardInset();
  stopCardPresence();
  state.openId = null;
  state.openCard = null;
  state.cardDirty = null;
  state.cardChanged = null;
  state.noteDraft = null;
  state.flushNote = null;
  state.flushPerformerLink = null;
  state.commitCard = null;
  state.cardOpenedStamp = "";
  state.cardStale = false;
  return true;
}

async function updateTask(id, patch, opts = {}) {
  const wantedStatus = patch.studioStatus;
  const out = await api(
    "/api/tasks/update",
    { id, actorId: me().id, ...patch },
    { timeout: opts.timeout || (wantedStatus != null ? 25000 : 12000) },
  );
  if (out.error || !out.state) {
    if (out.state) {
      applyState(out.state);
    } else if (wantedStatus != null) {
      // Status chip was painted optimistically; pull the desk so Preview · Client
      // cannot sit on the board until the next long-poll snaps it back to WIP · MD.
      const fresh = await api("/api/me");
      if (fresh?.state) applyState(fresh.state);
    }
    toast(out.error || "Could not save", { feel: "err" });
    if (
      (out.state || state.db) &&
      state.openId === id &&
      $("drawerBg")?.classList.contains("show") &&
      !uploadsBusy()
    ) {
      openTask(id);
    }
    return false;
  }
  const live =
    out.task ||
    (out.state.tasks || []).find((row) => row.id === id) ||
    null;
  const gotStatus =
    out.acceptedStatus != null ? out.acceptedStatus : live?.studioStatus;
  if (
    wantedStatus != null &&
    gotStatus != null &&
    String(gotStatus) !== String(wantedStatus) &&
    !patch.artBounce &&
    !patch.htmlWip &&
    !patch.mdWip &&
    !opts.notifyLp
  ) {
    applyState(out.state);
    toast(
      `Status stayed ${statusText(gotStatus, live)} — desk did not accept ${statusText(wantedStatus, live)}`,
      5000,
    );
    if (state.openId === id && $("drawerBg")?.classList.contains("show") && !uploadsBusy()) {
      openTask(id);
    }
    return false;
  }
  if (patch.htmlWip && live && live.playableHtml !== true) {
    applyState(out.state);
    toast("HTML loop did not stick — refresh and try Need Fixing · HTML again", 5000);
    if (state.openId === id && $("drawerBg")?.classList.contains("show") && !uploadsBusy()) {
      openTask(id);
    }
    return false;
  }
  if (patch.artBounce && live && isPlayables(live) && live.playableHtml !== false) {
    applyState(out.state);
    toast("Art loop did not stick — refresh and try again", 5000);
    if (state.openId === id && $("drawerBg")?.classList.contains("show") && !uploadsBusy()) {
      openTask(id);
    }
    return false;
  }
  applyState(out.state);
  // No echo toast for status/save — the UI already shows the result.
  // Keep only Drive failure / rename / explicit opts.toast.
  if (opts.quiet) {
    /* pipeline steppers stay quiet */
  } else if (out.drive && out.drive.ok === false && patch.brief != null) {
    toast(out.drive.error || "Saved on the board, not on Drive");
  } else if (out.drive?.rename?.renamed) {
    toast("Renamed on the board, Drive folder, and brief Doc");
  } else if (opts.toast) {
    toast(opts.toast);
  }
  if (opts.close) {
    closeDrawer({ force: true });
    return true;
  }
  if (opts.stay) {
    const row = state.db?.tasks?.find((r) => r.id === id);
    if (row && state.openCard?.id === id) Object.assign(state.openCard, row);
    return true;
  }
  if (state.openId && $("drawerBg").classList.contains("show")) {
    if (uploadsBusy()) {
      const row = state.db?.tasks?.find((r) => r.id === id);
      if (row && state.openCard?.id === id) {
        Object.assign(state.openCard, row);
        if (wantedStatus != null) paintStatusButtons(row.studioStatus || wantedStatus);
      }
    } else openTask(id);
  }
  return true;
}
function driveToast(drive) {
  if (!drive) return "";
  if (drive.created) return ` · ${drive.created} Drive folder${drive.created === 1 ? "" : "s"} + brief`;
  if (drive.ready) return " · Drive folder + brief ready";
  if (drive.errors?.length) return " · Drive folder skipped";
  return "";
}
async function copyForClient(text) {
  const pack = String(text || "").trim();
  const ok = await copyText(pack);
  $("pasteModal")?.classList.remove("show");
  if (ok) {
    toastSaved();
    closeDrawer();
    return true;
  }
  showPaste(
    "Copy for the client",
    "Clipboard is blocked here. Select the text and copy, then Close.",
    pack
  );
  toast("Copy failed — select the text");
  return false;
}

async function sendToClient(ids, opts = {}) {
  if (!canOps()) {
    toast("Only Line Producer can send to the client");
    return;
  }
  const preview = Boolean(opts.preview);
  const picked = state.db.tasks.filter((t) => ids.includes(t.id));
  const ready = picked.filter(isSendable);
  if (!ready.length) {
    toast(
      activeClientId() === "playtika"
        ? "Send only works on Sent to LP projects with a result link"
        : "Send only works on Check / Done projects with a result link",
    );
    return;
  }
  if (preview && ready.some((t) => !isPlaytika(t) || isPlayables(t))) {
    toast("Send preview is Playtika only");
    return;
  }
  const out = await api("/api/export-monday", {
    ids: ready.map((t) => t.id),
    role: me().role,
    actorId: me().id,
    preview,
  });
  if (out.error || !out.state) {
    toast(out.error || "Could not send");
    return;
  }
  applyState(out.state);
  const pack = (out.exported || []).map((row) => row.reply).join("\n\n");
  await copyForClient(pack);
}
async function exportMonday() {
  await sendToClient([...state.selected]);
}
function applyState(db, opts = {}) {
  // Any state apply (save ack, live sync, other APIs) must not resurrect
  // crew members the user just removed / is still editing.
  if (db && crewGuardingLocal()) preserveLocalCrewsOver(db);
  state.db = db;
  rememberStudioSeatPeople(db?.people);
  if (!opts.keepFinance) {
    state.finApi = null;
    state.finApiMonth = null;
    state.finApiLoading = null;
    state.finSnapCache = {};
    state.overviewLoading = false;
  }
  state.selected = new Set([...state.selected].filter((id) => db.tasks.some((t) => t.id === id)));
  paintAppBadge();
  if (opts.render === false) return;
  render();
}

let liveSyncOn = false;
let syncAbort = null;

function unreadCount() {
  const N = window.LGNotices;
  if (!N || !state.db) return 0;
  return N.forPerson(state.db, me().id, true).length;
}

function cardIsDirty() {
  if (!$("drawerBg")?.classList.contains("show") || !state.openId) return false;
  if (typeof state.cardChanged === "function" && state.cardChanged()) return true;
  if (typeof state.noteDraft === "function" && state.noteDraft()) return true;
  if (uploadsBusy()) return true;
  return false;
}

let noticeAudio = null;
const SOUND_KEY = "lg-notice-sound";
function loadSoundPrefs() {
  try {
    const raw = JSON.parse(localStorage.getItem(SOUND_KEY) || "");
    const volume = Math.min(1, Math.max(0, Number(raw.volume)));
    return {
      on: raw.on !== false,
      volume: Number.isFinite(volume) ? volume : 0.7,
    };
  } catch {
    return { on: true, volume: 0.7 };
  }
}
let soundPrefs = loadSoundPrefs();
function saveSoundPrefs() {
  localStorage.setItem(SOUND_KEY, JSON.stringify(soundPrefs));
  paintSoundCtrl();
}
function soundOpen() {
  return $("soundPanel") && !$("soundPanel").hidden;
}
function setSoundOpen(open) {
  const panel = $("soundPanel");
  const btn = $("soundBtn");
  if (!panel || !btn) return;
  panel.hidden = !open;
  btn.setAttribute("aria-expanded", open ? "true" : "false");
}
function paintSoundCtrl() {
  const btn = $("soundBtn");
  const toggle = $("soundToggle");
  const vol = $("soundVol");
  const muted = !soundPrefs.on || soundPrefs.volume <= 0;
  if (btn) {
    btn.classList.toggle("is-off", muted);
    btn.setAttribute("aria-pressed", muted ? "false" : "true");
    btn.setAttribute("data-tip", muted ? "Notice sound is off" : "Notice sound");
  }
  if (toggle) {
    toggle.textContent = muted ? "Sound off" : "Sound on";
    toggle.classList.toggle("is-on", !muted);
  }
  if (vol) vol.value = String(Math.round(soundPrefs.volume * 100));
}
function unlockNoticeSound() {
  const AC = window.AudioContext || window.webkitAudioContext;
  if (!AC) return Promise.resolve();
  try {
    if (!noticeAudio) noticeAudio = new AC();
    if (noticeAudio.state === "suspended") return noticeAudio.resume().catch(() => {});
  } catch {
    return Promise.resolve();
  }
  return Promise.resolve();
}
const PUSH_SKIP_KEY = "lg-push-skip";
const PUSH_OK_KEY = "lg-push-ok";
function isStandaloneApp() {
  return window.matchMedia("(display-mode: standalone)").matches || window.navigator.standalone === true;
}
function isIOSPhone() {
  return /iPhone|iPad|iPod/i.test(navigator.userAgent || "") || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
}
function urlBase64ToUint8Array(b64) {
  const pad = "=".repeat((4 - (String(b64 || "").length % 4)) % 4);
  const raw = atob(String(b64 || "").replace(/-/g, "+").replace(/_/g, "/") + pad);
  const out = new Uint8Array(raw.length);
  for (let i = 0; i < raw.length; i++) out[i] = raw.charCodeAt(i);
  return out;
}
function canAskPush() {
  if (!("Notification" in window) || !("serviceWorker" in navigator) || !("PushManager" in window)) return false;
  if (Notification.permission === "denied") return false;
  if (isIOSPhone() && !isStandaloneApp()) return false;
  return true;
}
function pushIsOn() {
  return Notification?.permission === "granted" && Boolean(localStorage.getItem(PUSH_OK_KEY));
}
function paintAppBadge() {
  const n = unreadNoticeCount();
  try {
    if (n > 0) navigator.setAppBadge?.(n);
    else navigator.clearAppBadge?.();
  } catch {
    /* no badge on this phone */
  }
}
function paintPushHint(opts = {}) {
  const box = $("pushHint");
  const text = $("pushHintText");
  const allow = $("pushAllow");
  const test = $("pushTest");
  if (!box) return;
  const showHere = isPhone() || isStandaloneApp();
  if (!showHere || isHoursPage() || isClient()) {
    box.hidden = true;
    return;
  }
  const granted = Notification?.permission === "granted";
  const skipped = Number(localStorage.getItem(PUSH_SKIP_KEY) || 0);
  if (!opts.force && granted && pushIsOn()) {
    box.hidden = true;
    return;
  }
  if (!opts.force && skipped && Date.now() - skipped < 3 * 24 * 3600 * 1000 && !granted) {
    box.hidden = true;
    return;
  }
  if (Notification?.permission === "denied") {
    text.textContent = "Notices are blocked. Phone Settings → Lisenbart Board → Allow Notifications.";
    if (allow) allow.hidden = true;
    if (test) test.hidden = true;
    box.hidden = false;
    return;
  }
  if (isIOSPhone() && !isStandaloneApp()) {
    text.textContent = "Share → Add to Home Screen. Open that icon, then Allow notices. A Safari tab cannot ping when it is closed.";
    if (allow) allow.hidden = true;
    if (test) test.hidden = true;
    box.hidden = false;
    return;
  }
  if (granted && pushIsOn()) {
    text.textContent = "Lock-screen pings are on. Send a test ping, then lock the phone — you should hear the phone’s notice sound.";
    if (allow) allow.hidden = true;
    if (test) test.hidden = false;
    box.hidden = false;
    return;
  }
  text.textContent = "Allow notices so TL Check and Need Fixing pop up when the board is closed. A Chrome shortcut is not enough until this phone is registered.";
  if (allow) allow.hidden = !canAskPush();
  if (test) test.hidden = true;
  box.hidden = false;
}
async function subscribePush() {
  if (!canAskPush()) return false;
  const perm = Notification.permission === "granted" ? "granted" : await Notification.requestPermission();
  if (perm !== "granted") return false;
  const keyOut = await api("/api/push/key");
  if (!keyOut?.publicKey) return false;
  const reg = await navigator.serviceWorker.register("/sw.js");
  await navigator.serviceWorker.ready;
  const opts = {
    userVisibleOnly: true,
    applicationServerKey: urlBase64ToUint8Array(keyOut.publicKey),
  };
  let sub;
  try {
    sub = await reg.pushManager.subscribe(opts);
  } catch {
    const old = await reg.pushManager.getSubscription();
    if (old) await old.unsubscribe();
    sub = await reg.pushManager.subscribe(opts);
  }
  const raw = sub.toJSON();
  raw.userAgent = navigator.userAgent;
  const out = await api("/api/push/subscribe", raw);
  if (out && !out.error) {
    localStorage.setItem(PUSH_OK_KEY, String(Date.now()));
    return true;
  }
  localStorage.removeItem(PUSH_OK_KEY);
  return false;
}
async function sendTestPing() {
  const ok = await subscribePush();
  if (!ok) return { sent: false, registered: false, detail: "" };
  const out = await api("/api/push/test", {});
  if (out && out.error) {
    return { sent: false, registered: Boolean(out.subscribed), detail: String(out.error) };
  }
  return {
    sent: Boolean(out && Number(out.sent) > 0),
    registered: Boolean(out && out.subscribed),
    detail: String((out && out.detail) || ""),
  };
}
function testPingToast(result) {
  if (result.sent) return "Test ping sent. Lock the phone — a popup should appear.";
  if (!result.registered) return "Test ping did not send. Open the board icon, then try again.";
  const extra = String(result.detail || "").trim();
  return extra
    ? `Phone is registered, but the test ping did not send. ${extra}`
    : "Phone is registered, but the test ping did not send.";
}
async function runPhonePings() {
  try {
    const ok = await subscribePush();
    if (!ok) {
      paintPushHint({ force: true });
      renderPhoneBar();
      toast("Could not turn pings on");
      return;
    }
    const result = await sendTestPing();
    if (result.sent) playNoticeSound({ preview: true });
    paintPushHint(result.sent ? {} : { force: true });
    renderPhoneBar();
    toast(testPingToast(result));
  } catch {
    localStorage.removeItem(PUSH_OK_KEY);
    paintPushHint({ force: true });
    renderPhoneBar();
    toast("Could not turn pings on");
  }
}
async function stopPhonePings() {
  try {
    const reg = await navigator.serviceWorker.ready;
    const sub = await reg.pushManager.getSubscription();
    if (sub) {
      const raw = sub.toJSON();
      await api("/api/push/unsubscribe", { endpoint: raw.endpoint || "" });
      await sub.unsubscribe();
    }
  } catch {
    /* already gone */
  }
  localStorage.removeItem(PUSH_OK_KEY);
  const box = $("pushHint");
  if (box) box.hidden = true;
  renderPhoneBar();
  toast("Pings off on this phone");
}
async function onPingsToggle() {
  if (pushIsOn()) {
    await stopPhonePings();
    return;
  }
  if (Notification?.permission === "denied" || (isIOSPhone() && !isStandaloneApp())) {
    setNavOpen(false);
    paintPushHint({ force: true });
    return;
  }
  setNavOpen(false);
  await runPhonePings();
}
async function startPush() {
  if (isHoursPage() || isClient() || !isStudioHost()) return;
  if ("serviceWorker" in navigator) {
    try {
      await navigator.serviceWorker.register("/sw.js");
    } catch {
      /* older Safari */
    }
    if (!startPush.wired) {
      startPush.wired = true;
      navigator.serviceWorker.addEventListener("message", (e) => {
        const type = e.data?.type;
        const id = e.data?.taskId;
        if (type === "push-notice") {
          playNoticeSound();
          if (window.Feel) Feel.notify("notice");
          return;
        }
        if (type === "open-task" && id && state.db) openTask(id);
      });
    }
  }
  paintPushHint();
  if (Notification?.permission === "granted") {
    try {
      await subscribePush();
      renderPhoneBar();
    } catch {
      localStorage.removeItem(PUSH_OK_KEY);
    }
  }
}
function pendingTaskId() {
  try {
    return new URLSearchParams(location.search).get("task") || "";
  } catch {
    return "";
  }
}
function pingNewNotice() {
  playNoticeSound();
  toast("New on the board", { feel: "notice" });
}
function playNoticeSound(opts = {}) {
  if (!opts.preview && (!soundPrefs.on || soundPrefs.volume <= 0)) return;
  const level = Math.max(0.12, soundPrefs.volume);
  unlockNoticeSound().then(() => {
    try {
      if (!noticeAudio || noticeAudio.state !== "running") return;
      const t = noticeAudio.currentTime;
      const beep = (freq, at, dur, vol) => {
        const osc = noticeAudio.createOscillator();
        const gain = noticeAudio.createGain();
        osc.type = "triangle";
        osc.frequency.setValueAtTime(freq, t + at);
        gain.gain.setValueAtTime(0.0001, t + at);
        gain.gain.exponentialRampToValueAtTime(vol * level, t + at + 0.02);
        gain.gain.exponentialRampToValueAtTime(0.0001, t + at + dur);
        osc.connect(gain);
        gain.connect(noticeAudio.destination);
        osc.start(t + at);
        osc.stop(t + at + dur + 0.02);
      };
      beep(880, 0, 0.16, 0.48);
      beep(1319, 0.17, 0.24, 0.42);
    } catch {
      /* autoplay blocked until a tap on the desk */
    }
  });
}
["pointerdown", "keydown", "touchstart"].forEach((ev) => {
  document.addEventListener(ev, unlockNoticeSound, { capture: true });
});
document.addEventListener("visibilitychange", () => {
  if (document.visibilityState === "visible") {
    unlockNoticeSound();
    if (Notification?.permission === "granted" && !isHoursPage() && !isClient()) {
      subscribePush().catch(() => {});
    }
  }
});

function applyRemoteState(db) {
  const incoming = Number(db?.meta?.rev || 0) || 0;
  const current = Number(state.db?.meta?.rev || 0) || 0;
  // Drop stale long-poll payloads that lost the race with a newer local save.
  if (incoming && current && incoming < current) return;
  const openId = state.openId;
  const drawerOpen = Boolean($("drawerBg")?.classList.contains("show") && openId);
  const dirty = cardIsDirty();
  const before = unreadCount();
  const prev = drawerOpen ? state.db?.tasks?.find((row) => row.id === openId) : null;
  // Crew page: soft update only — full remount flashes chips and kills Add+.
  // applyState itself preserves local crews while crewGuardingLocal().
  // Money rates: never remount while NBU/Tax is focused (typing / arrows).
  if (state.view === "crew") {
    applyState(db, { render: false });
    if (!crewGuardingLocal()) refreshCrewCardsFromState();
  } else if (financeRatesBusy()) {
    applyState(db, { render: false, keepFinance: true });
    refreshFinanceFxViews();
  } else {
    applyState(db);
  }
  if (unreadCount() > before) pingNewNotice();
  if (!drawerOpen) return;
  const still = (db.tasks || []).some((row) => row.id === openId);
  if (!still) {
    closeDrawer({ force: true });
    toast("This project was removed");
    return;
  }
  const live = (db.tasks || []).find((row) => row.id === openId);
  if (state.openCard && live && state.openCard.id === live.id) Object.assign(state.openCard, live);
  if (live && cardRemoteStamp(live) !== state.cardOpenedStamp) {
    state.cardStale = true;
    paintCardWatch();
  }
  if (dirty) return;
  const sameFields = live && prev && cardRemoteStamp(live) === cardRemoteStamp(prev);
  const sameNotes = live && prev && commentStamp(live) === commentStamp(prev);
  if (uploadsBusy() || (sameFields && sameNotes)) {
    syncOpenCardFiles(live);
    return;
  }
  openTask(openId);
}

function stopLiveSync() {
  liveSyncOn = false;
  if (syncAbort) {
    syncAbort.abort();
    syncAbort = null;
  }
}

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function waitUntilVisible() {
  if (!document.hidden) return Promise.resolve();
  return new Promise((resolve) => {
    const on = () => {
      if (document.hidden) return;
      document.removeEventListener("visibilitychange", on);
      resolve();
    };
    document.addEventListener("visibilitychange", on);
  });
}

async function liveSyncLoop() {
  while (liveSyncOn) {
    if (document.hidden) {
      await waitUntilVisible();
      continue;
    }
    if (!isStudioHost()) {
      stopLiveSync();
      return;
    }
    if (!state.db || $("loginGate")?.hidden === false) {
      await sleep(1000);
      continue;
    }
    const ctrl = new AbortController();
    syncAbort = ctrl;
    const rev = Number(state.db?.meta?.rev || 0) || 0;
    try {
      const res = await fetch(`/api/sync?rev=${encodeURIComponent(rev)}&wait=20`, {
        credentials: "same-origin",
        headers: { Accept: "application/json" },
        signal: ctrl.signal,
      });
      const type = res.headers.get("content-type") || "";
      const out = type.includes("json") ? await res.json() : {};
      if (res.status === 401) {
        writeSession(null);
        showLogin();
        return;
      }
      if (out.error) {
        await sleep(2000);
        continue;
      }
      if (out.presence) {
        state.presence = out.presence;
        paintCardWatch();
      }
      if (!out.unchanged && out.state) applyRemoteState(out.state);
    } catch (err) {
      if (err && err.name === "AbortError") continue;
      await sleep(2000);
    }
  }
}

function startLiveSync() {
  if (liveSyncOn) return;
  if (state.previewMode || !apiAlive()) return;
  if (!isStudioHost()) return;
  liveSyncOn = true;
  liveSyncLoop();
}

document.addEventListener("visibilitychange", () => {
  if (document.hidden && syncAbort) syncAbort.abort();
});

function inboxOpen() {
  return $("inboxPanel") && !$("inboxPanel").hidden;
}
function setInboxOpen(open) {
  const panel = $("inboxPanel");
  const btn = $("inboxBtn");
  if (!panel || !btn) return;
  panel.hidden = !open;
  btn.setAttribute("aria-expanded", open ? "true" : "false");
  document.removeEventListener("pointerdown", onInboxOutside, true);
  if (open) {
    renderInboxList();
    setTimeout(() => document.addEventListener("pointerdown", onInboxOutside, true), 0);
  }
}
function onInboxOutside(e) {
  const panel = $("inboxPanel");
  const btn = $("inboxBtn");
  if (!panel || panel.hidden) return;
  if (panel.contains(e.target) || btn?.contains(e.target)) return;
  // Close notices but do not swallow — topbar seat / other controls stay live.
  setInboxOpen(false);
}
function renderInbox() {
  const N = window.LGNotices;
  const countEl = $("inboxCount");
  const btn = $("inboxBtn");
  if (!countEl || !btn || !N || !state.db) return;
  const unread = N.forPerson(state.db, me().id, true, noticeBoardOpts());
  countEl.hidden = !unread.length;
  countEl.textContent = unread.length > 9 ? "9+" : String(unread.length);
  btn.classList.toggle("has-unread", unread.length > 0);
  $("inboxAll").hidden = !unread.length;
  if (inboxOpen()) renderInboxList();
}
function inboxChipLabel(kind, notice) {
  const mark = (window.LGNotices?.KINDS?.[kind] || {}).mark || "";
  if (mark === "new" || kind === "task.landed") return "New";
  if (mark === "fix" || kind === "task.revision" || kind === "task.wip") return "Fix";
  if (mark === "preview" || kind === "task.preview" || kind === "task.sent" || /client/.test(String(kind || ""))) return "Client";
  return "Check";
}
function inboxItemHtml(n, { read = false } = {}) {
  const N = window.LGNotices;
  const mark = (N.KINDS[n.kind] || {}).mark || "none";
  return `<button type="button" class="inbox-item${read ? " is-read" : ""}" data-id="${escapeHtml(n.id)}" data-task="${escapeHtml(n.taskId || "")}">
              <span class="notice-chip notice-${mark}">${escapeHtml(inboxChipLabel(n.kind, n))}</span>
              <span class="inbox-item-text">
                <strong>${escapeHtml(stripFilePrefixText(N.titleOf(n)))}</strong>
                <small>${escapeHtml(stripFilePrefixText(N.detailOf(n)))}</small>
              </span>
            </button>`;
}
function renderInboxList() {
  const N = window.LGNotices;
  const list = $("inboxList");
  if (!list || !N || !state.db) return;
  const unread = N.forPerson(state.db, me().id, true, noticeBoardOpts());
  const kept = readClientNotices();
  if (!unread.length && !kept.length) {
    list.innerHTML = `<p class="inbox-empty">Nothing waiting for you.</p>`;
    return;
  }
  const groups = [];
  const map = new Map();
  for (const notice of unread) {
    if (!map.has(notice.kind)) {
      const group = { kind: notice.kind, items: [] };
      map.set(notice.kind, group);
      groups.push(group);
    }
    map.get(notice.kind).items.push(notice);
  }
  const unreadHtml = groups
    .map((group) => {
      return `<div class="inbox-group">
        <div class="inbox-kind">${escapeHtml(N.labelOf(group.kind, group.items[0]))} · ${group.items.length}</div>
        ${group.items.map((n) => inboxItemHtml(n)).join("")}
      </div>`;
    })
    .join("");
  const keptHtml = kept.length
    ? `<div class="inbox-group">
        <div class="inbox-kind">Read · stays on the card</div>
        ${kept.map((n) => inboxItemHtml(n, { read: true })).join("")}
      </div>`
    : "";
  list.innerHTML = unreadHtml + keptHtml;
  list.querySelectorAll(".inbox-item").forEach((el) => {
    el.addEventListener("click", async () => {
      const taskId = el.dataset.task;
      setInboxOpen(false);
      await ackNotices({ ids: [el.dataset.id] });
      if (taskId) openTask(taskId);
    });
  });
}
async function ackNotices(payload) {
  const out = await api("/api/notices/read", { personId: me().id, ...payload });
  if (out.state) applyState(out.state);
}

function placeFix13Chrome() {
  const topbar = document.querySelector(".topbar");
  const desk = $("deskToolbar");
  const views = $("views");
  const toolbar = $("toolbar");
  const meta = $("deskMeta");
  if (!topbar || !views || !desk) return;
  topbar.querySelectorAll(":scope > .cab-section-tabs").forEach((el) => el.remove());
  if (isPhone()) {
    topbar.classList.remove("fix13-head");
    desk.classList.remove("fix13-actions");
    meta?.classList.remove("fix13-meta");
    if (views.parentElement !== desk) desk.insertBefore(views, toolbar);
    return;
  }
  topbar.classList.add("fix13-head");
  desk.classList.add("fix13-actions");
  meta?.classList.add("fix13-meta");
  if (views.parentElement !== topbar) topbar.appendChild(views);
  const cabTabs = $("board")?.querySelector(".cab-section-tabs");
  if (cabTabs) topbar.appendChild(cabTabs);
  meta?.querySelectorAll(":scope > .pipe-bank").forEach((el) => el.remove());
  const showBank =
    activeClientId() === "playtika" && (state.view === "board" || state.view === "timeline");
  const bank = $("kpis")?.querySelector(".pipe-bank");
  if (showBank && bank && meta) meta.appendChild(bank);
}

function render() {
  if (!state.db) return;
  syncDirection();
  if (isClient() && state.view !== "report") state.view = "report";
  pinchPhoneView();
  document.documentElement.classList.toggle("client-page", isClientDoor());
  renderWho();
  renderChrome();
  renderPhoneBar();
  renderInbox();
  renderToolbar();
  renderKpis();
  renderLoad();
  renderBoard();
  placeFix13Chrome();
  paintBoardSegs();
}

$("monthPrev").addEventListener("click", () => setMonth(shiftMonth(state.month, -1)));
$("monthNext").addEventListener("click", () => setMonth(shiftMonth(state.month, 1)));
$("monthLabel").addEventListener("click", () => {
  if (isPhone()) openPhoneMonthSheet();
  else setMonth(calendarMonth());
});

$("who").addEventListener("change", (e) => {
  const next = person(e.target.value);
  state.roleId = e.target.value;
  state.selected.clear();
  state.designerFilter = null;
  state.hoursDir = null;
  state.hoursDone = false;
  state.view = next?.role === "finance" ? "close" : next?.role === "client" ? "report" : "board";
  if (next?.role === "finance") state.moneyClient = state.moneyClient || "all";
  setInboxOpen(false);
  if (state.session) writeSession({ ...state.session, seatId: e.target.value });
  const account = accountByEmail(state.session?.email);
  if (account && !account.lockRole) {
    api("/api/seat", { seatId: e.target.value }).then((out) => {
      if (out?.state) applyState(out.state);
    });
    return;
  }
  render();
});
$("inboxBtn")?.addEventListener("click", (e) => {
  e.stopPropagation();
  setSoundOpen(false);
  setInboxOpen(!inboxOpen());
});
$("inboxAll")?.addEventListener("click", async (e) => {
  e.stopPropagation();
  await ackNotices({ all: true });
  setInboxOpen(true);
});
$("soundBtn")?.addEventListener("click", (e) => {
  e.stopPropagation();
  setInboxOpen(false);
  setSoundOpen(!soundOpen());
});
$("soundToggle")?.addEventListener("click", (e) => {
  e.stopPropagation();
  soundPrefs.on = !soundPrefs.on;
  if (soundPrefs.on && soundPrefs.volume <= 0) soundPrefs.volume = 0.7;
  saveSoundPrefs();
  if (soundPrefs.on) playNoticeSound({ preview: true });
});
let soundPreviewTimer = 0;
$("soundVol")?.addEventListener("input", () => {
  const n = Number($("soundVol").value);
  soundPrefs.volume = Math.min(1, Math.max(0, (Number.isFinite(n) ? n : 70) / 100));
  soundPrefs.on = soundPrefs.volume > 0;
  saveSoundPrefs();
  clearTimeout(soundPreviewTimer);
  soundPreviewTimer = setTimeout(() => {
    if (soundPrefs.on && soundPrefs.volume > 0) playNoticeSound({ preview: true });
  }, 120);
});
document.addEventListener("click", (e) => {
  if (!e.target.closest("[data-who-pop], #whoPop")) closeWhoPop();
  if (!e.target.closest("[data-name-pop], #namePop")) closeNamePop();
  if (isPhone()) return;
  if (!$("inboxWrap")?.contains(e.target)) setInboxOpen(false);
  if (!$("soundWrap")?.contains(e.target)) setSoundOpen(false);
  if (teamPopOpen && !e.target.closest(".team-load")) {
    teamPopOpen = false;
    renderLoad();
  }
});
document.addEventListener("keydown", (e) => {
  if (e.key !== "Escape" || !teamPopOpen || isPhone()) return;
  teamPopOpen = false;
  renderLoad();
});
$("whoPop")?.addEventListener("mouseenter", () => {
  if (whoPopPinned) return;
  clearTimeout(whoPopTimer);
});
$("whoPop")?.addEventListener("mouseleave", () => {
  if (whoPopPinned) return;
  clearTimeout(whoPopTimer);
  whoPopTimer = setTimeout(closeWhoPop, 80);
});
window.addEventListener("scroll", closeWhoPop, true);
window.addEventListener("resize", closeWhoPop);
window.addEventListener("resize", () => {
  if (!state.db || state.view !== "board" || isPhone()) return;
  const short = Boolean(document.querySelector(".due span")?.textContent.includes("·"));
  const long = Boolean(document.querySelector(".due small"));
  if ((dueNarrow() && long) || (!dueNarrow() && short)) render();
});
paintSoundCtrl();
async function signOutNow(fromBtn) {
  const desk = $("signOut");
  if (desk?.classList.contains("is-busy")) return;
  const extra = fromBtn && fromBtn !== desk ? fromBtn : null;
  setBusy(desk, true, "Sign out");
  if (extra) setBusy(extra, true, "Sign out");
  try {
    stopLiveSync();
    stopCardPresence();
    await api("/api/logout", {});
    writeSession(null);
    state.roleId = "manager";
    state.view = "board";
    state.selected.clear();
    state.designerFilter = null;
    state.hoursDir = null;
    state.hoursDone = false;
    state.openId = null;
    $("drawerBg").classList.remove("show");
    document.documentElement.classList.remove("card-open");
    clearDrawerKeyboardInset();
    setNavOpen(false);
    // Client doors + /hours share the hours-host path family — leave them for
    // the root home so Studio / other client cabinets are reachable again.
    if (isHoursPage() || pathClientId()) {
      location.replace("/");
      return;
    }
    showLogin();
  } finally {
    setBusy(desk, false);
    if (extra) setBusy(extra, false);
  }
}
$("signOut").addEventListener("click", () => signOutNow($("signOut")));
// pointerup + elementFromPoint: survives live-sync replacing the pressed node
// before mouseup (click never fires on a detached button).
$("boardsNav")?.addEventListener("pointerup", (e) => {
  if (!primaryPointerUp(e)) return;
  const btn = hitFromPointer(e, $("boardsNav"), "button[data-nav]");
  if (!btn || !claimChromePointer(`nav:${btn.dataset.nav || ""}:${btn.dataset.client || ""}:${btn.dataset.dir || ""}`)) return;
  openClientNav(btn);
});
$("sideSwitch")?.addEventListener("click", (e) => {
  const btn = e.target.closest("[data-side-mode]");
  if (!btn || !isFinance()) return;
  sessionStorage.setItem("lg-side-mode", btn.dataset.sideMode);
  if (btn.dataset.sideMode === "pipeline" && cabinetViewOn()) {
    state.view = "board";
    render();
    return;
  }
  if (btn.dataset.sideMode === "cabinet" && !cabinetViewOn()) {
    openCabinetHours();
    render();
    return;
  }
  syncSideSwitch();
  renderBoardsNav();
});
$("views")?.addEventListener("pointerup", (e) => {
  if (!primaryPointerUp(e)) return;
  const tab = hitFromPointer(e, $("views"), ".view-tab[data-view]");
  if (!tab || !claimChromePointer(`view:${tab.dataset.view || ""}`)) return;
  const next = tab.dataset.view;
  if (!next || state.view === next) return;
  if (deferCardLeave(() => { state.view = next; render(); })) return;
  state.view = next;
  render();
});
$("phoneBar")?.addEventListener("pointerup", (e) => {
  if (!primaryPointerUp(e)) return;
  const btn = hitFromPointer(e, $("phoneBar"), "[data-phone-view]");
  if (!btn || !claimChromePointer(`phone:${btn.dataset.phoneView || ""}`)) return;
  const view = btn.dataset.phoneView;
  if (deferCardLeave(() => {
    releaseChromePointer();
    btn.dispatchEvent(new PointerEvent("pointerup", { bubbles: true, button: 0 }));
  })) return;
  setNavOpen(false);
  if (view === "inbox") {
    setInboxOpen(false);
    state.view = "inbox";
    render();
    return;
  }
  setInboxOpen(false);
  if (view === "board") {
    state.view = "board";
    render();
    return;
  }
  if (view === "overview" || view === "close" || view === "payouts") {
    state.view = view === "overview" ? "close" : view;
    if (state.view === "close") state.moneyClient = state.moneyClient || "all";
    render();
    return;
  }
  if (view === "ownerFinance") {
    if (!canOwnerFinance()) return;
    if (openOwnerFinance()) render();
    return;
  }
  if (view === "report") {
    state.hoursClient = "all";
    state.view = "report";
    render();
  }
});
$("navCabMoney")?.addEventListener("pointerup", (e) => {
  if (!primaryPointerUp(e)) return;
  if (!isFinance() || !claimChromePointer("cab:money")) return;
  setNavOpen(false);
  if (openCabinetMoney()) render();
  collapseRailFlyout();
});
function onNavOwnerFinance(e) {
  if (e?.type === "pointerup" && !primaryPointerUp(e)) return;
  if (!canOwnerFinance()) return;
  if (e?.type === "pointerup" && !claimChromePointer("cab:bank")) return;
  setNavOpen(false);
  if (openOwnerFinance()) render();
  collapseRailFlyout();
}
$("navCabOwnerFinance")?.addEventListener("pointerup", onNavOwnerFinance);
$("navCabOwnerFinance")?.addEventListener("click", (e) => {
  e.preventDefault();
  onNavOwnerFinance(e);
});
$("navCabHours")?.addEventListener("pointerup", (e) => {
  if (!primaryPointerUp(e)) return;
  if (!isFinance() || !claimChromePointer("cab:hours")) return;
  setNavOpen(false);
  if (openCabinetHours()) render();
  collapseRailFlyout();
});
$("navCabSettings")?.addEventListener("pointerup", (e) => {
  if (!primaryPointerUp(e)) return;
  if (!canOps() || !claimChromePointer("cab:settings")) return;
  setNavOpen(false);
  if (openCabinetSettings()) render();
  collapseRailFlyout();
});
$("railPin")?.addEventListener("click", (e) => {
  e.preventDefault();
  e.stopPropagation();
  if (!deskRailOn()) return;
  setRailPinned(!railPinned());
});
(() => {
  const side = $("sidebar");
  if (!side) return;
  side.addEventListener("pointerenter", () => {
    if (!deskRailOn() || railPinned()) return;
    clearTimeout(railLeaveTimer);
    setRailFlyout(true);
  });
  side.addEventListener("pointerleave", () => {
    if (!deskRailOn() || railPinned()) return;
    if (phoneSettingsOpen()) return;
    clearTimeout(railLeaveTimer);
    railLeaveTimer = window.setTimeout(() => collapseRailFlyout(), 160);
  });
})();
document.addEventListener("keydown", (e) => {
  if (e.key !== "Escape") return;
  if (phoneSettingsOpen()) return;
  collapseRailFlyout();
});
$("pushAllow")?.addEventListener("click", async () => {
  const go = $("pushAllow");
  if (go?.classList.contains("is-busy")) return;
  setBusy(go, true, "Allowing…");
  try {
    const ok = await subscribePush();
    if (ok) localStorage.removeItem(PUSH_SKIP_KEY);
    toast(ok ? "Pings on. Send a test ping, then lock the phone." : "Could not turn pings on");
    paintPushHint(ok ? {} : { force: true });
    renderPhoneBar();
  } catch {
    toast("Could not turn pings on");
  } finally {
    setBusy(go, false);
  }
});
$("pushTest")?.addEventListener("click", async () => {
  const go = $("pushTest");
  if (go?.classList.contains("is-busy")) return;
  setBusy(go, true, "Sending…");
  try {
    const result = await sendTestPing();
    if (result.sent) playNoticeSound({ preview: true });
    toast(testPingToast(result));
    paintPushHint(result.sent ? {} : { force: true });
    renderPhoneBar();
  } catch {
    toast("Test ping did not send");
  } finally {
    setBusy(go, false);
  }
});
function dismissPushHint() {
  localStorage.setItem(PUSH_SKIP_KEY, String(Date.now()));
  const box = $("pushHint");
  if (box) box.hidden = true;
}
$("pushHintClose")?.addEventListener("click", dismissPushHint);
document.querySelector(".board-title")?.addEventListener("click", () => {
  if (isPhone()) return;
});
$("phoneInboxAllTop")?.addEventListener("click", async () => {
  await ackNotices({ all: true });
});
$("phoneBankSync")?.addEventListener("click", () => {
  $("ownerFinSync")?.click();
});
$("phoneUserBtn")?.addEventListener("click", (e) => {
  e.preventDefault();
  e.stopPropagation();
  if (deskHopMenuRole) closeDeskHopMenu();
  else openDeskHopRolesMenu();
});
$("navScrim")?.addEventListener("click", () => setNavOpen(false));
document.addEventListener("click", (e) => {
  if (!phoneSettingsOpen()) return;
  if (e.target.closest("#phoneSettingsPop, #phoneSettingsBtn")) return;
  setPhoneSettingsOpen(false);
});
document.addEventListener("click", (e) => {
  const pop = $("loginSeatPop");
  if (!pop) return;
  if (e.target.closest("#loginSeatPop, #homeDoors")) return;
  // Outside doors + seat popup → back to home (doors stay put, popup closes).
  if (!document.documentElement.classList.contains("in-app") && state.loginDoor) {
    showHome();
  }
});
const onPhoneShellChange = () => {
  if (!isPhone()) setNavOpen(false);
  syncRailChrome();
  if (state.db) render();
  paintPushHint();
};
phoneShellQuery().addEventListener("change", onPhoneShellChange);
window.matchMedia("(orientation: portrait)").addEventListener("change", onPhoneShellChange);
window.matchMedia("(hover: hover) and (pointer: fine)").addEventListener("change", onPhoneShellChange);
$("delCancel").onclick = () => $("delModal").classList.remove("show");
$("delConfirm").onclick = () => confirmDeletePerson();
$("delMove").addEventListener("change", () => {
  $("delConfirm").disabled = !$("delMove").value;
});
$("delModal").addEventListener("click", (e) => {
  if (e.target === $("delModal")) $("delModal").classList.remove("show");
});
$("pasteClose").onclick = () => $("pasteModal").classList.remove("show");
$("pasteText")?.addEventListener("keydown", (e) => {
  if (e.key !== "Enter" || e.shiftKey || e.isComposing) return;
  e.preventDefault();
  $("pasteCopy")?.click();
});
$("pasteCopy").onclick = async () => {
  const btn = $("pasteCopy");
  if (btn?.classList.contains("is-busy")) return;
  setBusy(btn, true, "Copying…");
  try {
    await copyForClient($("pasteText").value);
  } finally {
    setBusy(btn, false);
  }
};
$("pasteModal").addEventListener("click", (e) => {
  if (e.target === $("pasteModal")) $("pasteModal").classList.remove("show");
});
$("taskDelCancel")?.addEventListener("click", closeTaskDelete);
$("taskDelConfirm")?.addEventListener("click", confirmDeleteTasks);
$("taskDelModal")?.addEventListener("click", (e) => {
  if (e.target === $("taskDelModal")) closeTaskDelete();
});
$("createTaskCancel")?.addEventListener("click", closeCreateTask);
$("createTaskName")?.addEventListener("input", refreshCreateGo);
$("createTaskMonth")?.addEventListener("change", refreshCreateMonthHint);
$("createTaskForm")?.addEventListener("submit", (e) => {
  e.preventDefault();
  submitCreateTask();
});
$("createTaskModal")?.addEventListener("click", (e) => {
  if (e.target === $("createTaskModal")) closeCreateTask();
});
$("emailCancel").onclick = () => $("emailModal").classList.remove("show");
$("emailText")?.addEventListener("input", refreshEmailGo);
$("emailApply").onclick = async () => {
  const go = $("emailApply");
  if (go?.disabled || go?.classList.contains("is-busy")) return;
  const err = $("emailErr");
  const wait = $("emailWait");
  if (err) err.textContent = "";
  const text = String($("emailText")?.value || "");
  if (!text.trim()) {
    if (err) err.textContent = "Paste NAME 0.3 shift, one per line";
    return;
  }
  const now = calendarMonth();
  if (state.month < now) {
    const ok = await LG.confirm({
      title: `Add to ${monthLabel(state.month)}?`,
      text: `The board is on ${monthLabel(state.month)}. Add these projects there, or cancel and switch to ${monthLabel(now)}?`,
      ok: "Add",
    });
    if (!ok) return;
  }
  if (wait) wait.hidden = false;
  setBusy(go, true, "Adding…");
  const cancel = $("emailCancel");
  if (cancel) cancel.disabled = true;
  let out = {};
  try {
    out = await api("/api/parse-email", {
      text,
      month: state.month,
      role: me().role,
      actorId: me().id,
    });
  } finally {
    if (wait) wait.hidden = true;
    setBusy(go, false);
    if (cancel) cancel.disabled = false;
  }
  if (out.error || !out.state) {
    if (err) err.textContent = out.error || "Could not create tasks";
    toast(out.error || "Could not create tasks");
    return;
  }
  applyState(out.state);
  $("emailModal").classList.remove("show");
  $("emailText").value = "";
  toast(
    `On the board: ${out.added || 0} new · ${out.updated || 0} hours updated. Drive and Excel catch up in the background.`
  );
};
function forwardOverlayHit(x, y, ignoreRoot) {
  releaseChromePointer();
  const under = document.elementFromPoint(x, y);
  if (!under || (ignoreRoot && ignoreRoot.contains(under))) return;
  const hit = under.closest(
    "a, button, [data-status-pop], [data-who-pop], [data-name-pop], .side button, .side a, .nav-link, .nav-item, .ios-seg, .team-chip, .month-btn, .desk-hop-trigger, .desk-hop-menu-item, .view-tab, .row, .phone-card, .phone-board-card"
  );
  if (hit && !hit.disabled) hit.click();
}
$("drawerBg").addEventListener("pointerdown", (e) => {
  if (e.target !== $("drawerBg")) return;
  e.preventDefault();
  e.stopPropagation();
  const x = e.clientX;
  const y = e.clientY;
  const bg = $("drawerBg");
  if (bg) bg.style.pointerEvents = "none";
  Promise.resolve(closeDrawer()).finally(() => {
    requestAnimationFrame(() => {
      if (bg) bg.style.pointerEvents = "";
      forwardOverlayHit(x, y, bg);
    });
  });
});
$("statusPopClose")?.addEventListener("click", closeStatusPop);
// Anchored popups use pointer-events:none on the backdrop, so outside clicks
// never hit #statusPopBg. Capture on the document closes the popup and leaves
// the click for the control underneath.
document.addEventListener("pointerdown", onStatusPopOutsidePointerDown, true);
// Outside click closes the status sheet AND activates whatever was under the dimmer
// (sidebar, another status chip, etc.) so the first click is not "eaten".
$("statusPopBg")?.addEventListener("pointerdown", (e) => {
  if (e.target !== $("statusPopBg")) return;
  e.preventDefault();
  e.stopPropagation();
  const x = e.clientX;
  const y = e.clientY;
  const bg = $("statusPopBg");
  if (bg) bg.style.pointerEvents = "none";
  closeStatusPop();
  requestAnimationFrame(() => {
    if (bg) bg.style.pointerEvents = "";
    forwardOverlayHit(x, y, bg);
  });
});
document.addEventListener("keydown", (e) => {
  if (e.key !== "Escape") return;
  if ($("whoPop")?.classList.contains("show")) {
    closeWhoPop();
    return;
  }
  if ($("statusPopBg")?.classList.contains("show")) {
    closeStatusPop();
    return;
  }
  if (inboxOpen()) {
    setInboxOpen(false);
    return;
  }
  if ($("personCardBg") && !$("personCardBg").hidden) {
    closePersonCard();
    releaseChromePointer();
    return;
  }
  if ($("taskDelModal")?.classList.contains("show")) {
    closeTaskDelete();
    return;
  }
  if ($("pasteModal")?.classList.contains("show")) {
    $("pasteModal").classList.remove("show");
    return;
  }
  if ($("createTaskModal")?.classList.contains("show")) {
    closeCreateTask();
    return;
  }
  if ($("emailModal")?.classList.contains("show")) {
    $("emailModal").classList.remove("show");
    return;
  }
  if ($("drawerBg")?.classList.contains("show")) closeDrawer();
});

probeStudioApi()
  .then(async () => {
    // Published Cursor host serves static files only — no Python /api.
    // Open the baked preview board immediately so you can just look.
    // Tunnel / local canary must NEVER fall into the "open board.lisenbart.games" dead end.
    if (!apiAlive()) {
      if (isTunnelHost() || isLocalHost()) {
        showLogin();
        return;
      }
      await openStaticPreview();
      return;
    }
    const meOut = await api("/api/me");
    if (!meOut || meOut.error || !meOut.session) {
      try {
        const verRes = await fetch("/api/version", { cache: "no-store" });
        const ver = verRes.ok ? await verRes.json() : null;
        adoptVersionFeatures(ver);
        if (ver && ver.mirror) {
          await openMirrorDesk();
          return;
        }
      } catch (_) {}
      if (isCursorAppHost() || bootFlags()?.published || bootFlags()?.cursorOpen) {
        showLogin();
        return;
      }
      showLogin();
      return;
    }
    state.previewMode = false;
    applyState(meOut.state, { render: false });
    state.month = calendarMonth();
    await refreshClientRegistry({ quiet: true });
    adoptPreferredMonth(knownClientId(meOut.session.clientId || state.boardClient));
    if (!applySession(meOut.session)) {
      showLogin();
      return;
    }
    adoptWorkBoard();
    adoptPreferredMonth(knownClientId(activeClientId()));
    if (meOut.session.role === "client" || String(meOut.session.email || "").includes("@lg-board")) {
      const want = clientLink(meOut.session.clientId || (String(meOut.session.email || "").includes("slotomania") ? "slotomania" : "superplay"));
      const here = `${location.origin}${location.pathname.replace(/\/$/, "") || "/"}`;
      if (here !== want.replace(/\/$/, "")) {
        location.replace(want);
        return;
      }
    }
    enterStudio();
    render();
    markBoardReady();
    const tid = pendingTaskId();
    if (tid) openTask(tid);
  })
  .catch(() => {
    if (isTunnelHost() || isLocalHost()) {
      showLogin();
      return;
    }
    return openStaticPreview();
  });
