# DataTable

The one table for the whole board: Pipeline, Excel, Hours, Money, Payouts and Client door all render through it.

- Header row: `surface-sunken`, `label` style (11px/500, uppercase, `ink-muted`), height `head-h`.
- Body rows: height `row-h` (36px desktop), `body` 13px, dividers `line-soft`. Hover = `surface-sunken`.
- Group row (`kind:'group'`): a full-width row with the group name and count, `surface-sunken`, 12px/600. Replaces “Playable DM” / “MGX SGH” bars.
- Total row (`kind:'total'`): `surface-total`, 600 weight, top border `line`. Replaces the dark blue-grey TOTAL bars.
- Numbers: `align:'num'` → right-aligned, tabular figures. One number format everywhere: `2.5` hours with a dot, `$1,120.00` money. No `0,0`.
- Empty numeric cell is `—`, never `0` and never blank.
- Width: 5+ columns fill the content width; 4 columns or fewer sit in `reading-col` (720px), left-aligned. The consumer sets this on the wrapper. No empty trailing columns either way.
- Row tint: only `tint:'fix'` (Pipeline). Line badge is the neutral `lb-tag`, not a coloured block.
- Consumer provides `columns` (frozen sets — Pipeline keeps Line · Project · Time · Status · Brief · Result · Who · Dead Line) and `rows`.
