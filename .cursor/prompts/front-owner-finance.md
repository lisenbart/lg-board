# Front · Owner Finance (Фінанси)

**LOCKED** with `system/FINANCE.md` + `tools/test_owner_finance.py` (2026-12-17). Visual polish only unless he unlocks logic.

Owner-only Cabinet / Studio page. Do not show to manager/crew. Server returns 403 without owner session — never rely on `hidden` alone.

## Visibility

- Nav `#navCabOwnerFinance` (desktop Cabinet / Studio) and phone bar **Фінанси** only when `canOwnerFinance()` (DL owner — never manager/crew).
- Phone bar: `renderPhoneBar` pushes `{ view: "ownerFinance" }`; `#phoneBar` handler must call `openOwnerFinance()` — a bare tab with no handler is forbidden.
- View id: `ownerFinance`.
- Studio page chrome only: no Pipeline · Excel · Guide tabs, no KPI strip, no Load strip, no topbar month switch.

## APIs (owner session cookie)

- `GET /api/owner/finance/summary?month=`
- `POST /api/owner/finance/sync` (long timeout)
- `POST /api/owner/finance/match` `{ txnId, invoiceId }`
- `POST /api/owner/finance/settings` `{ taxReservePct }`

## Team debt UI

- Card **Борг команді** shows the all-months total (`teamDebt.scope === "all"`). Subtitle: `усі місяці` + optional `months[0] → months[last]`. Do not label debt with the desk month alone.

## Do not

- Put `MONOBANK_TOKEN` in front code or localStorage.
- Change Money · Payouts Paid logic from this page.
- Call owner finance APIs from non-owner seats.
- Scope owner team debt to the active desk month.
