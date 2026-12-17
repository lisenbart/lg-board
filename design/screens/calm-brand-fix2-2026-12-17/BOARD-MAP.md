# Lisenbart Board — full design map · "Calm · Brand" · 17 Dec 2026 (rev 2 — with FIX2)

Source of truth for the visual re-skin of the LIVE board (canary http://127.0.0.1:43161, `assets/app.js?v=570`, `assets/board.css?v=390`).
Pictures: `screens/*.png` (1440 px wide). Tokens: `tokens-calm.css`.

**The rule of this job:** change how things LOOK. Keep every data source, API call, `state.*` field, render function, permission check and status transition exactly as they are — except the short list of approved structure changes in §6. If a screen in `screens/` shows a field the front does not have today, do NOT invent it: keep what the front shows, in the new style.

---

## 1. Information architecture (who sees what)

```
SIDEBAR (dark, #1c1433)
├─ LG logo (yellow)
├─ PIPELINE                         every studio seat
│   ├─ SuperPlay  › MGX · Playables
│   ├─ Playtika   › MGX
│   └─ Slotomania › Playables
└─ CABINET ●                        DL ONLY (role "finance"). Nobody else — not LP, not TL/MD/AD/DEV.
    ├─ Hours       view "report"
    ├─ Money       tabs: Month (view "close") · Payouts (view "payouts") · Bank (view "ownerFinance")
    └─ Settings    tabs: Clients (view "cabinets") · Team (view "team") · Crew (view "crew")

TOP BAR (every page): title · month switch · ……… · bell (For you) · avatar menu
AVATAR MENU: name + seat · Seat switch (canary only) · Sound · Pings · Sign out
CLIENT DOOR (/superplay, /playtika …): own layout, no sidebar, 6 client states
```

| Seat | Sidebar | Pipeline tabs | Status pop |
|---|---|---|---|
| DL (finance) | Pipeline + Cabinet | Pipeline · Excel · How it works | full list, title "Status" |
| LP (manager) | Pipeline only | Pipeline · Excel · How it works | full list, title "Status" |
| TL / MD / AD / DEV | Pipeline (own clients only) | My projects · Excel · How it works | next steps only, title "Next step" |
| Client | — (client door) | — | — |

## 2. Page template (desktop)

```
┌ sidebar ┬──────────────────────────────────────────────────────────────┐
│         │ TOP BAR 52px: [client mark] Title  ‹ Month ›  ……  🔔  avatar │
│         │ TABS (if any) 14px, active = plum text + 2px plum underline  │
│         │ ┌ content, max 1120px, left-aligned, padding 20px 24px ────┐ │
│         │ │ toolbar: filters (left) ……… secondary · PRIMARY (right)  │ │
│         │ │ key numbers (KPI row) — when the page has them           │ │
│         │ │ table / list (white card)                                │ │
│         │ │ note (12px muted)                                        │ │
│         │ └──────────────────────────────────────────────────────────┘ │
└─────────┴──────────────────────────────────────────────────────────────┘
```
- Content never stretches to the window. **The page is as wide as its table** (fixed column widths, see FIX2-LIST.md §2); toolbar, KPI row and notes take that same width. The primary button's right edge lines up with the table's right edge.
- One primary button per screen. Primary = plum (`--primary`), never yellow.
- English everywhere (see §7 for strings to translate).

## 3. Components

| Component | Spec | Today in code |
|---|---|---|
| Primary button | h32, radius 6, plum bg, white 13px/500, padding 0 14px | `.btn` variants, `#btnCreateTask`, Add client, Save (yellow today → plum) |
| Secondary button | h32, white, 1px `--line-strong`, ink text | `.btn` |
| Ghost button | no border, muted text (More ⋯, Cancel in pops) | — |
| Filter chip | h32, radius 16, 1px `--line-strong`; active: `--brand-plum-soft` bg, plum border + text; count in muted `<i>`; client chips have 8px colour dot; first chip is **All** where the view supports all-clients | `.money-chip`, `.kpi-chip`, client chips in Hours/Payouts/Crew |
| Tabs | 14px; active plum, 600, 2px underline; inactive muted | `.view-tab`, `.ios-segment.studio-tabs.cab-section-tabs`, `.fin-tab` |
| Status label | flat rectangle: width `--pill-w` 140, h28, radius 4, white 13px/500, NO stripes/borders/rounded pill | `.pill`, `.status-btn`, `.st-*`, `.status-*` |
| Status pop | see §5 | `#statusPopBg`, `.status-pop-grid`, `.status-pop-group` |
| Table | white card, 1px line, radius 8; header 34px 12px muted, sentence case (no uppercase); row 40px; numbers right + tabular; total row `--surface-total` 500 | `.sp-table`, `.xl-table`, `.fin-table`, `.owner-fin-table`, rows `.row` |
| Group row | 40px, title 15px/600 in group colour + count; 6px inset left bar in the same colour on the group row AND its rows | board groups (`.group`), Team groups, Hours line groups |
| KPI row | 4 equal cards, white, radius 8, label 12px muted above, value 22px/600 | `#kpis`, `.kpi-strip`, `.fin-kpis`, `.kpis` |
| Hero KPI | ONE per page: `--hero-bg` card, label `--hero-label`, value `--hero-figure` (yellow) | new class on the existing key KPI (Studio remainder, To pay, Yours after debt, hour bank) |
| Empty section | ONE line card: **Section name** · no … this month (13px muted) | `.io-empty`, empty blocks in Payouts |
| Drawer (side panel) | right, `--drawer-w`, header (code + title + state + ✕), sections with 11px caps labels, footer: More ⋯ (left) · Cancel · Save (right) | `#drawer`, `.drawer-head`, `.drawer-body` |
| Popover / menu | white, radius 8, `--shadow-pop`; current item `--brand-plum-soft`; Escape and outside click close it | `#deskHopMenu`, `#inboxPanel`, `#soundPanel`, `#whoPop` |
| Late date | `--danger` text only (no pill) | `.due-late` |
| Avatar | 28px circle, initial, person colour | `.avatar`, `.who-face` |

## 4. Screens (view key → render function → what changes)

Every screen keeps its data. "Change" lists only visual/layout work unless marked **[S#]** (approved structure change, §6).

### PIPELINE
**P1 Pipeline board** — `view "board"` · `renderBoard`, `renderToolbar`, `renderKpis` · screen `C01Pipeline.png`
- Toolbar: quick filters as chips (All open · Late · LP check · Back from client · With client · Who), search, More ⋯, primary **+ New task** (`#btnCreateTask`) at the right edge of the table.
- Table columns (unfrozen order, by importance): Project · Status · Dead line · Who · Links · Hours. Columns with no data for this seat are hidden, not shown empty.
- Groups by dead line: Late (`--group-late`) · Due this week (`--group-week`) · Later (`--group-later`). Closed tasks collapsed in one line.
- Playtika: the hour-bank KPI strip (`kpiPtCarry…kpiPtLeft`) becomes ONE muted line in the toolbar: "Hour bank · **371 of 400 left**" (DL click still opens `#ptBankPanel`) **[S4]**.

**P2 Task card** — `#drawer` · screen `C02TaskCard.png`
- Same sections as today (Brief · Client notes · Storyboard · Status history · Who · Hours). Flat sections divided by lines, no nested boxes.
- Header: code + task name · status label · Dead line · Hours · avatars. "Your job" line under it (soft yellow `--accent-soft`).
- Footer: More ⋯ · Cancel · Save (plum).

**P3 My projects (TL/MD/AD/DEV)** — `view "board"` for exec seats · screen `C03MyWork.png`
- "Next up" card on top (the one task that needs this person now) with the primary action.
- Two groups: "My work · you move these" (`--phase-work`), "Waiting on others · nothing to do now" (`--phase-review`).

**P4 Excel** — `view "excel"` · `renderExcelSheet` · screen `C08Excel.png`
- Same table, Calm table style, groups "Rates" (grey) and the month (`--phase-work`). Excel is a copy of the client's file: zeros stay as `0,0` (confirmed by DL). Buttons Read Drive · Open on Drive (secondary, right).

**P5 How it works** — `view "guide"` · `renderGuide` · screen `C09HowItWorks.png`
- Status legend (label + one line) and numbered pipeline steps. Title "How it works" (not "Як це працює").

**P6 For you (notices)** — `#inboxPanel` / `view "inbox"` · screen `C13Notices.png`
- Popover 420px from the bell. Tag (Check / New) + task + "who · what · when". "Mark all read" ghost.

**P7 Status pop** — `openStatusPop` · screen `C16StatusMap.png` — see §5.

### CABINET (DL only)
Order follows the month close: Hours → Money·Month → Payouts → Bank. Screen `K00CabinetMap.png`.

**C1 Hours** — `view "report"` · `renderClientReport`, `renderPlaytikaBankPanel` · screen `K01Hours.png`
- Toolbar: client chips · Download Excel (secondary, right).
- Playtika hour bank as the HERO block on top (dark card: Ordered · Used · **Left** in yellow + meter), width = table width (700px) **[S3]**.
- Table: Project · Status · Shifts · Hours, grouped by client · line; total row. A client with no hours = one empty line.
- "All" chip only if the view can already render all clients in sequence; otherwise keep per-client chips.

**C2 Money · Month** — `view "close"` · `renderClose` · screen `K02MoneyMonth.png`
- Tabs Month · Payouts · Bank; page title "Money" on all three **[S2]**.
- Client chips (All first — supported today via `state.moneyClient`). Keep the existing period control (`.money-period-preset` / month switch) — style it like the month switch.
- KPI row: Client in · After tax · Crew payable · **Studio remainder (hero)**.
- Table: Client · Billing · Client in · After tax · Crew · Studio; "—" when nothing billed; total row.
- Loading: a thin muted line "Loading 1 of 1 months…" above the table, not a block that pushes the layout.

**C3 Money · Payouts** — `view "payouts"` · `renderPayouts`, `renderEmployees`… · screen `K03Payouts.png`
- Toolbar: client chips · USD/UAH input + source label (no word "fallback").
- KPI row: **To pay (hero)** · In UAH · Paid · People.
- Sections (MGX hourly · Playables hourly · Playables fixed): an empty section is ONE line.
- Table: Person · Seat · Packs · Base $ · FOP 6 % · Pay $ · UAH (`68 853,44 ₴`) · Paid (To pay → Paid chip, green when paid) · Payout (IBAN/Card •••• Copy). Act stays where it is today, styled as ghost button.
- Check: payout method label must match the column (today Анна shows "card" in the subtitle and "IBAN" in the column).

**C4 Money · Bank** — `view "ownerFinance"` · `renderOwnerFinance` · screen `K04Bank.png`
- This is today's "Фінанси". Moves under Money as the Bank tab; sidebar item `#navCabOwnerFinance` is removed **[S2]**. Visible only when `canOwnerFinance()`.
- Header line: Updated … · FX … ₴/$ · source; primary **Sync Monobank** at the right.
- KPI row: On FOP accounts · Owed to team (red) · Tax reserve 6 % · **Yours after debt and reserve (hero)**.
- Tables: Accounts · Owed to team · Client payments in. All strings in English.
- Empty state (no snapshot): one card "No bank data yet. Press Sync Monobank." — not floating text.

**C5 Settings · Clients** — `view "cabinets"` · `renderCabinets` · screen `K05SettingsClients.png`
- List as a table: Client · Billing · Boards · Rates (with units) · State; primary **+ Add client** right.
- Clicking a client opens it in the right drawer (same fields as today's inline expand: Identity · Billing · Boards & rates · Google Drive) **[S7]**. Footer: More ⋯ (Archive inside) · Cancel · Save.
- Rates show their unit next to the input, taken from the data: some rates are per hour, some per pack (both exist today). Never hard-code one unit.
- While `cabinetList` loads: show "Loading clients…", never "No cabinets yet." **[S8]**.

**C6 Settings · Team** — `view "team"` · `renderTeam` · screen `K06SettingsTeam.png`
- Remove the Role filter (`team-filter-pop`, `teamGroupFilter`) **[S6]**. Groups by role stay (Finance · Line Producer · Team Lead · Motion design · Art Director · Programmer), each with its colour.
- Primary **+ Add person** right. "Missing" payout in `--danger`.
- Row opens the existing person card (`.person-card-modal`) — style as drawer.

**C7 Settings · Crew** — `view "crew"` · `renderCrew` · screen `K07SettingsCrew.png`
- Client chips; table Line · Offered first in Who · + Add; grouped by client. DL only **[S1]**.

**C8 Avatar menu** — `#deskHop`, `#deskHopMenu`, `#whoBox` · screen `K08AvatarMenu.png`
- Header: name + seat. Seat switch list (canary only, as today). Then Sound, Pings (toggles), Sign out (red).
- The sidebar gear (`#sideFoot` settings pop) is removed — its controls live here **[S5]**.
- Seat rows: "CODE · Name · Role" once (today the name repeats: "Анастасія · Line Producer · Анастасія").

**C9 LP / other seats** — screen `K09LPNoCabinet.png`: sidebar has NO Cabinet block at all **[S1]**.

### OTHER
**O1 Client door** — `/superplay`, `/playtika` · screen `C14ClientDoor.png`
- One layout for every client. Header: client mark · "Production board" · month · "by Lisenbart Games". No seat switcher.
- Statuses: the 6 client states only — Ready to Start (orange) · WIP (blue) · Client review (pink) · On Pause (dark) · Cancelled (wine) · Closed (green). Internal keys unchanged.

**O2 Login** — `#loginGate` · screen `C15Login.png`
- Client | Studio segmented control (active plum), seat list as one card. Canary · no PIN note.

**O3 Phone** — keep the phone layout exactly as it is (phone-only design). It inherits the new tokens (colours, font); do not restructure it.

## 5. Status system

Colours (all white text): Start `#fdab3d` · Work `#0086c0` · Studio check `#a25ddc` · Client `#ff158a` · Fix `#e2445c` · Done `#00c875` · Paused `#333333` · Stopped `#bb3354`.
Action chips in the pop: Send to LP / Send to TL / Send to DEV → studio-check colour; Send to client / Send preview → client colour.

Pop (no logic change — `statusPopChoices`, `playableLpPopLayout`, `statusPopForceCheck` stay):
- LP/DL: centred sheet, title "Status", "now: X" right; action row on top (Send to client / Send preview) when the code adds it; then rows per phase: 100px phase label (11px caps muted) + chips 150px wide, 2 per row. Current status: ring `0 0 0 2px #fff, 0 0 0 4px var(--ink)`.
- Performers: small pop under the pill, title "Next step", flat chips; wait text in muted 13px when there is no step.
- Full per-seat map: `screens/C16StatusMap.png` (Playables 17 statuses, SuperPlay MGX 9, Playtika MGX 10; next-step table for AD/MD/DEV/TL).

## 6. Approved structure changes (the ONLY non-visual edits)

| # | Change | Where |
|---|---|---|
| S1 | Cabinet is DL-only. `navCabSettings.hidden = !dl` (not `!peopleSeat`); guard `team/crew/cabinets/payouts/close/report/ownerFinance` views with `isFinance()` → others go to "board". LP loses Crew. | nav visibility block near `navCabMoney`, view guard in render |
| S2 | Sidebar Cabinet = Hours · Money · Settings (this order). Money has tabs Month (`close`) · Payouts (`payouts`) · Bank (`ownerFinance`). Remove `#navCabOwnerFinance`. `boardHeading()` returns "Money" for all three. | sidebar markup, `boardHeading`, tab strip |
| S3 | Hours: Playtika hour bank moves to the top of the page as hero, width = table. | `renderClientReport` / bank markup |
| S4 | Pipeline (Playtika): hour-bank KPI strip → one line "Hour bank · N of M left"; DL click still opens `#ptBankPanel`. | `playtikaBankTopKpisHtml`, `#kpis` |
| S5 | Sound · Pings · Sign out move into the avatar menu; remove sidebar gear on desktop (phone keeps `#phoneSettingsBtn`). Move FIRST, then hide: `#signOut` and `#soundWrap` carry `hidden` in markup. | `#sideFoot`, `#deskHopMenu` |
| S6 | Team: remove Role filter; + Add person primary at the right. | `renderTeam`, `team-filter-pop` |
| S7 | Settings · Clients: client opens in the right drawer instead of inline accordion; Archive inside More ⋯. Same fields, same save API. | `renderCabinets`, `cabinetsExpanded` |
| S8 | No false empty states while loading (Clients list, Money months). | `renderCabinets`, `renderClose` |
| S9 | Bugs: `[hidden]` must hide (global rule); on Bank/Finance no Pipeline item is highlighted; Escape + outside click close every popover; seat names not repeated. | CSS, nav active logic, popovers |

Anything else that looks like a structure change in the screens is a mistake in the screens — ask, don't build.

## 7. Copy & formats
- English only. Translate: "Фінанси" → Bank tab; "Як це працює · {client}" → "How it works"; all strings in `renderOwnerFinance` (e.g. "Немає даних. Натисни Sync." → "No bank data yet. Press Sync Monobank.", "Оновлено" → "Updated", "Фінанси доступні лише власнику." → remove, view is guarded).
- "No cabinets yet." → "No clients yet." (only after load).
- Numbers: USD `$1,234.56` (comma thousands, point decimal). UAH `68 853,44 ₴` (space thousands — use a no-break space, comma decimal, space before ₴). Confirmed by DL. Empty value = "—" in money tables. Excel keeps `0,0` like the client's file.
- Dates: "15 Dec · 2 days late", "18 Dec · tomorrow".

## 8. Acceptance checklist (canary, 1440×900)
- [ ] DL: sidebar Cabinet shows Hours · Money · Settings; each opens; only one sidebar item active at a time.
- [ ] LP, TL, MD, AD, DEV: no Cabinet block, no dead items; direct view switch to a cabinet view falls back to board.
- [ ] Every primary button is plum; yellow appears only on logo, sidebar marker, hero figure, Cabinet dot.
- [ ] Status labels: flat, white text, exact colours in §5, no stripes; pop matches `C16StatusMap.png` for each seat.
- [ ] No page content wider than 1120px; primary button aligned with the table edge.
- [ ] Money tabs Month · Payouts · Bank; Bank = old Finance data, English.
- [ ] Hours: hour bank on top for Playtika; Pipeline Playtika shows the one-line bank.
- [ ] Avatar menu holds Sound, Pings, Sign out; Escape closes it.
- [ ] Team has no Role filter; Clients open in the drawer; no "No cabinets yet." flash.
- [ ] Client door: 6 states in the new colours, no seat switcher.
- [ ] Phone: same layout as before, new colours only.
- [ ] Same numbers on every Cabinet page before and after the change (compare Money · Month, Payouts totals, Hours totals for December 2026).
