LG Board — fixes after the live design check (15 Dec 2026). Look, layout and two bugs. Structure stays frozen.

Context: design v2 is already live on the canary (board.css?v=381, app.js?v=556). A live pass found gaps against the design. This pack is the reference:
- design/screens/00a…00c "FIXES" = what to change now (target pictures)
- design/artboards/Fix*.dc.html = exact markup/spacing for those screens
- design/screens/01…11 + other artboards = the rest of the target (drawer, person card, money, states)
First copy the pack into the repo: design-system/ → design/system/, artboards/ → design/artboards/, screens/ → design/screens/, README-HANDOFF.md → design/DESIGN.md.

FROZEN — do not change: IA (Pipeline + Cabinet), status keys/count/transitions, role rights (from code, never from pictures), Pipeline columns, drawer section set, month navigator, login doors. The slim rail stays slim by default (owner decision). Phone studio UI is phone-only — do not touch it in this task. No live cutover, no studio push, do not commit data/*.xlsx.

1) Slim rail (default, 64px) — see 00a, 00b, FixPipeline/FixRailOpen.dc.html
   - Clients as colour squares with 2-letter marks SP / PT / SL (client colour tokens), count badge, current client: --sidebar-active + yellow left marker.
   - Under the current client: small line buttons (MGX / PLAY) to switch line without hovering; current line ringed.
   - Cabinet: real icons (money, clock, gear) with tooltips, not letters M/H/S.
   - Pin button always visible at the bottom of the slim rail (aria-pressed). Hover still opens the full S2 panel as an overlay with names, counts and the pin at the top.
   - Remove identity from the rail footer ("Dmytro Lisenbart · FN"); identity lives only in the topbar.

2) Rail counts and landing
   - Count next to each client = tasks of that client in the selected month (DL/LP: all; MD/TL/AD/DEV: only mine). Same number whichever client is open. Never show 0 for a client that has work.
   - Performers see only clients where they have work (MD Сергій → only Playtika).
   - After seat switch / login, open the first client+line where the person has work this month, not SuperPlay by default.

3) Pipeline table — see 00a
   - Remove phase tint from rows. Only Need Fixing rows get --tone-fix. Status pill is the loudest thing.
   - Pill text font-weight 800 (now 400).
   - Primary button is yellow everywhere (--accent / --on-accent): Create task too (now plum).
   - Topbar title "SuperPlay Playables" with an 8px gap (now "SuperPlayPlayables") and remove the duplicate line chip ("Playables"/"MGX") next to it.
   - Fix 4px horizontal overflow of .board (scrollWidth 1396 vs 1392) → no scrollbar under the table. Remove the vertical divider between Project and Time.

4) Status pop — see 00a and Main.dc.html
   - Anchor under the clicked pill (left edge = pill left edge, 8px below), not to the right edge.
   - No full-page dim, no Cancel button: close on outside click and Esc.
   - Performer "Next step" pop: compact, width fits its buttons.

5) Bugs
   - First click after closing a modal/drawer/pop is swallowed (repro: Settings → Team → open a person → Esc → click the bell: nothing; second click works). Fix the overlay/focus handling so the first click always works.
   - Notices panel: close on Esc and outside click; while open, other topbar controls (seat switcher) must still work on first click.
   - Settings → Team role filter shows "Motion design" but lists all roles → remove the Role filter entirely; put "+ Add person" (yellow) at the right of the tabs row (see 00b, FixTeam.dc.html).
   - Browser tab title must match the screen (Hours showed "SuperPlay — Lisenbart Board").
   - Payouts total row label "EMPL" → "Total · 4 people".

6) Layout cleanup
   - Remove the empty white band under the topbar on Money, Hours, Settings, Client door (empty toolbar).
   - Money: month only in the topbar; remove the second "Dec 2026" dropdown.
   - Settings → Clients: client icons in client colours (Slotomania is blue now).

7) Task drawer — match Drawer.dc.html (section set unchanged)
   - Sticky meta strip: status pill, Dead line, Billed, Crew, who avatars, "Your job" hint.
   - Every section in the same card style, including Status history and Dead line · Month · Flag (now loose at the bottom).
   - Who · Hours: plain rows (tag + select + hours), no coloured box per role.
   - PPTX attachment as a compact chip, not a big tile.
   - Footer: More ⋯ (Mark Closed, Delete inside) · Cancel · Save (yellow). Title as heading text, edit on click, not a visible input.

8) Person card — PersonCard.dc.html: right-side drawer like the task card (not a centred modal). Masking unchanged.

9) Client door — 00c, FixDoorDesktop/FixDoorPhone.dc.html: ONE layout for desktop and phone
   - Header: client logo + "SuperPlay Production board" + "by Lisenbart Games" + month. No studio seat switcher.
   - Content in the 720px reading column: KPI strip + Download Excel, then a list (not a wide table): group header with count, rows = project name + client pill (6 client states), total row. On narrow screens the pill moves under the name (flex-wrap). No horizontal scroll ever.

Check each screen against design/screens/ at 1440×900 and the client door also at 390px. Bump ?v= on board.css and app.js in public/index.html, commit and push to the current branch. Reply with pass/soft/fail per item 1–9 and any conflict with what the code allows.
