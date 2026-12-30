# LG Style: the visual language of Lisenbart Board

All board styling comes from **one file: `assets/lg-style.css`**.
Every colour, line, radius and shadow is a `--lg-*` token. Raw hex or rgb values are not allowed in any other file.

## Roles: each colour has one job

| Token | Value | Use it for | Never for |
|---|---|---|---|
| `--lg-bg` | #F2F2F7 | page background, task-card body | cards |
| `--lg-card` | #FFFFFF | cards, menus, inputs, table rows | — |
| `--lg-head` | #F7F7F8 | table headers, totals rows | inactive buttons |
| `--lg-fill` | #EFEFF1 | segment track, secondary button, disabled, read-only, neutral tags | text |
| `--lg-fill-strong` | #E8E8EA | strip behind the Safari view tabs, pressed state | — |
| `--lg-line` | #E5E5EA | card, table and menu borders | fills |
| `--lg-line-row` | #F0F0F2 | lines between rows, separators | — |
| `--lg-line-input` | #D1D1D6 | input borders, column-resize handles | — |
| `--lg-focus` | #A9AED0 | focus ring, selected outline | — |
| `--lg-ink` → `--lg-ink-4` | #1C1C1E / #636366 / #8E8E93 / #AEAEB2 | main text / secondary text / labels and dates / disabled | — |
| `--lg-plum` | #8E2A6E | the single primary action, active view tab | decoration |
| `--lg-navy` / `--lg-navy-soft` | #292F4C / #EEF0F8 | sidebar, selected row or tile, NEW tag | buttons |
| `--lg-yellow` | #FFC93C | brand mark, Today, pin | text |
| `--lg-red` (+ `-ink`, `-soft`) | #FF3B30 | late, urgent, delete, unread badge | decoration |
| `--lg-green` (+ `-ink`, `-soft`) | #34C759 | ok, paid, switch on | — |
| `--lg-orange` (+ `-ink`, `-soft`) | #FF9500 | waiting, example data | — |
| `--lg-blue` (+ `-ink`, `-soft`) | #007AFF | links, @mentions, NOW | — |
| `--lg-st-*` | as today | status pills only | anything else |

## Shapes

- **Radius:** `--lg-r-sm` 6 for pills, tags and segment thumbs. `--lg-r-md` 8 for buttons and inputs. `--lg-r-lg` 12 for cards, menus and popovers. `--lg-r-xl` 16 for modals. `--lg-r-round` for avatars and switches.
- **Shadow:** `--lg-shadow-pop` for every menu and popover, with no border. `--lg-shadow-modal` for modals, the task card and the status popup. Both are grey and compact. The scrim is `--lg-scrim`.
- **Sizes:**
  - button 32;
  - input 36;
  - tag 20;
  - menu row 34;
  - status pill 157 × 30, or 24 high (compact) in Excel.

## Components

- **Menu**, the same for every dropdown (user, bell, Who, Team, ⋯):
  - card background, radius 12, padding 6, pop shadow;
  - rows 34 high with radius 8;
  - hover `--lg-hover`;
  - selected: `--lg-navy-soft` with a navy ✓;
  - destructive items in red text.
- **Tag:** one shape (20 high, radius 6, 11/700). The colour says the state:
  - neutral (`--lg-fill` + ink-2): roles, To invoice, Waiting;
  - green: ok, Quoted, Paid;
  - blue: NOW, @mention;
  - orange: waiting;
  - red: late, urgent;
  - solid navy: NEW.
- **Task-card section:** white card. The heading is 11px uppercase `--lg-ink-3`. No tinted section heads.
- **Table:** `--lg-head` header with ink-2 text, white rows, `--lg-line` border, `--lg-line-row` row lines. A group header is a white bold row.
- **Buttons:**
  - primary: plum;
  - secondary: fill + ink;
  - quiet: ink-2 text;
  - danger: red text;
  - disabled: fill + ink-4, never pink.

## Rule for new UI

When you add UI, use only `--lg-*` tokens. If a new colour is needed, add a token here with its role first.
