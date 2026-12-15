# Topbar

The 60px bar on top of every studio screen; it holds exactly four things.

1. **Title** — `page-title` in Bricolage: client in `ink`, line in `brand-plum` on Pipeline (“SuperPlay **Playables**”), module name elsewhere (“Money”, “Hours”, “Settings”). This is the only place the module name appears; no repeated H2 below it.
2. **Month** — the month navigator (frozen). Shown on modules that are monthly; never repeated inside the page (“Dec 2026 ·” in Money goes).
3. **Notices** — bell with a count badge in `danger`. Count 0 = no badge at all.
4. **Identity** — one chip: avatar initial, first name, seat (DL / LP / MD …). It opens the seat switcher. The sidebar footer and the “Finance / FN” label are gone; the seat is the one name.

- Consumer provides `title`, `subtitle`, `month`, `notices`, `me`.
- Not used on Client door (see README: Client door).
