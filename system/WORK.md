# SYSTEM · Work

Pipeline on the desk is the **Work UI**. Status, who, hours, and handoffs are owned here — not invented in the front.

Facade: `system.work` (under the hood: `direction_io`, `playables_io`, `tasks[]`).

---

## Playables status loops (SuperPlay)

Two loops on one card:

1. **Art** — Ready → WIP · Art → Art · LP → Art · Client → to DEV  
2. **HTML** — WIP · DEV → HTML · LP → Send · HTML → HTML · Client → Closed  

Slotomania Playables has no SFX pass. SuperPlay only after **HTML · Client**:

| Key | Label | Who sets | Next |
|-----|-------|----------|------|
| `sfx` | Add SFX | LP / DL only | AD: `wip` (WIP · SFX) or handoff `sfxin` |
| `wip` (from `sfx`) | WIP · SFX | AD (lead **or** AD help) | handoff `sfxin` |
| `sfxin` | SFX in | AD (lead **or** AD help) | DEV signal — sound ready in project **Sounds** folder |
| then DEV | WIP · DEV → Send to LP | seated DEV | puts SFX into HTML |

### Actors

- **Lead AD** = `assigneeId` (art owner — often Yulia).
- **AD help** = rows in `help[]` with an art_director (Anna often sits here for **sound** only).
- On `sfx` / WIP · SFX: **`playable_sfx_actor`** = lead AD **or** AD help. Art-loop statuses stay lead-AD-only.
- **SFX in** pings seated DEV (`programmerId`). No HTML link paste from AD — files live in Drive · Sounds.
- Add SFX notice pings lead AD **and** AD help.

### API / code

- Keys live in `PLAY_STATUS` / `PLAY_OPS_STATUSES` (`sfx`, `sfxin`).
- Gate: `playable_can_set`, `playable_next_statuses`, `playable_handoff_status`, `playable_part_open`.
- Helpers: `playable_sfx_work(task)`, `playable_sfx_actor(task, actor_id)`.
- Desk snapshot: `GET /api/system/registry` → `work.contract` (same rules for front).

---

## Status chip (desk rule — Work UX)

The Pipeline **status pill is a status control**, never a row-open control:

- Click → status pop only (choices and/or wait / “no next step for your role”).
- Never fall through to `openTask`.
- Dead `<span>` status chips are forbidden; always a `data-status-pop` button.
- Each role only sees **their** next statuses (AD help on art loop → wait text, not art chips; on Add SFX → SFX chips only).
