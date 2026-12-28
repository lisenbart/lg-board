# Lisenbart Board — redesign spec (visual 1:1)

> See also `DESIGN-SPEC-ADDENDUM.md` (login, client doors, How it works, person card, client panel, LP / performer views, per-board tables, full task cards, Hours bank, Money one-client view, all Payouts groups, phone Hours / Payouts / Bank, empty states). Where the addendum and this file differ, the addendum wins.
> Money figures on all screens are examples.

Reference for every screen: `screens/<ID>.png` (what it must look like) and `reference/<ID>.html` (open in Chrome, inspect sizes/colours).
Reference HTML uses mockup class names — **do not copy its markup or class names into the board**. Rebuild the look on the board's own DOM and render functions.

Selector / function names below come from `assets/app.js` v605 + `board.css` v429 (read on 28 Dec). **Verify each one in the current code before changing it**; if a name moved, find the element by role (same function, same data) and keep going.

---

## 0. Global rules (R00)

**Colour.** Text is only `--rd-ink / --rd-ink-2 / --rd-muted`. No coloured text anywhere (no red dates, no blue group titles, no plum links in tables).
Colour lives only in: status capsules (`--st-*`), the red dot for "late", the red "!" square for urgent, the red counter badge, avatars, client dots in the sidebar. `--rd-accent` (plum) = the one primary button per screen + active stepper arrows + small action links inside cards ("+ Add", "Show", "Paste").
Main figure on cabinet pages = grey cell `--rd-hero` (never dark, never plum).

**No wrapping.** Every table cell is one line: `white-space:nowrap; overflow:hidden; text-overflow:ellipsis`. Rows have fixed height (`--rd-row-h` 48px desktop, 50px phone). Only the Project column stretches (`minmax(…,1fr)`); all others are fixed widths.

**Desktop never becomes the phone UI.**
- The phone UI stays exactly as now: only when `html.phone-ui` (= `in-app && isPhone()`), never by window width.
- Desktop: `html:not(.phone-ui) body { min-width: 900px; }` — under 900px the page scrolls sideways, nothing reflows, no list mode.
- Breakpoints follow the **content width** (container query on the main area, e.g. `.main { container-type:inline-size; container-name:main }`), not the window.
  - content > 1000px: full layout (R01 / R02).
  - content ≤ 1000px (R03): columns tighten (`Project minmax(170px,1fr) · Status 156 · Dead line 118 · Who 64 · Result 88`), capsule 144px, dead line on one line `● 7 Dec · 21d`, Open Drive / Copy link / search become icon buttons (label hidden), seat chip drops "Finance", tile bars hidden in the load tile.
- Window 900–1100px: the sidebar cannot be pinned — hovering the rail opens it **over** the content (current `rail-open` behaviour), the pin button is hidden. ≥1100px: pin works as now (`rail-pinned`).

**Sizes.** Page padding 32px left/right, 22px top. Gaps: 16px between title row / toolbar / tiles / table. Card radius 12, tile radius 14, pills fully rounded.

---

## 1. Shell

### 1.1 Sidebar — V3 (Pipeline | Cabinet switch)
Ref: R01 (pinned, Pipeline), R11/R12 (pinned, Cabinet), rail in R02–R10, R13–R17.
- Dark (`--rd-side`). Pinned width 232px, auto-hidden rail 64px — keep the existing `rail-slim / rail-pinned / rail-open` classes, `railPinned()`, `setRailPinned()`, `syncRailChrome()`.
- **Top:** logo square (yellow, 30px, "LG") + "Lisenbart Board" + pin button (yellow square = pinned).
- **Switch under the logo (DL only — only where Cabinet is shown today):** segmented `Pipeline | Cabinet`, track `--rd-side-2`, selected `--rd-side-on-2`.
  - Pipeline mode: clients with colour dot + red badge with the late/attention count already shown today; lines indented under the open client (MGX, Playables); selected line `--rd-side-on` bg, white 600.
  - Cabinet mode: three larger items with icon + one grey sub-line: Hours ("hour bank, shifts"), Money ("month, payouts, bank"), Settings ("clients, team, crew").
  - The switch only changes what the sidebar lists; it must follow the current view: opening a Cabinet view sets Cabinet mode, opening a board sets Pipeline mode. Store nothing new on the server; sessionStorage is fine.
- **Rail (64px):** logo, the same switch as two stacked icons (▦ Pipeline / $ Cabinet), then only the active mode's items: client tiles (30px rounded squares with 2-letter code + red badge) and line chips ("MGX", "PLY") — or cabinet icons (yellow).
- Other seats (LP, TL, MD, AD, DEV): no switch, no Cabinet — Pipeline list only (as now).
- **No profile block at the bottom of the sidebar** — identity lives in the seat chip (1.2).

### 1.2 Title row (all desktop pages)
- Left: overline (13px 600 muted) = client name ("SuperPlay") or "Cabinet"; below it the large title (32/38, 700) = line ("Playables") or section ("Money", "Hours", "Settings").
- Right, bottom-aligned: month stepper `‹ December 2026 ›` (white pill, plum arrows; hidden on Settings) · bell button (`For you`, red count badge) · seat chip `[D] DL Finance ▾` (opens the existing `#deskHopMenu`).
- This replaces the current `.topbar` look (`.board-title`, `#monthSwitch`, `#whoBox`, `#deskHop`) — same elements, same handlers, new layout.

### 1.3 Toolbar row (board pages)
Ref: R01.
- Left: segmented control `Tasks · Timeline · Excel · How it works` (existing `#views`; "Pipeline" tab is renamed **Tasks**; **Timeline** is new, see §3).
- Right: search field (200px pill, existing search input) · `Open Drive` · `Copy SuperPlay link` (existing buttons, white pills) · `+ Create task` (plum primary). In Excel view the right side shows `Read Drive` · `Open on Drive ↗` as today.

---

## 2. Tasks (R01, R02, R03)

### 2.1 Filter tiles
Replace the chip row `#kpis .pipe-filters` with **tiles** — same filters, same handlers (`data-pipe-filter`):
- 4 tiles: **Late** (red dot before the label) · **LP check** · **Back from client** · **With client**. Each: label 12px 600 muted, number 30px 700 ink (`--rd-faint` when 0), one grey sub-line. Click = the existing filter; active tile gets a 2px ink ring.
- 5th, wider tile = load (current `#load` load cards): one line per person — avatar, "Юля · AD", thin dark bar (load share), "7 · 0 h".
- Under the tiles, a small chip row: `All open · N` (active = black pill) · `Who ▾` · `Closed` — the remaining existing filters.
- Counts come from the same predicates the chips use now. No new filters.

### 2.2 Table
- One column header row above all groups (not repeated per group): `Project · Status · Dead line · Who · Result`.
- Groups = the existing buckets from `pipelineDueBucket()` (Late / Due this week / Later / Closed). Group header: 8px dot (red for Late, grey otherwise) + name 13px 600 + count muted. Rows inside a group keep the existing `sortedTasks()` order (urgent first, then status order, then name).
- Each group is one white card (radius 12); rows 48px, divider `--rd-line-row` starting 16px from the left.
- **Project cell:** red "!" square (18px, radius 5) if urgent · task code without the line prefix in muted 12px ("024-001") · name in 600 (`ColorRows`). The line badge "DM" is dropped from the row (the page title already says the line).
- **Status:** capsule, fixed 156px, radius 999, white 600 13px, centered in the column. Click = existing status pop (§4.2).
- **Dead line:** two lines inside the fixed row: date 600 + small muted line ("21 days late" / "in 2 days" / "tomorrow"). Late = small red dot before the date; the text itself stays ink.
- **Who:** avatars only, overlapped (-7px). Hover/click → people popover (§2.3).
- **Result:** existing result link. Has link → `Link ↗` (ink-2, 600). No link → small dashed field "paste" (84×26) — paste/click saves through the **same save path the card uses** for this link. No new endpoint, no new field.
- **Links column (Brief) is removed from the table** — Brief stays in the task card.

### 2.3 Who popover (R02)
The existing `#whoPop`, restyled: white card 260px, shadow `--rd-shadow-pop`, arrow pointing to the avatars. Title "People on <name>" (12px muted), rows: avatar · name · seat (small) · right-aligned muted note (current status for the active person), an empty dashed circle for an unassigned seat ("MD · not assigned"), divider, "Change people…". Same data and actions as now.

---

## 3. Timeline (R04) — new view, read-only
- Fourth option in the segmented control. Same title row, toolbar, tiles and groups as Tasks; only the work area changes.
- One white card: left column 240px (urgent mark, avatars, name), right = a day grid of the month shown in the stepper, plus a few days of the previous and next month in grey bands (`#f4f4f7`) with a 1px line at each month edge. Day numbers 10.5px faint; month labels above.
- Bar per task: rounded 20px bar in the status colour from its start to its dead line (◆ white diamond with ink border at the dead line). Late tasks: bar runs to **today**, the dead line diamond is filled red, and after the bar: `<status> · ● 21 days over`. Not late: status label after the diamond.
- Today = 2px yellow line with a "TODAY" tag.
- **Start of the bar = the first entry in the task's status history** (creation / first status change) — data the card already shows. If a task has no history, start the bar at the first day of its month. Do not add fields.
- Click a bar or a name = open the task card. No dragging, no editing in the timeline.
- Phone: no Timeline.

---

## 4. Task card, status pop, menus, modals

### 4.1 Task card (R05) — existing `#drawer`, same blocks, same order, same handlers
Right panel 500px, background `--rd-bg`, scrim `--rd-scrim` over the page.
- Nav bar (white): `✕` (round grey button) · "Task" centered · `Save` (plum text). Footer bar (white): `Mark Closed` · `Delete` (red text) · spacer · `Cancel` · `Save` (primary).
- Header: code · client · line (12.5 muted), name 24/30 700, then a row: status capsule with ▾ (opens status pop) · `! Urgent` pill (when flagged) · `● 7 Dec · late` pill.
- Inset grouped cards (white, radius 12, 16px side margin), each with a small grey section label above:
  1. **Now / Hours** — current step ("FN · WIP · Юля", chevron) and "Billed 0 h · Crew 0 h".
  2. **Storyboard** — the existing paste field (40px, "Paste link" + "Paste" action) with `Copy` · `Open` buttons under it (grey until a link exists, plum-tinted after).
  3. **Brief · client notes** — brief text (2 lines) + `Show`; "Client notes" + `Show`.
  4. **Who · hours** — rows AD / DEV / MD with avatar + name, `+ Add AD/DEV/MD` on the right; Studio buffer · Billed.
  5. **Dead line · month · flag** — Dead line row (chevron), Month row (the existing month select), Urgent toggle (red when on).
  6. **Status history** — existing history lines.
- Nothing is added or removed from the card's data — this is a re-layout of what `#drawer` renders today.

### 4.2 Status pop (R06) — existing `#statusPopBg` / `#statusPopGrid`
Centered modal 480px, radius 16, `--rd-bg`. Header "Status" + right "ColorRows · now: WIP · Art". Groups exactly as today: Start · Work · Studio check · Client · Fix · Done, small grey group labels; buttons 2 per row, 40px, radius 12, status colour, white 600. Current status: ink ring with a gap. Footer: Cancel. Which buttons a seat sees = unchanged role logic.

### 4.3 For you (R08) — bell dropdown
White dropdown 380px under the bell, radius 14, `--rd-shadow-pop`. Header "For you" + "Mark all read" (plum). Group caps "CHECK · 3", "NEW PROJECT · 1" (11.5px 700 muted, tracking). Item: coloured tag **58px wide, centered text, top-aligned with the first text line** (Check = `--st-check`, New = `--st-start`), then name 600 (ellipsis) and grey meta line. **Thin grey divider between items** (`--rd-line`, 16px inset both sides).

### 4.4 Seat menu (R09) — existing `#deskHopMenu`
Dropdown 300px from the seat chip. Header name + "DL · Finance"; "SEAT · CANARY" caps; seat rows with a grey 34×22 code chip, selected row `--rd-accent-soft` + ✓; divider; Sound and Pings as iOS toggles (green when on) with grey sub-lines; divider; `Sign out` red.

### 4.5 Create task (R10) — existing `#createTaskModal`
Centered modal 460px. Header "Create task" + right "SuperPlay · Playables". Field "Name" (placeholder from code), "Wrong month? Lands in" + month select, grey note "Writes the Drive folder, brief Doc and Excel row." Footer Cancel · Create (primary). Same fields and behaviour.

### 4.6 Excel (R07)
Same table as today, restyled: white card, header row and line rows (DX/DD/DM) on `--rd-card-soft`, seat codes as small grey chips (LP 1, ARTD 1, …), status capsule 126px in the first column, numbers right-aligned tabular (`0,0` zeros stay), total row bold on soft background.

---

## 5. Cabinet (DL only)

Shared: title row (overline "Cabinet"), then one toolbar row = segmented control for the section's tabs on the left (Money: `Month · Payouts · Bank`; Settings: `Clients · Team · Crew`; Hours: client segment `All · SuperPlay · Playtika · Slotomania`) and the section's own controls on the right.
**Summary strip** instead of KPI cards: one white bar 58px high, cells divided by 1px lines; each cell = label 12px 600 muted / number 20px 700 / grey note next to the number. The main figure is the first (or marked) cell on `--rd-hero` grey.
Tables: one white card per group with a grey group header above (`Name · count`), numbers right-aligned, tabular, total row bold on `--rd-card-soft`. Table always fills the card width — no empty white area beside a narrow table.

- **Hours (R11):** right = `Download Excel`. Strip: **Playtika · hour bank 371 h left** (hero) · Hours this month · Slotomania. Groups per client · line; columns Project · Status · Shifts · Hours; total.
- **Money · Month (R12):** right = client chips (`All clients` black, others white). Strip: **Studio remainder** (hero) · Client in · After tax · Crew payable. Table "By client": Client · Billing · Client in · After tax · Crew · Studio; clients with no money in grey with "—".
- **Payouts (R13):** right = `USD/UAH 41,20 · Monobank` — **read-only text, no input**. Strip: **To pay** (hero) · In UAH · Paid. Group per line ("Playables · fixed · DM line · 4 packs"); columns Person · Seat · Packs · Base · FOP 6% · Pay (bold) · UAH · Payout (`Card •••• · Copy`) · state pill (`To pay` grey / `Paid` soft green). Formats: `$1,234.56`, `68 853,44 ₴`.
- **Bank (R14):** right = "Updated …" muted + `Sync Monobank` (primary). Strip: **Yours after debt and reserve** (hero) · On FOP accounts · Owed to team (red dot) · Tax reserve 6%. Tables: Accounts · Owed to team · Client payments in. No "fallback" text.
- **Settings · Clients (R15):** right = `+ Add client`. Table: Client · Billing · Boards · Rates · State (`Active` soft green pill). Row opens the existing client panel.
- **Settings · Team (R16):** right = `+ Add person`. Groups by role (Finance, Line Producer, Team Lead, Motion design, Art Director, Programmer) — **one column header for the whole page**; columns Name (avatar) · Seat (grey chip) · PIN ("Set") · Payout (`Missing` in red 600 is the only coloured text allowed here). No Role filter, no explanatory note.
- **Settings · Crew (R17):** groups per client; columns Line · Offered first in Who (avatars + names or "No crew yet") · `+ Add`.

---

## 6. Phone (only `html.phone-ui`) — P1–P7
iOS look, same functions as today. **No hint texts or banners in the layout** (the push hint may still appear once as an iOS-style dismissible sheet, but must not stay in the page).

- **Tab bar (bottom, 78px, translucent):** `Queue · For you (badge) · Hours · Money · Bank` — DL only for the last three, as now; rename the label "Фінанси" → **"Bank"**. Icon + 10.5px label, active = plum.
- **P1 Queue:** top bar (`--rd-bg`): board picker "● SuperPlay · Playables ▾" · month stepper "‹ Dec ›" · search icon. Large title "Playables" + "9 open". Horizontal-scroll chips = the existing filters (All open, Late, LP check, Back from client, With client, Who ▾, Closed). **One flat list, sorted with `sortedTasks()`** (urgent first, then status) — no date groups. **One line per task, 50px:** [red ! if urgent] [red dot if late] name (600, ellipsis) · status capsule **fixed 128px, all the same width** · avatars overlapped (-11px, 38px slot). No dead line text in the row.
- **P2 Status:** the board's status pop as a bottom sheet (grabber, "Status / now: …", same groups, 2-column buttons, current ringed).
- **P3 Card:** the board's card full screen: nav `✕ · Task · Save`; same blocks as 4.1; Mark Closed / Delete as the last group.
- **P4 Link:** link pasted straight into the Storyboard field in the card (field gets a plum ring and ✕ clear; Copy / Open become active). No extra sheet.
- **P5 Board picker:** tapping "SuperPlay · Playables ▾" opens a sheet with clients/lines (✓ on current) and "This phone": Pings, Sound toggles, Sign out (replaces the old "Menu" button).
- **P6 For you:** large title, "Mark all read", grouped list (Check, New project).
- **P7 Money (DL):** large title, `Month | Payouts` segment, grey hero row "Studio remainder", then Client in / After tax / Crew payable rows, "By client" list.

---

## 7. What must not change
- Data, API calls, server code, state shape, `state.view` names, routing, client doors (`/playtika`, `/superplay`).
- Status keys, labels, `STATUS` order, transitions, `PLAY_STATUS_BY_ROLE`, seat rights, who sees Cabinet.
- Sorting (`sortedTasks`) and buckets (`pipelineDueBucket`), filter predicates.
- Drive / Excel writing, Monobank sync, payouts math, money formats.
- `data/*.xlsx` — do not commit. No live cutover, no studio push.
