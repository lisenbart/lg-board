# SYSTEM · Employees

People roster, roles, PIN, bank, and **FOP profile** — the source of truth for a person.

Facade: `system.employees` (under the hood: `auth_io`, `fop_io`, `finance_io` bank helpers, `direction_io` crew).

Desk **Team → person card** is the Employees UI. Finance / FOP acts only **read** profile fields; they must not invent a second home for legal name, ІПН, IBAN, or Drive folders.

---

## Person card (SoT fields)

`POST /api/people/update` writes the card. Front: `openPersonCard` / `savePersonCard` in `public/assets/app.js`.

### Studio

| Field | Person key | UI |
| --- | --- | --- |
| Display name | `name` | `#pcName` |
| Role / job | `role` / job switch | `#pcJob` |
| PIN | secrets (`pins.json`) | `#pcPin` |
| Email | `email` | `#pcEmail` (fallback `fop.email`) |

### Pay (mirrored from FOP when empty)

| Field | Person key | UI | FOP mirror |
| --- | --- | --- | --- |
| Legal name | `legalName` | `#pcLegal` | `fop.legalName` |
| Phone | `phone` | `#pcPhone` | `fop.phone` |
| Bank | `bank` | `#pcBank` | `fop.bank` |
| Bank card | `bankCard` | `#pcCard` | — |
| IBAN | `iban` | `#pcIban` | `fop.iban` |
| Tax ID (ІПН) | `taxId` | `#pcTax` | `fop.rnokpp` |

### FOP block (`person.fop`)

Required for an enabled contractor (same shape as Yulia / `artdir2`):

| Key | UI | Notes |
| --- | --- | --- |
| `enabled` | `#pcFopOn` | |
| `seat` | `#pcFopSeat` | `AD` / `DEV` / `LP` |
| `rateUsd` | `#pcFopRate` | seat rate |
| `contractNo` | `#pcFopContract` | e.g. `16/12/26` |
| `contractDate` | `#pcFopContractDate` | ISO date |
| `workTitle` | `#pcFopWork` | act/contract wording |
| `workPhrase` | (seed / docs) | lowercase phrase in contract body |
| `legalName` | `#pcFopLegal` | |
| `shortName` | `#pcFopShort` | |
| `edrpou` | `#pcFopEdrpou` | EDR record id |
| `edrpouDate` | `#pcFopEdrpouDate` | `DD.MM.YYYY` |
| `rnokpp` | from `#pcTax` | ІПН |
| `address` | `#pcFopAddress` | |
| `iban` | `#pcFopIban` | |
| `bank` | `#pcFopBank` | |
| `mfo` | `#pcFopMfo` | |
| `bankEdrpou` | `#pcFopBankEdrpou` | bank ЄДРПОУ |
| `email` / `phone` | from Studio / Pay | also stored on `fop` |
| `driveFolderId` | `#pcFopDrive` | person FOP root on Drive · **Copy / Open** |
| `agreementFolderId` | `#pcFopAgreement` | договір folder · **Copy / Open** |
| `actsFolderId` | `#pcFopActs` | акти folder · **Copy / Open** |
| `paidFolderId` | `#pcFopPaid` | Paid folder · **Copy / Open** |

### Drive folder id fields (Copy / Open)

Any person-card field that stores a Google Drive **folder id** (or folder URL) must use the shared link-row actions:

- **Copy** — clipboard gets the Drive folder URL (`https://drive.google.com/drive/folders/…`), not only the bare id.
- **Open** — new tab to that folder (`target="_blank"`).
- Empty id → both actions disabled.
- Helpers: `pcDriveFolderFieldHtml`, `driveFolderHref`, `bindLinkRows` on `data-drive-folder` rows (same pattern as task link rows).

Do not ship a bare `<input>` for these folder ids without Copy/Open — desk and design system both require the actions.
| `taxNote` | `#pcFopTaxNote` | e.g. 3 група 5% без ПДВ |
| `actSeq` | (system) | last act counter — do not hand-edit lightly |

**Onboarding rule:** Drive docs alone are not enough. The person card (Pay + FOP) must be filled in the same pass — or `ensure_profiles` must force-apply a complete seed. A card with only `workTitle` is a bug.

---

## Seed profiles (`fop_io.SEED_PROFILES`)

Known FOP executors are seeded here and merged by `ensure_profiles` / `system.employees.ensure_fop_profiles`:

| Person id | Seat | Status |
| --- | --- | --- |
| `artdir2` (Юля) | AD | Full pack — template reference |
| `manager` (Анастасія) | LP | Full pack — contract `16/12/26`, work **Продюсування інтерактивних рекламних анімацій** |
| `programmer1` (Богдан) | DEV | Full pack — contract `21/12/26`, work **Розробка HTML5 інтерактивної рекламної анімації** |

### Merge behaviour

1. **Missing keys only** for ordinary seeds — never wipe hand edits.
2. **`FOP_CARD_APPLY` stamps** — once per stamp value, force-write the full seed onto `person.fop` and mirror Pay fields (`legalName`, `taxId`, `iban`, `bank`, `email`, `phone`). Bump the stamp string when a new onboarding pack must overwrite a half-empty live card.
3. **`deploy/update.sh`** must call `fop_io.ensure_profiles(db)` and write `data/db.json` when dirty — same as server boot heal.
4. Keep `actSeq` as `max(seed, live)` on force-apply so drafted acts are not renumbered downward.

### Templates & Drive

- Act: `data/finance/templates/act_fop.docx`
- Contract: `data/finance/templates/contract_fop.docx` (Yulia skeleton; executor block replaced per pack)
- Employees Drive: `LLC / employees` `1k7syE3mVA5CT1dpwpsoUzDqqpIYbteMA` · PE `1OjJlZgV6eOicgSRXOIr3QLXUhWUC_ufF`
- Yulia Drive: root `1xeoDI6MH7u3tyPefSAYigqEPYgoX-5LE` · agreement `1Wpt5cqtQYlPVmKW5IwrsxNFvWU2-RvwB` · acts `1s2QXk_bsF4nfM8oy6s0PUqXPJ444Pp8C` · paid `1fRpgt6-sGxPS_BP6OnvT7k2F5Wzn0cYq`
- Anastasiia Drive: root `1PYRZV_3z5fPLqOGvHsgZ0fqYkmmPMEYY` · agreement `1rznMky1Y5s7hod_Ujoy027FgCggLuDlv` · acts `1EAY9AwMlN3v2nVf2kVpLd6zhK67xLaQ4` · paid `1Nwv1RfTlfwYOwFVWlTR7A-88q6_2FlgT`
- Bohdan Drive: root `1GGC-z9tzwep4tcE_ftReFELEzCfH2pM5` · agreement `1HaZo6FG04M3OUjmXDZ2cAQy8Bj9sYTJF` · acts `1Yu3Tk2fSRCvpKLDiVRPmZ0WWV1fTtVXK` · paid `19A_dkGwuJah_3ap2gjad3l36ifATfXc5`
- Draft acts upload to **ACTs**. When Finance marks the act **Paid**, the board copies the file into that person's **Paid** folder.

---

## Live deploy (do not lose on migrate)

The production desk (`board.lisenbart.games`) pulls **GitHub `lisenbart/lg-board` branch `studio`**.

- FOP seed / person-card / `ensure_profiles` / `update.sh` changes that should hit live **must be pushed to GitHub `studio`**.
- Cursor Origin / canary alone does **not** fill the live person card.
- After deploy: hard-refresh; card should show the same density as Yulia’s.

---

## Out of scope here

- FOP **act** build / status / PDF / Drive upload → **Finance** (`system/FINANCE.md`)
- Task hours / assignees → **Work**
- Client bill rates → **Client**
- Money NBU/Tax remount rules → **Finance**
