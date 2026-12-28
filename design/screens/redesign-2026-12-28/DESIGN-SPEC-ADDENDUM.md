# Lisenbart Board — redesign spec · ADDENDUM (28 Dec 2026)

Same look as `DESIGN-SPEC.md` (tokens.css, Figtree, dark sidebar V3, title row, summary strip, one-line table cells). **No new mechanics**: every field, button, status and right below already exists in the board — this addendum only places them in the new look.
Pictures: `screens/S01…S23`, `screens/P8…P10`, and updated `R05 R06 R12 R13 R14 P2 P3 P5`. Standalone HTML in `reference/`.

**Source used:** canary (:43161, app.js v605) was off and its code is not on GitHub, so texts, fields and buttons were read from the `studio` branch (app.js v500, 25 Dec). Function names below are from v500. **Check each against the canary code**; where canary already differs (e.g. Money is Month · Payouts · Bank), the canary structure wins and these screens show where the v500 content goes inside it.

**Money figures** on R12–R14, S20–S22, P9, P10 are **examples** (yellow "Example figures" tag on the screen — remove the tag in the build). USD/UAH is **read-only** everywhere: "USD/UAH 41,20 · Monobank", no input.

---

## A. New screens

### A1 Login (S01 desktop, S02 phone) — `showHome / showStudioRoster / showStudioPin / showDoorForm / showSeatPicker`
Centered white card (radius 20) on `--rd-bg`: LG logo square + "Lisenbart Board / Lisenbart Games Animation".
1. Home: two door tiles — **Client** (grey) · **Studio** (dark `--rd-side`). Mirror door appears only when the server says so (as now).
2. Studio: "‹ Back", title "Studio", lead "Pick your seat", grouped list of seats (code chip · name · role, chevron). MD-only roster keeps "Who is at the desk?".
3. Seat PIN: PIN field + Open. **DL:** "DL password — not the desk PIN", Password field, Open, "Continue with Google" (only when enabled), "Checking DL lock…" while loading.
4. Client: "Sign in", "Type the login and PIN you were given." Login + PIN + Open (Open disabled until filled). On `/superplay` etc. only PIN ("Type the PIN you were given.").
Error text under the field in red 13px. Phone = same card full-width, no shadow.

### A2 Client doors (S03 SuperPlay, S04 Playtika, S05 Slotomania) — `renderClientReport`
No sidebar, no Money, no Settings. Dark top bar: logo · client name + "Projects · December" (Playtika: "Hours · December") · month stepper · Sign out.
- Table = the client report: "2026 PROJECT NAME" · "STATUS" (+ "HOURS" for Playtika only), grouped by line with a count, total row.
- **SuperPlay / Slotomania see names + status only** (no hours) — that is what the code does today (`hideHours`). Chips `All · N` / `Done · N` (existing `hoursDone` toggle). SuperPlay also has the `MGX | Playables` switch (`hoursDir`).
- **Playtika** sees hours + the bank strip: **Left** (hero; "· order more" when low) · Carry · Orders · Used · This month (`playtikaBankKpisHtml`).
- Empty: "No projects in December 2026." (bank strip stays for Playtika).

### A3 How it works (S06 SuperPlay, S07 Playtika, S08 Slotomania) — `renderGuide`
**Text unchanged** (copied verbatim into the pictures). New look only:
intro card (title + note) → "Статуси" note + status cards in 3 columns (capsule · grey "Хто: …" · meaning). **Every status capsule on this page — in status cards and in "статус стає" — is exactly the Tasks-table capsule: 156 × 26px, radius 13, 13px 600 white, centered text.** → "Пайплайн" note + numbered step cards (number · seat chip · who · title · body · "статус стає [capsule]") → "Ролі на цій дошці" role cards (seat chip · title · who · bullet list; the reader's own seat gets an ink ring + "Ти зараз тут") → extra cards (Години / Drive / Правила / Quote / PO / Дзвіночок as per client).
SuperPlay: Playables block first and MGX block after it when Playables is open, the reverse on MGX (as now). One page per client board.

### A4 Person card (S09) — `openPersonCard` (DL only, from Team)
Centered modal 660px over Team. Header: avatar · name · "Team · studio source of truth · Excel mirrors on save" · Close.
Groups (2-column field grid inside white cards): **Studio** (Display name, Role, PIN, Email) · **Pay** (Legal name, Phone, Bank, Bank card, IBAN, Tax ID (ІПН)) · **FOP** with Enabled toggle (Seat, Seat rate $, Contract No, Contract date, Work title, FOP legal name, Short name, EDRPOU, EDR date, Address, FOP IBAN, FOP bank, MFO, Bank EDRPOU, Tax note) · **Drive folders**: Drive folder id, Agreement folder id, ACTs folder id, Paid folder id — each a field + **Copy** + **Open ↗** (grey/disabled while empty).
Footer: Delete (red) · Cancel · **Save card**. Personal data on the picture is placeholder.

### A5 Client panel (S10) — `cabinetCardHtml` (from a Settings · Clients row)
Right panel 520px, same frame as the task card. Header shows name, "Client cabinet · <billing> · <boards>", state pill (Active / Custom / Archived).
Groups: **Identity** (Name, Login, PIN + Reset) · **Billing** (Model segmented: Month-end invoice · Prepaid hours bank · Quote → PO → invoice) · **Boards** (In menu: MGX / Playables toggles, MGX rate, MGX lines, Playable rate, Playable lines + the existing grey note) · **Google Drive** (Root, Docs, CALC). Footer: Archive / Unarchive · Cancel · Save (Save active only when changed, as now).

### A6 Tasks · LP (S11)
Same as R01, but the sidebar has **no Pipeline | Cabinet switch and no Cabinet**; seat chip "LP Line Producer". Toolbar and filters as DL (canOps).

### A7 Tasks · performer MD / AD / DEV (S12) — `renderKpis` performer branch, `renderToolbar` exec view
Sidebar/rail without switch. Toolbar right side: search + **Open Drive** only. Instead of filter tiles: three tiles **Mine · Active · Hours** (the existing performer chips). Table = their tasks, same columns. Tabs = whatever that seat has today.

### A8 Tasks per board (S13, S14, S15)
- **SuperPlay · MGX (S13):** toolbar adds **Shift email** before Open Drive. Columns: Project · Status · Dead line · Who · **Shifts / h** · Result. Sample rows.
- **Playtika · MGX (S14):** under the tiles, right side: bank chips **Left** (grey hero) · Carry · Orders · Used — click opens the Hour bank panel (`#ptBankPanel`, `ptBankOpen`) as now. Columns: Project · Status · Dead line · Who · **Hours** · Result. "Copy Playtika link".
- **Slotomania · Playables (S15):** columns Project · Status · Dead line · Who · Result · **Quote · Invoiced · Paid** (DL money cols, `showBoardMoneyCols`). Chips: Quote = amount; Invoiced = soft green "Invoiced" / soft red "Unpaid"; Paid = "Waiting" (yellow) / "Paid" (green) / "Due" (grey). "Copy Slotomania link".

### A9 Phone · Hours / Payouts / Bank (P8, P9, P10) + board picker (P5)
- **P8 Hours:** client chips; Playtika bank as a grouped list (Left hero, Carry, Orders, Used, This month); projects one line: name · capsule 128px · hours.
- **P9 Money · Payouts:** `Month | Payouts` segment (P7 = Month), client chips, To pay (hero) + In UAH (read-only rate · Monobank), groups as on desktop with one line per person: name · seat · amount · state pill.
- **P10 Bank:** hero "Yours after debt and reserve", On FOP accounts, Owed to team (red dot), Tax reserve 6 %; Accounts; Owed to team; "Sync" in the top bar; updated time at the bottom.
- **P5 Board picker:** clients as an accordion — **lines appear under the open client** (MGX, Playables ✓), others with ›. "Seat · canary" group **only if seat switching is available on the phone today** (deskHop); then "This phone": Pings, Sound, Sign out.

---

## B. Controls added to existing screens

- **Status pop (R06) and phone status sheet (P2):** new last group **"Hold · LP / DL": On Pause · Cancelled** (dark `--st-paused`). Nothing else changes; seats that cannot set them don't see them (role logic as now).
- **Task card (R05 Playables, S16 MGX, S17 Playtika, S18 Slotomania, P3 phone) — current blocks of `openTask`, order as the code: Brief first, then notes, then storyboard / result, then Who / hours:**
  - Playables: Brief · client notes → **Storyboard** · **Sequence · MD** · **HTML · DEV** link fields (Paste / Copy / Open) → Who · hours (AD, DEV, MD, **Sound · Анна (SFX)**, Billed / Crew) → Dead line · Month · Flag → Status history.
  - MGX: Result link → **Who works this** → Time: **Shifts** (= hours), Dead line, Month, Flag → **Hours split** + "Add help hours".
  - Playtika: Result → **Who · hours** per MD with **+ length** rows (60s / 30s …), "Add MD", Billed = sum of all MD.
  - Slotomania: **Slotomania money** block — status line ("Quoted · quoted 12 h × $40 = $480 · № … · date · $"), flow note, Quote PDF · Invoice PDF links, **Quote hours**, **Approve hours → Due for crew pay** toggle, **PO**.
  - Buttons, only where they exist today: **Send this to client** (primary, when sendable) · **Finalize · MD** (Playtika, status Preview · Client) · **Copy for client** · Mark Closed · Delete · Cancel · Save.
- **Tasks row · Result:** dashed "paste" field in the row saves through the **same save the card uses** for the result link. Brief stays in the card only.
- **Hours · Playtika (S19):** strip **Left** (hero) · Carry · Orders · Used · This month (the code has no separate "Total" — Left = Ordered − Used). **DL editor "Hour bank"** (`playtikaBankEditHtml`): rows hours · Note / PO · Carry/Order select · × (Carry row cannot be deleted), "+ Add credit", "Warn below [40] h", **Save bank**, grey rule note.
- **Money · Month:** All clients (R12) gets a **Tax · 6 %** cell in the strip. One-client view (S20, SuperPlay) = `renderSuperPlayClient`: strip Total client in (hero) · MGX hours × $35 · Playables hourly × $40 · DM fixed N × $1100 (· N prepaid) · Tax; right side **Open MGX folder · Open Playable folder · Create SuperPlay invoices** (primary); **Prepaid DM · N left** block (packs left, client advance left, people advance left + Person / Left / Advance table, `dmPrepaidHtml`); sections 1 · MGX (hourly), 2 · Playables · Hourly, 3 · Playables · Fixed DM table. **Period selection:** not found in v500 — only the month stepper is drawn; if canary has a period control, place it next to the client chips.
- **Payouts:** SuperPlay (R13) = `renderSuperPlayEmployees`: 1 · MGX (hourly) · 2 · Playables · Hourly (Person, Hours, $/h, Hours × $/h, UAH, Paid, Card / IBAN, EMPL total) · 3 · Playables · Fixed DM (Person + seat · FOP note, Packs, Base $, FOP, Pay $, UAH, Paid, Card / IBAN, **Act** for FOP executors, prepaid rows show "Paid"). Playtika (S21) = MGX hourly table. Slotomania (S22) = `renderSlotomaniaEmployees`: strip Due / Paid / Waiting, one card per playable (Pack checkbox, quote bits, Waiting/Paid chip, amount, Mark all paid / Undo paid, crew table), "Pay this pack" bar when 2+ picked, **Cards** table. USD/UAH read-only.
- **Bank (R14):** current tables + Sync Monobank, no "fallback" text.
- **Empty states (S23):** one look (white card, grey icon tile, bold line, grey hint) with the board's own texts: "No projects in December 2026" · "Nothing assigned in December 2026" · "No hours in December 2026." · "No hours this month on Playtika." / "No MGX hours this month." / "No hourly Playables this month." · "No people in this group" (Team — use the board's text if it differs) · "No crew yet".

Not added: Timeline on the phone. Not changed: status names, order, seat rights, money formulas.
