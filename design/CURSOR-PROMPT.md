LG Board — implement design v2 (Brand Arcade) from the handoff pack. Look & states only; structure is frozen.

Input: the folder `lisenbart-board-design-v2/` (README-HANDOFF.md, design-system/, screens/, artboards/). Read README-HANDOFF.md first.

0) Put the pack into the repo as the new design source of truth:
   - design-system/ → design/system/ (replace tokens.css, tokens.json; keep component READMEs)
   - artboards/ → design/artboards/ (replace)
   - screens/ → design/screens/
   - README-HANDOFF.md → design/DESIGN.md (replace)

1) Tokens: port design/system/tokens.css into public/assets/board.css :root (all variables, same names). Load Bricolage Grotesque + DM Sans (same Google Fonts URL as bundle.css). Remove old hard-coded colours that tokens now cover.

2) Global components in board.css / app.js (vanilla, no React), matching design/system/components/bundle.css class by class:
   - Rail S2 (dark plum, collapsible clients, yellow pip on current line, Cabinet below). No identity in the rail.
   - Topbar 60px (title + plum subtitle, month navigator, bell, identity) + one toolbar 46px.
   - Status pill: fixed 168px, phase colours + on-phase text, striped studio-check phase. Client door uses the 6-state map.
   - Status pop: anchored under the clicked pill, 480px, grouped by phase, current ringed, title "Status"; LP/DL action buttons (Send preview / Send to client) above the list. Performers: "Next step" with only the options the code already allows.
   - Data table: one system for Pipeline, Hours, Excel, Money, Payouts, Client door (head, group row, total row, Need Fixing tint).
   - KPI strip (inline) and KPI cards (Money, hour bank), Segmented (hidden if <2 items), client chips as filter, LoadChip, EmptyState.

3) Screens, in this order, checking each against design/screens/: Pipeline (DL, LP, MD/TL/AD/DEV) → Task drawer → Notices → Money Month + Payouts → Hours + bank → Settings Clients/Team/Crew + Person card → Excel → How it works → Client door → Login → Phone (390px) → Create task.

4) States from screens/ "Component states" + Loading + Create task + Person card: hover, :focus-visible ring 2px var(--link), pressed, disabled, loading (spinner, width kept), field error with message, masked fields revealed on focus only, optimistic status change with rollback + error toast, success toast with Undo, offline banner, "someone else changed this card" banner, destructive confirm (Cancel task / Delete, focus on safe button, Esc closes), skeleton on cold start, empty-state pattern, number/plural formats.

5) Also fix: first click after closing drawer/pop is swallowed; closed drawer stays in DOM (hide it from screen readers); red "0" notices badge; "1 projects".

FROZEN — do not change: IA Pipeline + Cabinet, status keys/count/transitions, role rights (rights come from code, never from the pictures), Pipeline columns, drawer section set, month navigator, login doors. No live cutover, no studio push. Do not commit data/*.xlsx.

If a picture conflicts with what the code allows, keep the code and list the conflict in your summary.

Finish: bump ?v= on board.css and app.js in public/index.html, commit and push to the current branch. Reply with: per screen pass/soft/fail against design/screens/, what you changed, and any conflicts.
