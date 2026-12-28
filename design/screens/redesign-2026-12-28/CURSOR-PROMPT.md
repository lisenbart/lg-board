# Prompt for Cursor — paste everything below

You are restyling the Lisenbart Board canary (http://127.0.0.1:43161 / http://localhost:43161) to a new design, **visually 1:1** with the mockups in this folder. The canary already runs the new board architecture — **do not break it**. This task is the look and the placement of elements, not new logic.

## Read first
1. `DESIGN-SPEC.md` — the full spec, screen by screen (IDs R00–R17 desktop, P1–P7 phone), then `DESIGN-SPEC-ADDENDUM.md` (S01–S23, P8–P10, extra controls). The addendum wins where they differ.
2. `screens/*.png` — the target pictures. When the spec and a picture disagree, the picture wins for the look and the spec wins for behaviour.
3. `reference/*.html` — open in Chrome to measure sizes, colours, spacing. These use mockup class names: **never paste their markup or class names into the board**. Rebuild the same look on the board's own DOM.
4. `tokens.css` — colours, type, radii, sizes. Add it as `assets/redesign-tokens.css` (loaded before `board.css`) or merge the values into the existing `:root` — your choice, but use these values.

## Hard rules
- **Do not change:** data, API calls, server code, state shape, `state.view` names, routing, client doors, status keys/labels/order/transitions, `PLAY_STATUS_BY_ROLE`, seat rights, who sees Cabinet, `sortedTasks()`, `pipelineDueBucket()`, filter predicates, Drive/Excel writing, Monobank sync, payout math, number formats (`$1,234.56`, `68 853,44 ₴`, Excel `0,0`).
- **Allowed:** CSS; the HTML that existing render functions output (re-order, wrap, rename classes inside those templates); small UI-only JS: the sidebar Pipeline | Cabinet switch, popover positioning, the Timeline view (read-only, §3), the Result paste field in the row (must call the same save the card already uses), `min-width:900px` for desktop. USD/UAH is read-only text everywhere. Money figures in the pictures are examples — use real data.
- If something in the spec needs a new field, endpoint or permission — **stop and list it instead of building it**.
- Selector and function names in the spec are from app.js v605 / board.css v429. Check each one in the current code; if it moved, find the element by role and continue.
- Text is black/grey only. Colour only in status capsules, the red late dot, the red urgent "!", badges, avatars, client dots. Plum = one primary button per screen.
- No table cell ever wraps (one line + ellipsis), fixed row heights, only the Project column stretches.
- Desktop never switches to the phone layout: phone UI only under `html.phone-ui` (as now); desktop `min-width:900px` with sideways scroll below that. Responsive changes follow the content width (container query on the main area), see R00 and DESIGN-SPEC §0.
- Do not commit `data/*.xlsx`. No live cutover, no studio push.

## Order of work (one commit per step, check each step in the browser before the next)
1. **Tokens + shell:** tokens, page background, sidebar V3 (switch, pinned 232 / rail 64, no profile block), title row (overline + large title, month stepper, bell, seat chip), toolbar row (segmented Tasks · Timeline · Excel · How it works; search, Open Drive, Copy link, + Create task). Desktop min-width 900.
2. **Tasks:** filter tiles + load tile + small chip row, single column header, group cards, rows (urgent mark, code, name, capsule 156px, two-line dead line, avatars, Result link / paste), Who popover. Container rule for content ≤ 1000px (R03).
3. **Overlays:** task card (#drawer) re-layout, status pop, For you dropdown, seat menu (#deskHopMenu), Create task modal, Excel restyle.
4. **Cabinet:** summary strip, tables filling the card, Hours (+ Playtika bank and DL editor), Money · Month (+ Tax, one-client view, Prepaid DM, invoice buttons), Payouts (all groups, Act, read-only USD/UAH), Bank, Settings · Clients (+ client panel) / Team (+ person card) / Crew, empty states.
5. **Timeline view** (R04): read-only, bar start = first status-history entry (else first day of the month), late bars run to today with red diamond and "N days over", click opens the card.
5b. **Login, client doors, How it works, LP / performer / per-board Tasks, full task cards** (addendum A1–A8, B).
6. **Phone (phone-ui):** tab bar (rename "Фінанси" → "Bank"), Queue one-line rows with 128px capsules and a flat `sortedTasks()` list, status sheet (+ On Pause / Cancelled), full-screen card with all current blocks, board picker sheet with lines (+ seat if available) and Pings / Sound / Sign out, For you, Hours, Money (Month / Payouts), Bank. Remove hint texts from the layout.

## Check before you say it's done
- Compare side by side with `screens/` at window widths **1920, 1440, 1280, 1100, 900** (DL seat, SuperPlay · Playables, December 2026) and phone **390×844** (DevTools device mode with the phone-ui path). No text wraps, no element jumps between widths, toolbar and table right edges line up.
- LP seat: no switch, no Cabinet, Pipeline only; status pop shows only LP's allowed statuses.
- Every existing action still works: status change, Who change, card Save/Cancel, Mark Closed, Delete (cancel at the confirm), Create task (cancel), Copy link, Open Drive, month switch, filters, For you mark read, seat switch, Sound/Pings, Sign out, Excel Read Drive, Payouts Paid toggle, Sync Monobank (do not press on live data).
- Write a short list of anything you could not match 1:1 and why.
