The production task board of Lisenbart Games Animation, in the **Brand Arcade** look: the logo's yellow and plum on a deep plum rail, bold capsule status pills, light and compact content. The status pill is still the loudest thing on screen.

Everything here serves people who live in the board all day — DL and LP steering, MD / TL / AD / DEV moving their own cards, clients checking where their work is. Information architecture, seat rights, statuses, Pipeline columns and the drawer's sections are **frozen**; this system only decides how they look.

## Principles

1. **One of everything.** One table, one switch control, one KPI format, one empty state, one place for the month, one place for identity. A screen that needs a second version of a component is a screen that needs fixing.
2. **Status is the signal.** The pill colour carries the phase of work. Rows, badges and backgrounds stay quiet so the pill reads first.
3. **Chrome earns its height.** Topbar 60px plus one 46px toolbar row, then a summary line, then content. On Pipeline the table starts within the top quarter of a 900px window.
5. **Brand in two colours, not ten.** Yellow (`accent`) means "you are here / do this": the primary button, the active tab, the current rail item. Plum (`brand-plum`) carries identity: the line name in the title, Line tags, the user avatar. Everything else is neutral or a status.
4. **Left edge never moves.** Every module starts at the same x; tables fill the width, reading content sits in a left-aligned column.

## Content fundamentals

- UI language is English, as the board is today. Status keys are written exactly as stored: `WIP · Art`, `Need Fixing · Art/HTML` — the middle dot with spaces, Title Case.
- People are named by first name and seat: “Юля · AD”, “Богдан · DEV”. Names stay in the language people use (Cyrillic stays Cyrillic).
- Buttons are verb first: “Create task”, “Open Drive”, “Send to client”, “Download Excel”.
- Numbers: hours `2.5 h` (dot decimal), money `$1,120.00`, dates `07 Dec` in tables and `02 Dec, 19:44 Kyiv` in history. An empty numeric cell is `—`.
- Real plurals: “1 project”, “4 projects”.
- No emoji in the UI. The URGENT flag is a red `!`, not an icon.

## Layout

- Studio shell: `Sidebar` (`sidebar-w`) + `Topbar` (`topbar-h`) + content on `bg` with `space-4` gutters.
- Directly under the topbar comes **one toolbar row** (`toolbar-h`): `Segmented` tabs on the left; search and actions (`Create task`, `Open Drive`) on the right. Under it, where the module has them, **one summary line**: `KpiStrip` (inline), a divider, then `LoadChip`s. No second row of actions, no separate Load block.
- Tables (`DataTable`) with 5 or more columns fill `content-max`. Tables with 4 columns or fewer (Hours, Client door, Settings · Team) sit in `reading-col` (720px), so the status never drifts far from the project name. Settings lists, Guide and forms use `reading-col` too. Everything is **left-aligned to the gutter**: never centred, never at a different x per tab.
- Gap between stacked blocks `space-3`; between unrelated sections `space-5`.
- The module name and month appear only in the Topbar. No H2 repeating “Hours” under it, no “Dec 2026 ·” inside Money.

## Colour

- Neutrals: page `bg` (faint lavender), every card and table `surface`, header and group rows `surface-sunken`, totals `surface-total`. Text `ink`, secondary `ink-muted` — both pass AA on all of them.
- `accent` is the logo yellow. Text on it is always `on-accent` (deep plum), never white. One yellow primary button per region (`Create task`, `Save`, `Send to client`).
- `brand-plum` for identity only: the line name after the client in the title (“SuperPlay **Playables**”), `lb-tag` Line badges, avatars. Never for a status, never for an action.
- `link` (violet) for Brief / Result links and the focus ring.
- The rail is `sidebar` (deep plum-navy). Client dots `client-*` appear on the rail and in client chips only.
- `danger` for Delete, URGENT `!`, late deadlines and the notices badge.
- Status colours are the eight `phase-*` fills, each with its own `on-phase-*` label colour (dark text on light fills, white on dark). All hold 5:1 or better. See StatusPill.

## Type

- Two families from Google Fonts: **Bricolage Grotesque** (`--font-display`) for the page title, KPI numbers, the wordmark and popover titles; **DM Sans** (`--font-sans`) for everything else. Both fall back to the system sans.
- `page-title` (display 22/800) once per screen. `figure` (display 20/800) for KPI numbers. `section-title` (14/700). `body` (13.5/400) in tables. `body-strong` (13.5/600) for project names and tabs. `small` (12.5/700) for pills and buttons. `label` (11/700, uppercase, 0.07em) for column headers, rail labels, KPI captions.
- Numbers use tabular figures and are right-aligned in tables.

## Shape and depth

- Capsules everywhere a thing is tapped or read as a token: pills, buttons, chips, search, month switcher — `radius-pill`. Tables, cards, popovers and the drawer — `radius-lg` (14px). Rail items and inputs — `radius-md`. Line tags — `radius-sm`.
- Borders, not shadows: tables and cards have a 1px `line` border and no shadow. Only floating things — StatusPop, menus, notices — get `shadow-pop`.
- Focus: a solid 2px `link` outline, 2px offset, on every interactive element.

## Rail (Sidebar)

- Clients are collapsible rows: dot, name, task count, chevron. Only the current client is open on load; a click opens or closes any client. The open client sits on `sidebar-open`.
- Lines sit under their client, indented. The current line is a `sidebar-active` capsule with a yellow pip. No left bars, no coloured group cards.
- CABINET items are plain rows; the current one uses the same capsule.
- No identity in the rail: identity lives in the Topbar.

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
- The Lisenbart Games Animation logo lives in the board's own `assets/logo.png`; it is not copied into this system yet. Until it is, the rail shows a yellow `LG` mark and the wordmark in `brand` type.

## Intentional additions

- `space-half` (4px) for gaps inside dense rows.
- `pill-w` (168px) × `pill-h` (26px): one size for every status pill on every surface.
- `LoadChip` replaces the Load cards; `EmptyState` replaces four different empty texts.
