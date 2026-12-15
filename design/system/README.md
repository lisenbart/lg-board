The production task board of Lisenbart Games Animation: one calm, dense work surface where the status pill is the loudest thing on screen.

Everything here serves people who live in the board all day — DL and LP steering, MD / TL / AD / DEV moving their own cards, clients checking where their work is. Information architecture, seat rights, statuses, Pipeline columns and the drawer's sections are **frozen**; this system only decides how they look.

## Principles

1. **One of everything.** One table, one switch control, one KPI format, one empty state, one place for the month, one place for identity. A screen that needs a second version of a component is a screen that needs fixing.
2. **Status is the signal.** The pill colour carries the phase of work. Rows, badges and backgrounds stay quiet so the pill reads first.
3. **Chrome earns its height.** Topbar 48px plus one 40px toolbar row, then content. On Pipeline the table starts within the top quarter of a 900px window.
4. **Left edge never moves.** Every module starts at the same x; tables fill the width, reading content sits in a left-aligned column.

## Content fundamentals

- UI language is English, as the board is today. Status keys are written exactly as stored: `WIP · Art`, `Need Fixing · Art/HTML` — the middle dot with spaces, Title Case.
- People are named by first name and seat: “Юля · AD”, “Богдан · DEV”. Names stay in the language people use (Cyrillic stays Cyrillic).
- Buttons are verb first: “Create task”, “Open Drive”, “Send to client”, “Download Excel”.
- Numbers: hours `2.5 h` (dot decimal), money `$1,120.00`, dates `07 Dec` in tables and `02 Dec, 19:44 Kyiv` in history. An empty numeric cell is `—`.
- Real plurals: “1 project”, “4 projects”.
- No emoji in the UI. The URGENT flag is a red `!`, not an icon.

## Layout

- Studio shell: `Sidebar` (`sidebar-w`) + `Topbar` (`topbar-h`) + content on `bg` with `space-3` gutters.
- Directly under the topbar comes **one toolbar row** (`toolbar-h`): `Segmented` tabs on the left, then the `KpiStrip`, then `LoadChip`s; actions (`Create task`, `Open Drive`, search) on the right. No second row of actions, no separate Load block.
- Tables (`DataTable`) fill `content-max`. Settings lists, Guide and forms use `reading-col` (720px), **left-aligned to the gutter** — never centred, never at a different x per tab.
- Gap between stacked blocks `space-4`; between unrelated sections `space-5`.
- The module name and month appear only in the Topbar. No H2 repeating “Hours” under it, no “Dec 2026 ·” inside Money.

## Colour

- Neutrals: page `bg`, every card and table `surface`, header and group rows `surface-sunken`, totals `surface-total`. Text `ink`, secondary `ink-muted` — both pass AA on all three surfaces.
- Actions use `accent` only. The second blue (`#007aff`, iOS) is retired; Create task, Save, links and focus are all `accent`.
- Clients are told apart by `client-superplay`, `client-playtika`, `client-slotomania` as a 3px mark or an 8px dot — never as a fill behind text.
- `danger` is for Delete, URGENT and overdue dates.
- Status colours come from the eight `phase-*` tokens. See StatusPill for the mapping. Every phase fill holds white text at 4.5:1 or better; the old orange (#ff793d, 2.6:1) and blue (#4c8bf5, 3.3:1) are replaced.
- Fix (red) and Done (green) differ by hue; the label always disambiguates, so a pill is never shown without text.

## Type

- One family, the system stack `--font-sans` (SF Pro on Mac, Segoe UI on Windows). No webfont.
- `page-title` (16/600) once per screen in the Topbar. `section-title` (13/600) for card and group headings. `body` (13/400) for everything in tables. `body-strong` for the project name. `small` (12) for pills, buttons, secondary text. `label` (11/500 uppercase) for column headers and KPI captions. `figure` (20/600) only in money and hour-bank cards.
- Numbers use tabular figures and are right-aligned in tables.

## Shape and depth

- `radius-sm` (4px) for pills, chips, buttons, inputs; `radius-md` (8px) for tables, cards, popovers; `radius-lg` (12px) for the drawer and phone sheets.
- Borders, not shadows: tables and cards have a 1px `line` border and no shadow. Only floating things — StatusPop, menus, notices — get `shadow-pop`.
- Focus: a solid 2px `accent` outline, 2px offset, on every interactive element.

## Status language

- Eight phases, one colour each: Start, Work, Studio check, Client, Fix, Done, Paused, Stopped.
- **Studio check** (ball with LP or TL: Art · LP, HTML · LP, TL Check, Ready to send, Sent to LP, Send · HTML) is the only striped pill, and it is striped everywhere.
- **StatusPop** opens anchored under the pill. DL and LP get the full list grouped by phase, in one fixed order, current status ringed, title “Status”. MD, TL, AD and DEV get “Next step” with only their 1–3 options.
- Actions such as “Send to client” and “Send preview” are buttons above the list, never pills.
- **Client door** shows six states only (owner decision, locked): Ready to Start, WIP, Client review, On Pause, Cancelled, Closed. Work, Studio check and Fix all read “WIP”; Need Fixing after a client's rejection reads “WIP”. Use `StatusPill audience="client"`. Internal keys never reach the client.

## Surfaces

- **Studio**: Sidebar + Topbar + toolbar row + content.
- **Client door**: no Sidebar and no seat switcher. A light header with the client's logo or name (the same layout for every client), the month, and `Download Excel` as a default button. Tables via `DataTable`, statuses via `audience="client"`.
- **Phone** (≤ 480px): rows become cards (project name, client-or-studio status pill, deadline, avatars); the status is always visible without horizontal scroll. Bottom bar Queue / For you stays as it is.

## Iconography

- Line icons, 16px, 1.8 stroke, `currentColor`, used sparingly: notices bell, chevrons, overflow. No icon library is bundled yet; the bell is an inline SVG in `Topbar`.
- The Lisenbart Games Animation logo lives in the board's own `assets/logo.png`; it is not copied into this system yet. Until it is, the Sidebar shows the name in plain type.

## Intentional additions

- `space-half` (4px) for gaps inside dense rows.
- `pill-w` grows from 148px to 168px so the longest status key is never truncated.
- `LoadChip` replaces the Load cards; `EmptyState` replaces four different empty texts.
