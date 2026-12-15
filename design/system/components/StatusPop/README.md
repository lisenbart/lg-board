# StatusPop

The popover that changes a task's status. It opens anchored under the pill that was clicked — never centred on the screen.

**Two modes, by seat (rights are frozen):**

- `mode="full"` — DL and LP. Title **Status**, the task's current status named top-right and ringed in the list. All keys of the line, grouped by phase in pipeline order (Start → Work → Studio check → Client → Fix → Done → Paused → Stopped). The order is the same for DL and LP; it never reshuffles per seat.
- `mode="next"` — MD, TL, AD, DEV. Title **Next step**, only the 1–3 allowed next statuses as pills. Nothing else.

**Actions are not statuses.** “Send to client”, “Send preview” are passed as `actions` and render as buttons above the list (first one primary). They are never drawn as pills.

- Consumer provides: `line` or `statuses`, `current`, `actions` (LP only), `options` (next mode), `onPick`.
- Pills inside keep `pill-w` (168px), two per row; the pop is 480px wide for that.
- Close on Esc, outside click, or pick. The click that closes it must not be swallowed — the next click on the page acts immediately (bug in the current board).
