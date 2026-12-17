# Lisenbart Board — design handoff v2 (Brand Arcade)

Date: 2026-12-15. Owner: Dmytro (DL).
Live design: https://claude.ai/artifact/VNMg3osFy2MyHsuZyhWbo3 (canvas) · https://claude.ai/artifact/HCEz3q5tzPk7RCWknsD1Wq (design system).
If those links are not reachable from your environment, this folder holds everything you need.

## What is in this folder

| Folder | What | How to use it |
|---|---|---|
| `design-system/` | `tokens.css`, `tokens.json`, `components/bundle.css`, `components/bundle.js` (React reference), one README per component | **Source of truth for every colour, size, radius, font.** Copy tokens as-is. The React bundle is a reference for markup and class names; the board is vanilla JS, so port the markup, do not import React. |
| `screens/` | PNG pictures of every artboard (grey frame + file name above each) | **What it must look like.** Compare your result with these. |
| `artboards/` | The `.dc.html` source of each artboard + `canvas.json` | Exact markup, spacing and copy for each screen. They do not run standalone (they need the canvas runtime); read them as source. |
| `CURSOR-PROMPT.md` | First task (v2 roll-out) — already done on canary | Reference. |
| `CURSOR-PROMPT-FIXES.md` | **Current task:** fixes after the live check, 15 Dec | Start here. |

## Screen list

Fixes after live check (`screens/00a…00c`, artboards `Fix*.dc.html`): slim rail with client marks, line buttons, icons and visible pin · rail open on hover · MD lands on own work · Settings Team without Role filter · Client door one layout for desktop and phone.


Desktop · core (`screens/01…05`): Pipeline DL + status pop · Money Month · Money Payouts · Hours + hour bank · Settings Team / Crew / Clients · Client door · Pipeline 32 rows · Task card drawer · MD + Next step · Notices · Excel · How it works · Login.

Desktop · roles & states (`screens/06…09`): LP Playtika MGX (full pop + Send preview / Send to client) · LP Settings Crew (one tab → no tab control) · TL / AD / DEV My projects + Next step · Slotomania empty month · Person card (masked until focus) · Create task with validation · Loading skeleton · **Component states sheet** (buttons, pill, fields, tabs, chips, rows, rail, toasts, banners, confirm dialog, empty, numbers).

Phone 390 px (`screens/10…11`): Login · Pipeline · Task sheet · Status sheet · For you · Money · Hours + bank · Menu · MD queue · Client door.

## Rules that do not change (FREEZE)

- IA: sidebar Pipeline (client → line) + Cabinet; modules; tabs Pipeline / Excel / How it works.
- Status keys, their count and transitions (Playables 18, MGX 12). Only phase colour and client label are new.
- Role rights come **from the existing code**, not from the pictures. DL/LP get the full status pop; performers (MD, TL, AD, DEV) get Next step only. If a picture shows a different option list than the code allows, the code wins — tell the owner.
- Pipeline columns: Line · Project · Time · Status · Brief · Result · Who · Dead line (set and order).
- Drawer section set: Brief, Client notes, Storyboard, Status history, Who · Hours, Studio, Dead line · Month · Flag. "Your job" hint stays.
- Month navigator in topbar. Login doors Client / Studio → seat.
- Client door shows 6 states only (map below). Internal keys unchanged.

## Client door status map (LOCK)

| Client sees | Internal (Playables) | Internal (MGX) |
|---|---|---|
| Ready to Start | Ready to Start | Ready to Start |
| WIP | WIP · Art, WIP · MD, WIP · DEV, Art · LP, HTML · LP, to DEV, Need Fixing · *, Add SFX, SFX in, Send · HTML | WIP · MD, TL Check, Need Fixing, Ready to send, Sent to LP, Finalize · MD |
| Client review | Art · Client, HTML · Client | Preview · Client, Client |
| On Pause | On Pause | On Pause |
| Cancelled | Cancelled | Cancelled |
| Closed | Closed | Closed |

## Design rules in one screen

- Status pill is the loudest thing on a row. Fixed width `--pill-w` 168px everywhere, height 26, phase colour + on-phase text colour from tokens. Studio-check phase is striped. Need Fixing rows get the only row tint (`--tone-fix`). Late date = red text.
- One topbar (60px: title + plum subtitle, month, bell, identity) + one toolbar (46px). Identity only in the topbar.
- Borders, not shadows. Shadow only on pop-ups (`--shadow-pop`).
- Tables full width; forms, Settings and narrow tables (≤4 columns) in `--reading-col` 720px from the same left line.
- Tab control hidden when it has fewer than 2 tabs. Client chips are a filter (yellow-soft when picked).
- Status pop: anchored under the clicked pill (not centred), 480px, grouped by phase, current ringed, title "Status"; actions (Send preview / Send to client) are buttons above the list, not pills.
- Drawer 560px: sticky meta strip on top, equal card sections, footer `More ⋯` (Delete, Mark Closed, Cancel task inside) · Cancel · Save (yellow).
- Sensitive data (card, IBAN, Tax ID) masked, shown only while the field has focus. PIN never shown.
- Person card Drive folder ids (root / agreement / ACTs): each row is input + **Copy** + **Open** (Drive URL). Same verb pattern as link rows / “Open Drive” elsewhere — see `system/EMPLOYEES.md` and `pcDriveFolderFieldHtml`.
- Money · Payouts Paid column: **To pay** / **Paid** per row. SuperPlay blocks 1–2 are hourly, block 3 is fixed DM — stamps are independent (`system/FINANCE.md` Paid stamps).
- Empty state: bold fact + what fills it + action. Never "EMPTY" or "—" alone. Skeleton on cold start, no white screen.
- Fonts: Bricolage Grotesque (display, numbers, titles), DM Sans (UI). Rail dark plum `--sidebar`, accent yellow `--accent`.
- Phone: white cards, bottom bar Queue / For you / Hours / Money (performers: Queue / For you), task card and status as bottom sheets.

## Open points (owner decides; do not invent)

- TL next steps drawn as TL Check → Need Fixing / Ready to send; AD as WIP · Art → Art · LP; DEV as to DEV → WIP · DEV. Use whatever the code allows.
- TL / AD / DEV cabinet drawn empty (like MD) — not verified on the live board.
- Logo: rail uses a yellow "LG" mark + wordmark until the real logo arrives.
- Client door Playtika uses the same layout as SuperPlay (+ hour bank cards).
- Phone Payouts and Settings not drawn yet.
