# StatusPill

Shows a task's status as one bold capsule (`pill-w` × `pill-h`, `radius-pill`) whose colour is its **phase**, not its individual key. Each phase has its own label colour (`on-phase-*`): dark text on the light fills (start, studio check, fix, done, paused), white on the dark ones (work, client, cancelled).

The internal keys (Ready to Start, WIP · Art, Art · LP …) are frozen. Each key belongs to one of eight phases, and the phase alone picks the colour:

| Phase | Token | Keys |
| --- | --- | --- |
| Start | `phase-start` | Ready to Start |
| Work | `phase-work` | WIP · Art / MD / DEV, to DEV, Add SFX, SFX in, Finalize · MD |
| Studio check | `phase-review` + stripe | Art · LP, HTML · LP, TL Check, Ready to send, Sent to LP, Send · HTML |
| Client | `phase-client` | Art · Client, HTML · Client, Preview · Client, Client |
| Fix | `phase-fix` | Need Fixing (all) |
| Done | `phase-done` | Closed |
| Paused | `phase-paused` | On Pause |
| Stopped | `phase-cancelled` | Cancelled |

- The hand-off stripe means “ball is with LP/TL” and appears on **every** surface — table, pop, drawer, Guide. Not on some and solid on others.
- Width is always `pill-w` (168px), on every surface — table, StatusPop, drawer, Guide, Client door. There is no other width. The longest key (“Need Fixing · Art/HTML”) fits at 12px.
- `audience="client"` renders one of six client states (owner LOCK): Ready to Start / WIP / Client review / On Pause / Cancelled / Closed. Work, Studio check and Fix all read **WIP** to the client.
- `onClick` turns it into the trigger for StatusPop; the pop anchors under this pill.
- Do not tint the row with the same colour. A row carries one signal: the pill. Only `tone-fix` rows are tinted, and only in Pipeline.
- Red (Fix) and green (Done) differ in hue only; the label always disambiguates. Do not show a phase pill without its text.
