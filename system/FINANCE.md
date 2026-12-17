# SYSTEM · Finance

Cabinet **Money** on the desk is the **Finance UI**. Snapshot math, payouts, invoices, FOP acts, and FX/tax meta are owned here — the front displays and edits rates without inventing a second calculator.

Facade: `system.finance` (under the hood: `finance_io`, `fop_io`, `playtika_bank`).

Month picture: `system.finance.picture(db, month)` → `GET /api/finance/snapshot`.

---

## NBU / Tax rate edit (desk rule — Finance UX)

`meta.nbuRate` and `meta.taxPct` are Finance inputs. Editing them must **never remount** the Money page.

### Hard rules

1. **Text field**, not `type="number"` — native steppers fight locale/step and jump the value.
2. **Instant paint** — on input / ▴▾ / ArrowUp·Down, update UAH cells from the live field (`refreshStudioMoney` / `refreshEmployeePay`). Do not wait for the API.
3. **Debounced save** to `POST /api/meta/update` (NBU ±0.01, Tax ±0.1). Keep focus; do not `toast` on silent saves.
4. **`applyState(state, { render: false, keepFinance: true })`** after a rate save — must **not** clear `state.finApi` / `finSnapCache`. Clearing the snapshot forces `ensureFinanceSnapshot` → full `render()` → field remount, lag, value jump, and **Unassigned row flash**.
5. While the rate field is focused **or** a rate save is in flight (`financeRatesBusy()`): live-sync and snapshot callbacks **soft-apply** only (`refreshFinanceFxViews`), never full Money remount.
6. Custom ▴▾ steppers (±0.01 NBU / ±0.1 Tax) next to the field; keyboard arrows do the same.

### Helpers (desk)

- `finNbuFieldHtml`, `bindFinRateFields`, `saveNbuRate`, `saveTaxPct`
- `applyNbuLocal` — also patches `state.finApi.nbu` when a snapshot is cached
- `financeRatesBusy`, `keepFinance` on `applyState`

### Unassigned row

`Unassigned` on Employees · MGX is **real leftover hours** with no person (`fin.unassignedProjects` / snapshot `unassigned`). It is not caused by NBU. Remount-on-save made it look like it “appeared” on every rate click — that flash is forbidden; the row itself stays when hours are unassigned.

---

## Paid stamps (Money · Payouts)

Desk marks: **To pay** / **Paid** (`fin-paid-btn`). Design: same verbs on Payouts tables (`design/artboards/MoneyPayouts.dc.html`).

Three SuperPlay payout blocks are **independent**:

| Block | Direction | Mode | `meta.employeePaid` key |
| --- | --- | --- | --- |
| 1 · MGX (hourly) | `mgx` | `hourly` | `hourly:mgx:{personId}` |
| 2 · Playables · Hourly | `playables` | `hourly` | `hourly:playables:{personId}` |
| 3 · Playables · Fixed DM | `playables` | `fixed` | `fixed:playables:{personId}` |

Hard rules:

1. Stamping Paid on **hours** must **not** flip Paid on **fixed DM** (and the reverse).
2. API `POST /api/finance/employee-paid` requires `mode` (`hourly` \| `fixed`) plus `direction` / `personId`.
3. Helpers: `employee_paid_key`, `is_employee_paid`, `set_employee_paid` (`finance_io` / `system.finance`); desk `employeePaidLookup` / `employeePaidBtn` / `stampEmployeePaid` with `data-mode`.
4. Legacy keys `{dir}:{personId}` / bare `{personId}` count as **hourly only** — never as fixed. Writing a new stamp drops the ambiguous legacy key for that person/dir.
5. Slotomania crew hours stay on `crewPaid` / `crewPaidPeople` (task-level) — not `employeePaid`.

---

## FOP acts (money documents)

Finance owns **acts**: draft → sign → pay, DOCX/PDF, Drive upload of the act file, open-pack selection, FX on the act.

Person legal / bank / contract / Drive **folders** are **Employees SoT** — see `system/EMPLOYEES.md`. Do not store a second profile copy under Money.

### Templates (Finance assets, filled from Employees pack)

- Act: `data/finance/templates/act_fop.docx`
- Contract: `data/finance/templates/contract_fop.docx` (Yulia skeleton; executor block replaced per `person.fop`)

### Seed pointers (profile lives on Employees)

Enabled packs: `fop_io.SEED_PROFILES` via `system.employees.ensure_fop_profiles`.

| Id | Seat | Contract | Work title (default) |
| --- | --- | --- | --- |
| `artdir2` Юля | AD | `09/12/26` | Створення художнього оформлення (арту)… |
| `manager` Анастасія | LP | `16/12/26` | Продюсування інтерактивних рекламних анімацій |
| `programmer1` Богдан | DEV | — | flag until Drive pack ready |

Onboarding a new FOP seat: fill **Employees person card** (same density as Yulia) in the same pass as Drive docs. Half-empty card with only `workTitle` is forbidden — `FOP_CARD_APPLY` + `deploy/update.sh` exist to heal live `db.json`. Live desk deploys from **GitHub `lisenbart/lg-board` `studio`**.

## Owner Finance (особистий кабінет · Фінанси)

**LOCKED** (2026-12-17) — feature slice frozen: access, Monobank read-only, all-months team debt, tax reserve, Studio-page chrome (no Pipeline/KPI/Load). Do not change behavior without an explicit unlock. Polish = visual only unless he asks for logic.

Closed page for the **board owner only** (Dmytro). Not Money · Month / Payouts.

### Access

- Server gate: `owner_finance_io.session_is_owner(sess)` on every `/api/owner/finance/*` route.
- Owner = email allowlist, or `ownerAuth` + finance home, or classic DL PIN home (`homeRole=finance` + `homeSeatId=finance`). Never UI-hide alone. Manager / crew home seats get **403**.
- Desk: live **Studio → Фінанси**; canary **Cabinet → Фінанси**. Phone bottom bar **Фінанси** only when `canOwnerFinance()` — click must open `ownerFinance` (DL only). Not the per-client Money/Finance under SuperPlay.
- Webhook `POST /api/hooks/monobank` has no session (Monobank pushes); it only ingests StatementItem rows into local store.
- Lock tests: `tools/test_owner_finance.py`. Front prompt: `.cursor/prompts/front-owner-finance.md`.

### Monobank (read-only)

- Token: `MONOBANK_TOKEN` in process env / VPS `.env` — never front, never git.
- Module: `monobank_io` + `owner_finance_io`.
- FOP accounts only (`type == fop`); personal cards hidden.
- Statements cached under `data/owner_finance/store.json` (gitignored); pull ≤31-day chunks with 60s personal cooldown; webhook appends new ops.
- USD→UAH from public `GET /bank/currency`, cached ~30 min (fallback NBU/meta).

### Matching client inflows → invoices

- Counterparty heuristics: SuperPlay vs Playtika-payer (Playtika + Slotomania under one payer).
- Auto-match: amount + currency + date ±7 days against catalog built from:
  - SuperPlay `issue_invoice` index
  - Slotomania task `invoiceAmount` / date / number
  - Playtika bank orders (`hours × $35` when no explicit amount)
- Unmatched inflows stay flagged; owner can `POST /api/owner/finance/match`.

### Team debt + tax reserve

- Debt = accrued − Paid for SuperPlay / Playtika / Slotomania across **all board months** (not only the desk month). Paid stamps stay per-client / per-month / per-mode — unchanged.
- FOP 6% employer top-up on unpaid fixed DM seats (`fopUsd`) shows as a separate line when present (summed across those months).
- Tax reserve = `taxReservePct` (default 6%, owner setting) × client inflows in the current calendar quarter.
- **Мої гроші** = FOP balances (UAH + USD×FX) − team debt − tax reserve.

### Desk

- Cabinet / Studio nav **Фінанси** only when `session.ownerFinance`.
- No Pipeline · Excel · Guide tabs, KPI strip, Load strip, or topbar month on this page.
- Team-debt card label: **усі місяці** (range from `teamDebt.months`), never the active desk month alone.
- APIs: `GET /api/owner/finance/summary`, `POST .../sync|match|settings|webhook`.

---

## Out of scope here

- Person profile / bank / FOP profile edits → **Employees** (`system/EMPLOYEES.md`, Team person card)
- Task hours / assignees → **Work**
- Client bill rates / money terms → **Client**
