# LG Board — Design

Visual SoT for canary. Structure IA is locked in `ARCHITECTURE.md` §6; this folder owns look & density only.

## Sources

| File | What |
|------|------|
| `UX-audit-live-pass.docx` | Live canary walk audit (Claude Browser) |
| `system/` | Design System tokens + component bundle from Claude Design |
| `artboards/` | Desktop artboards v1 (Pipeline, Money, Hours, Settings, Client door, Phone) |

## Freeze (do not redesign)

- IA: Pipeline + Cabinet; modules; Pipeline / Excel / Guide tabs
- Status **keys** and transitions (studio)
- Role rights: DL/LP full status list; performers = next steps only
- Pipeline columns order
- Drawer section set
- Month navigator behaviour
- Login doors

## Client door display layer

Internal keys unchanged. Client sees: Ready to Start · WIP · Client review · On Pause · Cancelled · Closed.  
Need Fixing after client bounce → WIP.

## Sew order (canary)

1. ~~Tokens + phase colours into `public/assets/board.css`~~
2. ~~Pipeline chrome density~~ (desk-toolbar + desk-meta; LoadChip; KPI plurals)
3. ~~Status pop anchor / title~~ (under pill; DL/LP “Status”, performers “Next step”)
4. ~~Money chrome~~ (toolbar row; KPI cards; table density; client dots)
4b. ~~Money · Payouts people~~ (fin-who cell, masked Card/IBAN, Paid chip, person card)
5. ~~Hours chrome~~ (client chips + KPI + Download Excel toolbar; table/bank density)
6. ~~Settings chrome~~ (Clients/Team/Crew toolbar; Team table rows; Crew section cards)
7. ~~Client door~~ (DS shell; 6-status display layer; KPI toolbar)
8. ~~Phone chrome~~ (white cards; pill carries phase; DS dirs/chips)
9. ~~Drawer hierarchy~~ (equal section chrome; sticky meta strip)
9b. ~~IBAN / Card mask~~ (Payouts cells + Person card focus-to-reveal; Team owns edit)
9c. ~~Design pass 2026-12-15~~ (client door no rail; KPI inline; status pop phases; pill 168; PIN/Tax mask; click-through; phone cards)
10. Payouts people polish (later)

Live cutover only after owner says «переносимо».
