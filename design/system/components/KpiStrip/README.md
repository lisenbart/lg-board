# KpiStrip

Headline numbers of a module in one consistent format.

- `variant="inline"` (default): one line of `value label` pairs inside the toolbar row — Pipeline, Hours, Excel, Client door. Value in `figure` (Bricolage 20/800) `ink`, label `ink-muted`. `sep:true` draws a divider before a sub-group (e.g. the Playtika hour bank after the project counts). Nothing in the strip looks like a button.
- `variant="cards"`: only for money and the hour bank, where the number is the point — Money · Month, Hour bank. `figure` style value, `label` style caption below.
- Plurals are real: “1 project”, “2 projects”. Units sit in the value (`2.5 h`) or label, never both.
- Do not invent extra KPIs; show what the module shows today.
