# Prompt for Cursor — LG Board · FIX2 (after round 1 of the "Calm · Brand" re-skin)

Round 1 is on the canary (app.js v580, board.css v400). Tokens, status colours, Figtree, Cabinet DL-only and the Money tabs landed. This round fixes what broke and what is still missing.

Read in this order:
1. `FIX2-LIST.md` — every problem found on the canary, with the function/id to change and the target picture.
2. `layout-rule.css` — the width rule ("the page is as wide as its table").
3. `screens/now/` (what it looks like now) vs `screens/target/` (what it must look like). `C01Pipeline-1920.png` and `C01Pipeline-1280.png` show the width rule at other window sizes.
4. `BOARD-MAP.md` (rev 2) and `tokens-calm.css` — the full map from round 1, still valid.

## Rules (unchanged)
- Change how it LOOKS. Keep all data, API calls, `state.*`, render functions, permissions, status keys, transitions and pop choices.
- Structure changes only from `BOARD-MAP.md §6` (S1–S9). If something needs data the front does not have, keep what it shows today and list it for me.
- Excel keeps `0,0` zeros. UAH format `68 853,44 ₴`, USD `$1,234.56`. Rates show their own unit from data (per hour or per pack).

## Order (commit after each step)
1. **§1 Sign out / Sound / Pings into the avatar menu** — first, it blocks people today. Keep the `[hidden]` rule.
2. **§2 Width rule** — wrapper per page, toolbar out of the tab row, fixed column widths, sidebar auto-slim < 1366, optional columns < 1280.
3. **§3 Pipeline**, **§4 status pop**, **§5 task card**.
4. **§6 Cabinet**: Hours (S3), Money Month/Payouts/Bank, Clients drawer (S7), Team (S6), Crew.
5. **§7 Excel**, **§8 global leftovers**.
6. Bump `?v=` on `board.css` and `app.js`.

## Before you say done
Walk `FIX2-LIST.md §9` at 1280 / 1440 / 1920 for DL, LP and MD. Compare December 2026 totals before vs after. Report per step what changed, what you could not match, and the screenshots listed in §9.

## Do not
- No live cutover, no studio push — canary only.
- Do not commit `data/*.xlsx`.
- Do not change the phone layout (tokens only).
