# Front · Owner Finance (Фінанси)

Owner-only Cabinet page. Do not show to manager/crew. Server returns 403 without owner session — never rely on `hidden` alone.

## Visibility

- Nav `#navCabOwnerFinance` (desktop Cabinet) and phone bar **Фінанси** only when `canOwnerFinance()` (DL owner — never manager/crew).
- Phone bar: `renderPhoneBar` pushes `{ view: "ownerFinance" }`; `#phoneBar` handler must call `openOwnerFinance()` — a bare tab with no handler is forbidden.
- View id: `ownerFinance`.

## APIs (owner session cookie)

- `GET /api/owner/finance/summary?month=`
- `POST /api/owner/finance/sync` (long timeout)
- `POST /api/owner/finance/match` `{ txnId, invoiceId }`
- `POST /api/owner/finance/settings` `{ taxReservePct }`

## Do not

- Put `MONOBANK_TOKEN` in front code or localStorage.
- Change Money · Payouts Paid logic from this page.
- Call owner finance APIs from non-owner seats.
