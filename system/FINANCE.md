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

## FOP contractors (seed)

Enabled FOP people live in `fop_io.SEED_PROFILES` (Employees SoT via `ensure_profiles`). Docs:

- Act template: `data/finance/templates/act_fop.docx`
- Contract template: `data/finance/templates/contract_fop.docx` (same skeleton as Yulia; executor block replaced per pack)
- Drive: `driveFolderId` (root) · `agreementFolderId` · `actsFolderId`

LP Anastasiia (`manager`): contract `16/12/26`, work title **Продюсування інтерактивних рекламних анімацій** (editable).

## Out of scope here

- Person profile / bank / FOP profile edits → **Employees**
- Task hours / assignees → **Work**
- Client bill rates / money terms → **Client**
