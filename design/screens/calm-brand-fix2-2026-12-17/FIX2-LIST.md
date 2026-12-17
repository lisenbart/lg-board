# FIX2 · what is wrong on the canary after round 1, and how to fix it
Checked live 17 Dec 2026, 18:00, canary http://127.0.0.1:43161 (`app.js?v=580`, `board.css?v=400`), seats DL and LP, widths 1280 / 1440 / 1920.
"now" pictures: `screens/now/`. Target: `screens/target/` (+ `C01Pipeline-1920.png`, `C01Pipeline-1280.png` show the width rule).

Same rule as before: change how it LOOKS; keep data, `state.*`, render functions, permissions, statuses. Allowed structure changes = S1–S9 in `BOARD-MAP.md §6` only.

---

## §1 URGENT — Sign out, Sound and Pings are gone (S5 half-done)
Now: avatar menu (`#deskHopMenu`) has only the seat list. `#signOut` (in `.who-tools`) and `#soundWrap` (in `.inbox-tools`) carry the `hidden` attribute in markup; before round 1 CSS overrode it, the new `[hidden]{display:none!important}` (correct) now really hides them. Desktop gear `#sideFoot` is gone. → No way to sign out.
Fix:
- Add to the bottom of `#deskHopMenu`, after the seat list, separated by a line: **Sound** toggle (+ "Beep while the board is open"), **Pings** toggle (+ "Off until you allow notices"), **Sign out** (red text). Reuse the existing handlers (`soundToggle`/`soundVol` logic, pings logic from the phone menu `phonePings`, `signOut`). Do not remove the `[hidden]` rule.
- Seat rows: "CODE · Name · Role" once. Today: "Анастасія · Line Producer · Анастасія", "Богдан · Programmer · Богдан".
- Escape and outside click close the menu.
- Target: `screens/target/K08AvatarMenu.png`. Now: `screens/now/04-avatar-menu-no-signout.jpg`.

## §2 The width rule (why everything looks stretched)
Two causes found:
1. **Two width systems on one page.** Top bar, tab row and toolbar span the full window; the content (`#board`) is capped at 1120px. At 1440 the toolbar buttons end ~90px past the table; at 1920 ~700px past it (`now/02-pipeline-1920.jpg`).
2. **Tables fill their container.** One column (Project) absorbs all spare space: Pipeline "Line+Project" = 546px, a hole before Status. Money · Month: 6 columns spread over 1050px. KPI tiles, Payouts empty card and Bank cards grow with the window.

Rule (CSS in `layout-rule.css`):
- **The page is as wide as its table.** Table width = sum of fixed column widths. Toolbar, KPI row, hero, empty lines and notes take exactly that width (they never push it). Spare window space stays empty on the right.
- Top bar stays full width (title left, bell + avatar right). Tab row stays full width as a line. **Action buttons move OUT of the tab row** into the page toolbar above the table, right-aligned to the table edge (`.actions{margin-left:auto}`), so they wrap with it.
- Sidebar auto-slims below 1366px (pinned state still wins).
- Below 1280px hide optional columns (listed below) instead of squeezing all columns. If the table is still wider than the window, scroll inside the table card with a sticky first column.

Fixed column widths (px):
| Table | Columns |
|---|---|
| Pipeline (DL/LP) | Project 330 (line code DM/SGH as a badge inside, not its own column) · Status 152 · Dead line 168 · Who 168 · Links 120 (Brief + Result together) · Hours 56 *(optional; hide the column when every row is empty)* |
| My projects (TL/MD/AD/DEV) | Project 330 · Status 152 · Dead line 168 · Links 120 |
| Hours | Project 340 · Status 152 · Shifts 70 · Hours 70 |
| Money · Month | Client 220 · Billing 140 · Client in 120 · After tax 120 · Crew 120 · Studio 120 |
| Payouts | Person 170 · Seat 56 · Packs 56 · Base $ 90 · FOP 6 % 80 *(optional)* · Pay $ 96 · UAH 120 · Paid 80 · Payout 150 |
| Bank · Accounts | Account 200 · IBAN 200 · Balance 140 · In ₴ 140 |
| Bank · Owed to team | Who 200 · For 200 · USD 140 · UAH 140 |
| Bank · Client payments in | Date 100 · Payer 200 · Amount 140 · Matched 240 |
| Settings · Clients | Client 220 · Billing 150 · Boards 160 · Rates 170 · State 80 |
| Settings · Team | Name 280 · Seat 70 · PIN 70 · Payout 200 |
| Settings · Crew | Line 220 · Offered first in Who 360 · (action) 80 |
| Excel | Status 152 · Project 300 · Hours 70 · one column per person 90 |

Check at 1280, 1440, 1920: the primary button's right edge = the table's right edge; no horizontal page scroll at 1280.

## §3 Pipeline (`renderBoard`, `renderToolbar`, `renderKpis`) — target `C01Pipeline.png`
- Column order: Project · Status · Dead line · Who · Links · Hours (order is unfrozen, approved). Remove the empty "Time" column and the separate "Line" column (badge in Project).
- Groups by dead line (presentation only, same rows): **Late · n** (`--group-late`), **Due this week · n** (`--group-week`), **Later · n** (`--group-later`); 6px left bar on group + its rows. Closed: one collapsed line at the end.
- Dead line text: "7 Dec · 10 days late" (red), "18 Dec · tomorrow", "24 Dec · in 7 days" (muted). Remove "15/12" + coloured underline bar.
- Links: "Brief Result" as plum text links; when empty show nothing (not grey "paste").
- Stat pills row ("4 projects · 0.0 h hours · 0 Done" + people chips): replace with quick-filter chips (All open · Late · LP check · Back from client · With client · Who ▾) per target; people load moves into the "Who ▾" filter.
- "Shift email" button (yellow) → secondary button or into More ⋯ (only one primary: + Create task).

## §4 Status pop (`openStatusPop`) — target `C16StatusMap.png`
- Pop chips: width 150 (not `--pill-w` 140): "Need Fixing · Art/HTML" overflows today (`now/05-status-pop.jpg`).

## §5 Task card (`#drawer`) — target `C02TaskCard.png`
- Flatten: sections separated by a 1px line, no card-inside-card (today: drawer → section card → inner box).
- Attachment chip: the ✕ sits inside the chip on the right, not over it.
- Brief textarea: auto height (3 lines min), not a fixed tall box.
- Footer: More ⋯ · Cancel · Save (plum; disabled = 40% opacity of plum, not pink).

## §6 Cabinet
**Hours** (`renderClientReport`, bank markup) — target `K01Hours.png` — S3 not done:
- Playtika hour bank → ONE dark hero block on top (title "Hour bank · Playtika", Ordered · Used · **Left** yellow, meter, "Carry 0" small), width = table. Remove the 5 tiles under the table.
- Group row: no stray "0" at the far right; Total row: values only under Shifts/Hours (today one extra "0" outside the columns).
- Active client chip plum (today yellow). Header sentence case.

**Money · Month** (`renderClose`) — target `K02MoneyMonth.png`:
- KPI row of 4 with **Studio remainder** as hero (dark card, yellow figure). Labels above values, sentence case.
- Tabs Month · Payouts · Bank: one style (plum text + underline) on all three — today Month/Payouts are blue boxed, Bank is a white segmented box.
- Chips plum, "All" first. Keep the period control.

**Money · Payouts** (`renderPayouts`) — target `K03Payouts.png`:
- Remove "fallback" text → "USD/UAH [41.20] Monobank" (or "NBU" — whatever the source is).
- KPI row: **To pay** hero · In UAH · Paid · People. Empty section = one line (today a big empty card "MGX / No hours this month on Playtika").
- "All" chip if the view can render all clients in sequence; otherwise per client.

**Money · Bank** (`renderOwnerFinance`) — target `K04Bank.png`:
- Replace the big 2-column cards with: header line (Updated · FX · source) + **Sync Monobank** primary right; KPI row of 4 (On FOP accounts · Owed to team (red) · Tax reserve 6 % · **Yours after debt and reserve** hero); then tables Accounts · Owed to team · Client payments in. Tax rate edit → small inline "Rate % [6] Save" next to the Tax reserve label.
- English: "17 груд. 2026 р." → "17 Dec 2026, 12:57"; "ФОП · UAH" → "FOP · UAH"; drop "(fallback)", "(no MONOBANK_TOKEN)", "token not set" → one muted line "Bank not connected · sample data".
- Numbers: UAH `374 168,00 ₴` (no-break space thousands, comma decimal); USD `$4,200.00`.

**Settings · Clients** (`renderCabinets`) — target `K05SettingsClients.png` — S7 not done:
- List as a table (columns above); **+ Add client** primary on the right; status filter (Active/Archived) as a chip on the left.
- Row click → right drawer with the same fields (Identity · Billing · Boards & rates with unit from data — per hour or per pack · Google Drive); footer More ⋯ (Archive) · Cancel · Save.

**Settings · Team** (`renderTeam`) — target `K06SettingsTeam.png` — S6 not done:
- Remove the Role select (`team-filter-pop`, `teamGroupFilter`). **+ Add person** on the right.
- Group titles in role colours with 6px bar (Finance plum, LP `#0086c0`, TL `#037f4c`, MD `#c4561a`, AD `#ff158a`, DEV `#2f6fd0`). "Missing" in `--danger`.

**Settings · Crew** — target `K07SettingsCrew.png`: chips + grouped table, same width rule.

## §7 Excel (`renderExcelSheet`) — target `C08Excel.png`
- Keep `0,0` zeros (client file copy — confirmed). Only restyle: header sentence case, group rows Rates (grey) / month (`--phase-work`), width rule, buttons Read Drive · Open on Drive secondary in the page toolbar.

## §8 Global leftovers
- Table headers still UPPERCASE (Hours, Money, Team, Excel) → sentence case 12px muted.
- Active chips still yellow in Hours/Money/Payouts → `--brand-plum-soft` + plum.
- Tabs in Cabinet blue → plum.
- Any remaining yellow button → plum primary or secondary.

## §9 Acceptance (do this before saying done)
At 1280×800, 1440×900, 1920×1080, seats DL and LP (and MD for My projects):
- [ ] Avatar menu: seat list + Sound + Pings + Sign out; Sign out works; Escape closes.
- [ ] On every page the primary button's right edge = table's right edge; nothing stretches with the window; no page-level horizontal scroll at 1280.
- [ ] Pipeline: groups Late / Due this week / Later; no Time/Line columns; dead line in words.
- [ ] Hours: Playtika hour bank on top as one dark block.
- [ ] Money: same tab style on Month/Payouts/Bank; hero card on each; Bank in English, KPI row + tables.
- [ ] Clients open in a drawer; Team without Role filter.
- [ ] Status pop: "Need Fixing · Art/HTML" fits.
- [ ] December 2026 totals on Money · Month, Payouts, Hours identical before/after.
Send me screenshots: DL Pipeline 1440 + 1920, DL Hours (Playtika), DL Money · Bank, avatar menu open.
