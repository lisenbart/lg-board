# Segmented

One switch control with two looks; it replaces browser-tabs, pill segments and heavy-border chips.

- `variant="tabs"` (default): module sub-views — Pipeline / Excel / How it works; Month / Payouts; Clients / Team / Crew. Text tabs with a 2px `accent` underline on the selected one, sitting in the toolbar row.
- `variant="chips"`: a **filter** inside a module — the client filter in Money, Hours, Crew. Selected chip = `accent-soft` ground + `accent` border; each client carries its `client-*` dot.
- With fewer than two items it renders nothing: LP's Settings shows Crew directly, without a one-tab switch.
- The client filter follows the sidebar's client when one is open, and the sidebar never silently changes because of a chip.
