# Front prompt · Money = Finance UI

Use this when changing Cabinet Money / NBU / Tax / Employees pay UAH / Studio ledger FX.

## Source of truth

- **Backend SYSTEM · Finance** owns the month picture, payouts, invoices, FOP acts (`system/finance.py`, `system/FINANCE.md`).
- Front **displays** `GET /api/finance/snapshot` and **writes** rate meta via `/api/meta/update`. Do not rebuild snapshot math in the desk.
- Read `system/FINANCE.md` before changing NBU/Tax or Money remount behavior.

## NBU / Tax (hard rule)

Editing NBU USD/UAH or Tax must stay on the mounted field:

- `type="text"` + `inputmode="decimal"` (+ custom ▴▾), never native `type="number"`.
- Paint UAH **immediately** from the field; debounce API save.
- After save: `applyState(…, { render: false, keepFinance: true })` — **never** clear `finApi` on a rate-only ack.
- While `financeRatesBusy()` (focus or in-flight save): no full Money `render()` from live-sync or snapshot fetch.
- Do not toast on silent rate saves.

Breaking this remounts Money → lag, value jump, Unassigned flash.

## Unassigned

MGX **Unassigned** = leftover hours without a person from the Finance snapshot. Not an NBU side-effect. Fix remount races; do not hide real unassigned hours to paper over a remount bug.

## Paid · hours vs fixed (hard rule)

SuperPlay Payouts has three blocks. Each person’s **To pay / Paid** is keyed by direction **and** mode:

- MGX / Playables **hourly** → `mode: "hourly"`
- Playables **fixed DM** → `mode: "fixed"`

Never reuse one Paid stamp across hourly and fixed. Buttons must send `data-mode` / API `mode`. Read `system/FINANCE.md` § Paid stamps.

## FOP acts vs person profile

- **Acts** (pick packs, draft, status, download) stay on Money / Finance APIs.
- **Person FOP / bank / Drive folders** → Team person card · **Employees**. Read `.cursor/prompts/front-employees-person-card.md` and `system/EMPLOYEES.md` before changing those fields.

## Out of scope here

Pipeline status, Crew chips, Client doors, person-card FOP onboarding — other SYSTEM modules / prompts.
