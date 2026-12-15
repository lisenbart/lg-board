# Sidebar

The studio rail in the Brand Arcade look, variant S2: clients are collapsible rows; its structure (PIPELINE clients → lines, CABINET modules) is frozen.

- Ground `sidebar`. Top: yellow `LG` mark and the LISENBART / GAMES wordmark (`brand`), until the real logo is copied in.
- Each client is a button row: `client-*` dot, name (700), task count in `sidebar-label`, chevron. Only the client of the current line starts open; any row toggles on click. The open row sits on `sidebar-open`.
- Lines are indented under their client in `sidebar-ink-muted`. The current line is a `sidebar-active` capsule (`radius-md`) in `sidebar-ink` with a yellow pip. No left bars, no coloured group cards.
- CABINET items are plain rows; the current one uses the same capsule.
- Seat rules stay as they are (LP: no Money/Hours; MD: Pipeline only).
- No identity footer: identity lives in the Topbar.
- Consumer provides `clients` (`id`, `name`, `color`, `lines`, optional `count`), `cabinet`, `current` (`"client/Line"` or a cabinet name), optional `open` (client ids to open).
