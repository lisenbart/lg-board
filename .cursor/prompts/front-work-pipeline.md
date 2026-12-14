# Front prompt · Pipeline = Work UI

Use this when changing Pipeline / task drawer / status chips / phone queue for Playables.

## Source of truth

- **Backend SYSTEM · Work** owns statuses, seats, hours, handoffs (`system/work.py`, `system/WORK.md`).
- Front **displays and sends** status changes. Do not invent parallel status keys or seat rules in JS that the backend rejects.
- Read the contract from `GET /api/system/registry` → `work.contract` (and `system/WORK.md`) before changing chips.

## SuperPlay Playables · SFX (desk)

After **HTML · Client**, LP may set **Add SFX** (`sfx`). Slotomania: no SFX chip.

Flow:

1. LP → `Add SFX`
2. AD → optional `WIP · SFX`, then **`SFX in`** (`sfxin`)
3. Sounds live in the project **Sounds** folder — **no AD HTML paste**
4. `SFX in` = signal for **DEV** (notice) → DEV puts sound into HTML → Send to LP

Actors:

- Sound AD is **Anna** (skill). She may be **lead AD** (`assigneeId`) **or AD help** (`help[]`) while another AD stays art lead.
- On Add SFX / WIP · SFX only: lead AD **or** AD help may change status (`playableSfxActor` / backend `playable_sfx_actor`).
- On art loop: only lead AD. Help sees wait text, not art chips.
- On `sfxin`: DEV’s turn. AD does not keep SFX chips.

## Status pill (hard rule)

- Status chip/pill click **only** opens the status pop (or shows wait / “no next step for your role”).
- **Never** open the task card from a status click.
- Always render a `button` with `data-status-pop` — never a dead `<span>` that bubbles to `openTask`.
- Row click may open the card; ignore `.cell-status`, `[data-status-pop]`, `.phone-status`.

## Role budget

Each seat only gets statuses for **their** job on that card (MD sequence, AD art or SFX, DEV HTML). Do not dump the full LP grid to performers.

## Out of scope here

Client terms, Employees pay/FOP, Finance totals — other SYSTEM modules. Do not bolt them onto the Pipeline status pop.
