# Front prompt · Team person card = Employees UI

Use this when changing Team roster, person card Pay/FOP fields, PIN, or bank on the desk.

## Source of truth

- **Backend SYSTEM · Employees** owns the person (`system/employees.py`, `system/EMPLOYEES.md`).
- Front **displays / edits** via `openPersonCard` / `savePersonCard` → `POST /api/people/update`.
- Read `system/EMPLOYEES.md` before adding or removing card fields.
- Finance acts **read** `person.fop`; do not store a second legal/IBAN copy in Money UI state.

## Hard rules

1. **Complete FOP pack** — when onboarding a contractor, the card must get the same field set as Yulia (`artdir2`): legal, short name, EDR + date, ІПН, address, IBAN, bank, MFO, bank EDRPOU, contract no/date, work title, tax note, Drive + agreement + ACTs + Paid folder ids. Drive files without a filled card = incomplete work.
2. **Pay mirrors FOP** — `#pcLegal` / `#pcPhone` / `#pcBank` / `#pcIban` / `#pcTax` / `#pcEmail` fall back to `fop.*` when person Pay fields are empty.
3. **Save every FOP key** shown in the form (`edrpouDate`, `bankEdrpou`, `agreementFolderId`, `phone`, `email` on `fop`, …). Do not drop keys on save.
4. Do not invent rates or tax math in the card — seat rate is stored; Money snapshot stays Finance.
5. **Drive folder ids** (`#pcFopDrive`, `#pcFopAgreement`, `#pcFopActs`, `#pcFopPaid`) must use `pcDriveFolderFieldHtml` — **Copy** (Drive URL) + **Open** (new tab). Never a bare input for these folder ids.

## Helpers

- `openPersonCard`, `savePersonCard`, `closePersonCard`, `personIsFop`
- `pcDriveFolderFieldHtml`, `driveFolderHref`, `bindLinkRows` (person card calls `bindLinkRows(body)`)
- Masked secrets: tax / iban / card / pin via `data-secret-kind` where the desk already uses them

## Out of scope here

Money NBU/Tax remount → `front-finance-money.md`. Pipeline → `front-work-pipeline.md`.
