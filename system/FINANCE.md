# SYSTEM · Finance

Cabinet **Money** on the desk is the **Finance UI**. Snapshot math, payouts, invoices, FOP acts, and FX/tax meta are owned here — the front displays and edits rates without inventing a second calculator.

Facade: `system.finance` (under the hood: `finance_io`, `fop_io`, `playtika_bank`).

Month picture: `system.finance.picture(db, month)` → `GET /api/finance/snapshot`.

---

## FX (Monobank) + Tax rate edit (desk rule — Finance UX)

**USD/UAH SoT = Monobank** public `/bank/currency` via `finance_io.fetch_nbu` → `GET /api/nbu` (same feed as Owner Finance). No token required for FX. Use **`rateBuy`** (you sell USD → UAH for payroll), not `rateSell` (you buy USD). Fallback: `rateCross` → `rateSell` → bank.gov.ua NBU → hardcoded. Manual typing of FX on Money is **forbidden** — `#finNbu` is read-only.

`meta.taxPct` stays a Finance input. Editing Tax must **never remount** the Money page. `meta.nbuRate` may be mirrored from live Mono for Excel writers, but must not override live FX when Monobank/NBU answers.

### Hard rules

1. **FX field** `#finNbu`: `type="text"` **readonly**, label Mono — filled from `/api/nbu` / snapshot `nbu`. No ▴▾, no `saveNbuRate` from typing.
2. **Tax field** `#finTaxPct`: `type="text"` + custom ▴▾ (±0.1). Instant paint on input; debounced `POST /api/meta/update`.
3. **`applyState(state, { render: false, keepFinance: true })`** after a Tax save — must **not** clear `state.finApi` / `finSnapCache`.
4. While Tax is focused **or** a tax save is in flight (`financeRatesBusy()`): live-sync and snapshot callbacks **soft-apply** only (`refreshFinanceFxViews`), never full Money remount.
5. Snapshot / Excel / UAH cells use `_nbu_from` → live Monobank first, not a stale manual `meta.nbuRate`.

### Helpers (desk)

- `finNbuFieldHtml` (readonly Mono), `bindFinRateFields` (Tax only), `saveTaxPct`
- `ensureNbu` → `/api/nbu`; `applyNbuLocal(rate, source)`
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

## Prepaid DM packs

Client paid as for 20 fixed DM packs; people were paid the same advance. The board counts only cards that already exist. The missing packs live on `meta.dmPrepaid` — do not create empty pipeline cards to force the counter to 20.

1. First heal (`ensure_dm_prepaid` on boot, task create/update, deploy) freezes `baselineTaskIds` = fixed DM cards that already exist, `packsTotal` = 5.
2. A later fixed DM card consumes one prepaid pack, oldest first. Covered pack: client-in $0 (already received), LP / AD / DEV / Sound due $0 when that seat still has prepaid packs. MD hourly extras stay due.
3. If a covered card’s seat is a person with no prepaid packs left, that seat stays To pay.
4. Month books keep work cost (`empl`) for delivered packs. Payouts and Owner Finance team debt use `payDueUsd` / `fopDueUsd`.
5. FOP acts stay a separate document flow — prepaid does not lock packs off an act.
6. Deleting a covered card returns that pack to the balance. Do not re-seed after consumption.

---

## FOP acts (money documents)

Finance owns **acts**: draft → sign → pay, DOCX/PDF, Drive upload of the act file, open-pack selection, FX on the act. Draft files go to the person's **ACTs** folder. Marking **Paid** copies the act into that person's **Paid** folder (`person.fop.paidFolderId`).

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
| `programmer1` Богдан | DEV | `21/12/26` | Розробка HTML5 інтерактивної рекламної анімації |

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
