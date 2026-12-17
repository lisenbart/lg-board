# Prompt for Cursor — re-skin LG Board to "Calm · Brand"

You are working in the Lisenbart Board repo (canary runs at http://127.0.0.1:43161; front = `assets/app.js`, `assets/board.css`, `index.html`; design tokens also in `design/system/tokens.css`).

Read first, in this order:
1. `BOARD-MAP.md` — the full map: IA, page template, components, every screen with its `state.view` key and render function, status system, approved structure changes (§6), copy, acceptance checklist.
2. `tokens-calm.css` — new values for the SAME CSS variable names you already use in `board.css :root`.
3. `screens/*.png` — the target look (1440 px). `C16StatusMap.png` is the full status pop map per seat.

## Goal
Change how the board LOOKS. Keep how it WORKS.
- Keep all data, API calls, `state.*`, render functions, permissions, status keys, transitions and pop choices as they are.
- The only behaviour/structure edits allowed are S1–S9 in `BOARD-MAP.md §6`. If a screen seems to need anything else (a field, a column, a total the front does not have), keep what the front shows today and list it for me at the end — do not invent data.

## Do it in this order (commit after each step, short messages)
1. **Tokens.** Replace the `:root` values in `assets/board.css` and `design/system/tokens.css` with `tokens-calm.css` (same names; add the NEW ones). Add `[hidden]{display:none!important}`. Swap the Google Fonts link to Figtree 400/500/600. Remove remaining hard-coded colours that fight the tokens (yellow primary buttons, `#0073ea`-style blues, stripe gradients on review statuses).
2. **Components.** Buttons (one plum primary per screen), chips (All first, plum active), tabs (plum underline), status labels (flat, radius 4, white text, width `--pill-w`), tables (sentence-case header 34px, rows 40px, colour-coded groups with 6px left bar), KPI row + one hero card, one-line empty sections, drawer, popovers (Escape/outside click close). Max weight 600.
3. **Layout.** Every desktop page: content max 1120px, left-aligned; primary button aligned with the table's right edge. Remove full-width stretching.
4. **Pipeline screens** P1–P7 as in the map (board, task card, My projects, Excel, How it works, For you, status pop).
5. **Cabinet** S1, S2, S3, S5, S6, S7, S8 + screens C1–C9 (Hours, Money Month/Payouts/Bank, Settings Clients/Team/Crew, avatar menu). Bank = today's `ownerFinance`, translated to English.
6. **Pipeline Playtika** S4 (one-line hour bank).
7. **Client door + Login** O1–O2. Phone (O3): no layout change, tokens only.
8. **Copy** §7: English everywhere, number format.
9. **Bump** `?v=` on `board.css` and `app.js` in `index.html`.

## Check before you say done
Run the canary and walk `BOARD-MAP.md §8` for seats DL, LP, TL, MD, AD, DEV and the /superplay + /playtika client doors at 1440×900. Compare December 2026 totals on Money · Month, Payouts and Hours before vs after — they must be identical. Then give me: what changed per step, anything you could not match without new data, and screenshots of DL Pipeline, DL Money · Month, LP Pipeline, MD My projects.

## Do not
- No live cutover, no studio push — canary only.
- Do not commit `data/*.xlsx`.
- Do not change status keys, transitions, `statusPopChoices`, permissions beyond S1, or any API/data shape.
- Do not touch the phone layout beyond tokens.
