# LG Board — Lisenbart studio desk

Internal studio board. Superplay stays on Monday (`External Weekly`). Designers work here and are never added to Monday.

One portal. The left **Boards** list is grouped by client, not one flat SuperPlay strip:

```
SUPERPLAY
  MGX
  Playables
  Hours      (DL)
  Finance    (DL)

SLOTOMANIA
  Playables
  Hours      (DL)
  Finance    (DL)
```

LP / TL / AD / DEV / MD see the same groups without Hours or Finance. A third client is another group, not a row inside SuperPlay.

On a phone the same PIN opens a **queue**: status chip, name, who, hours. Menu (left) switches SuperPlay / Slotomania and holds Sound / Pings switches and Sign out. Bottom bar is Queue / Notices, plus Hours and Finance for DL. A new notice pings and badges **Notices** while the board tab is open.

To get a lock-screen ping when the board is closed: install **LG Board** (iPhone: Share → Add to Home Screen; Android Chrome: Install app / Add to Home screen), open that icon, then turn **Pings** on and Allow notices. Send a test ping — a popup should appear. Lock the phone and send another to confirm it still works closed (the phone’s own notice sound, not the in-app beep). A Safari or Chrome tab cannot ping when it is closed. The in-tab beep only plays while the board is on screen. Excel, Create task, invoices, and hour splits stay on the computer.

The **Excel** tab is hours only — billed total and hours per person. No quote, no PO, no $. SuperPlay hours files are `SP_MGX_check` / `SP_PLBL_check`. Slotomania’s money file (`SLOTOMANIA_Calculator`) lives on that client’s Finance, not on the Excel tab. SuperPlay invoices stay SuperPlay-only. Slotomania invoice waits for a PO on the card.

To add a client: one record in `client_io.SPECS` (label, directions, lines, rate, money model `month_end` or `quote_po`), the same client in `CLIENTS` in `public/assets/app.js`, login aliases, default PIN, a `client` person, Drive folder ids in `data/drive_roots.json`. Do not fork SuperPlay.

The board is one month at a time. Hours and load follow the selected month — same idea as a tab in `SP_MGX_check.xlsx` / `SP_PLBL_check.xlsx`.

MGX pipeline:

**Ready to Start → WIP → Need Fixing → TL Check → Done → Senior Approval → Closed**

Playables pipeline:

**Ready → Send to LP → Check → Sent → Final art → to DEV → Send to LP → Done → Send → Closed**

AD and DEV paste the link and press **Send to LP** — they do not pick statuses. LP taps the status chip on the row, phone card, or card header for the next step (Done, Need Fixing, to DEV, Closed). Send to the client stays the footer button.

## Access

Source of truth for login and URLs: **[deploy/README.md](deploy/README.md)**. Public studio site: **[site/](site/)** (`lisenbart.games`). Internal desk: **https://board.lisenbart.games**.

```bash
ssh board           # VPS shell
ssh board-update    # deploy the desk
ssh board-status    # live build
```

After a studio push, the agent always puts `ssh board-update` in a copy box. Run that on the Mac to ship the live desk.

Google Drive is always the live disk ([LLC/docs](https://drive.google.com/drive/folders/191q3zTumkNi-2tc9LCB1SG2lZwtu0pVs)). The VPS stays signed in with a service account file at `data/secrets/google_service.json` (share October DD/DX with that account). **Create task** then makes the folder + brief Doc; **Save** on the card writes the brief into the Doc. To update the live desk: `bash deploy/update.sh` on the VPS, then hard-refresh the browser.

Home: **Client** or **Studio**. Seats: Finance, LP, TL, MD, AD, DEV, Client. PINs live only in `data/secrets/pins.json` (gitignored) or the `BOARD_PINS_JSON` deploy secret — never in source. The PIN is a key, not a home desk: you sit the tile you tapped if your PIN ranks high enough. **DL** opens every seat. **LP** opens LP and below (not DL). **TL** opens TL / MD / AD / DEV. The shared team PIN is MD / AD / DEV only — several people on that door still asks who is at the desk. A personal PIN on Team **replaces** the old one: the previous PIN no longer opens that seat, and it does not open other performer desks. Save on a Team row (and on a card) stays dim until there is something to write. One-direction people stay on their board; dual-seat people (LP, DL, Сергій) see **SUPERPLAY** (MGX / Playables) and **SLOTOMANIA** (Playables). Finance and Hours sit under the client for **DL** only. Client Login is the client name, not a person: **SuperPlay** or **Slotomania** with that client’s PIN. Any other name is rejected. Each PIN opens only that client.

Then:

- **Team lead** — MGX: own work plus every designer. Assigns people. On TL Check: **Done** or bounce to **Need Fixing** (MD gets the ping). Can mark **URGENT**. No Monday send, no Finance.
- **Designer** — only their queue, plus a read-only Excel picture of the month. Сергій sits Playables as well as MGX.
- **Art Director / Programmer** — Playables queue only. Hours are agreed in Telegram before the card exists. AD pastes the storyboard and **Send to LP** (status becomes Check). LP sends the board (Sent). Bounce is Need Fixing; approve is Final art. AD **Send to LP** again; only LP taps **to DEV**, then DEV starts HTML. DEV pastes HTML and **Send to LP**. Code-only (no AD) starts DEV at Ready. MD on Playables has hours, not status.
- **Line producer / Finance** — sidebar is **SUPERPLAY** then **SLOTOMANIA**, not one mixed list. **Create task** after the client approved hours. Assign AD and DEV on the new card, hours next to the person. DEV can sit on the card from Ready; they start HTML after LP taps **to DEV**. Playables next step is the status chip (row / phone / card), not a Monday palette on the card. If the performer is away, tap that chip. Send to the client stays the footer button. Bounce after Send is Need Fixing. **DL** opens **Hours** (the client desk + sign-ins) and **Finance** under that client. SuperPlay Finance is SuperPlay money only; Slotomania Finance is Slotomania only. If two people have the same card open, the card says who is on it; Save warns if the card changed while it was open.
- **Client (SuperPlay)** — page is **https://board.lisenbart.games/superplay** (`/hours` still redirects). That URL already is the SuperPlay door: they type the SuperPlay PIN only. The form does not name Slotomania or any other client. MGX and Playable sit in two separate tables: name, **STATUS** (same chips as the pipeline), SHIFTS, HOURS. Tap the MGX or Playable KPI to show only that table (tap again to show both). The live date/time stamp sits beside those chips — there is no separate **projects** total. Fills are a pastel tone ladder — header light, section a step darker, totals darker still, final hours the darkest. A green **Download Excel** under the tables builds a fresh file at click time (no studio people or rates), stamped with the viewer’s local date, time, and city. `DS-P-` / `DD-P-` / `DX-P-` rows stay in the Playable block even if department is missing. No studio queue, no money. **DL** sees a Sign-ins list on the same SuperPlay tab: time (Kyiv), Login field, IP, browser — one row per SuperPlay PIN sign-in.
- **Client (Slotomania)** — page is **https://board.lisenbart.games/slotomania**. Slotomania PIN only. The form does not name SuperPlay. Playable table only: name, STATUS, HOURS. No quotes, no PO, no $40. Studio sees quote hours, PO, and waiting/invoiced chips on the card. Invoice amount is the quoted hours, not the tracker. PO goes on the card when Playtika sends it, then the invoice goes to Accounting@playtika.com.

Studio no longer uses a shared team mailbox. The name on the door is the seat.

Do **not** put this on glowl.direct. Live desk only: **https://board.lisenbart.games**. There is no GitHub Pages demo.

## What the desk does

- **Shift email** — paste the shift list as it arrives (`NAME 0.3 shift`, `NAME- 0.3 SHFT`, or `NAME | 0.3 shifts`). Each new line is the same chain as Create task: card + live Drive folder + empty brief Doc + hours (shift × 9) on the card and in Excel. Names already on the board only get hours updated (and a folder if they still lack one). Monday API is not required.
- **Files on disk.** The portal is the source of truth. **Studio** login seats paint instantly (no wait on `/api/roster`). **Create task**, Shift email, assign, hours, Due, split, Save, **delete**, team edits, Excel save, and Finance snapshot stay on the board lock only for `db.json`; Drive folders, trash, invoices, and xlsx copy run off that lock so opening a card or the Finance tab cannot freeze login. New Excel rows no longer create tasks.
- **Briefs on the card** come from the live Google Docs in `Projects / 10_October / DD|DX` (read-only) where we already had the text. **Task folder** is the studio Drive pack for this card. **Working folder** is the client folder from the brief (`Working folder:` / `pls work here`); the button stays on the card and is disabled when that line is missing. Naming is the four filenames from those Docs, not invented sizes.
- **Client notes** sit under the brief in the same panel — the spec, then the later client thread. LP / DL / TL. Like a message: **Enter** makes a new line; **OK** or **⌘↵ / Ctrl+Enter** sends. Type **@name** (Monday-style) to ping a seated AD / DEV / MD. On Playables, Art / HTML / **Both** tags the note (`Note · Art` / `Note · HTML` / `Note · Art + HTML`); Both bounces to **Need Fixing · Art/HTML** so AD and DEV reopen together. The note wakes the whole seated crew, and `@` also sends a direct `@ Ping`. **Sequence** stays on the card whenever MD is seated (or a sequence link exists), including Closed. Seated crew can write a short `@` note without bouncing status. **Attach** sends images, video, and documents to the task Drive folder at once (preview + progress). Tap a tile to open Drive. **Save** is only the rest of the card (brief, hours). Clients never see notes or files.
- The task card is role-first. Brief text stays on the card; **Open brief** / **Task folder** / **Working folder** open Drive — raw Doc/folder URL fields are not on the default card. **TL** sees assign first. **MD** sees paste-result then Done. **LP** sees hours, **URGENT**, and Send to client. Designer pastes the result link, then sets Done. Done is locked until that link is in the card — the work folder is not used as a stand-in. Assignment lives on the board; there is no Telegram copy step.
- **Hours split** is studio pay only. SuperPlay still sees one SHIFTS / HOURS number. If someone renders because a PC cannot, TL or LP puts 0.5h (or whatever is fair) on the helper. Who stays the owner of Done. Heavy AE cleanup / lost sources is still inside the original hours — that does not add client time.
- **Board scan** — the whole row is tinted by studio status (Ready / WIP / Fix / Done / Appr. / Closed). A matching chip sits on the name. **Send to client** is the LP button on Done rows, not a status chip. **Closed** is the last state: client accepted, hours stay, no more work. The bell still lists unread notices; opening a card marks those read. New kinds go in `notice_io.py` + `public/assets/notices.js`.
- **Send to client** copies `check it please` + the result link for External Weekly. Status becomes Senior Approval. LP can **Mark Closed** from Done without Send, when the client already accepted. Superplay is not on this board, so Send stays until Monday API is connected.
- **Finance** (Dmytro only) — lives under that client in Boards, not as a studio-wide dump of both books.
  - **Client** — this client only. SuperPlay: MGX $35/h, Playable $40/h, DD / DX / DS, **Create SuperPlay invoices**. Slotomania: Playable SL, CLIENT IN = board hours × $40, quote / PO next to that. Playtika invoice is the quote after PO.
  - **SuperPlay pay modes** — Finance → SuperPlay has **Hourly** and **Fixed**. Hourly is hours × rates for everything. Fixed (from **2026-11-15**): only **DM** packs = **$1100** client (crew seats LP **$100** / AD **$120** / DEV **$160** / sound **$15 → Anna** / MD **$15/h** extras). **DS / DD / DX** stay hourly × $40 even in Fixed mode (shown as their own block). Card hours stay untouched. Override with `playableBilling: hourly|fixed` on a DM task when needed.
  - **Studio** — CLIENT IN → STUDIO (TAX) → EMPL → STUDIO for this client. SuperPlay closed for the month does not mix with Slotomania still waiting on PO. Tax % is shared (now 6%). Fixed mode EMPL includes **FOP 6%** on the monthly payout for Bohdan / Yulia / Anastasiia (Anna & Sergey card-only).
  - **Employeers** — SuperPlay Finance is still one table per direction (MGX, then Playables) for the month; Fixed mode shows pack seats + Base / FOP / Pay. Slotomania Finance is **per playable**: name, crew on that card, **Due / Paid / Waiting**. Tick two or more Due playables for a pack (Andrew once for both). **Mark paid** when the money is sent — that is the stamp, not a side spreadsheet. Waiting is hours not yet approved and stays out of Due. LP is $5 × SuperPlay MGX billed hours and $7 × Playables **producer** hours per client. AD / DEV / MOTION $15/h. UAH = USD × NBU.
- **Playables Excel** (the board tab, LP included) is hours + people hours. SuperPlay’s file is `SP_PLBL_check.xlsx` (billed hours in C, LP 1 Анастасія `=SUM` of crew, then ARTD / DEV matching the live sheet). Slotomania’s tab is the same grid on line **SL** / PlayableADs — never quote $, PO, or the calculator. MOTION/Сергій stays on the board, not as an Excel column — inserting him used to shift Anna’s hours. Blue line fill (Google Sheets theme 8) is **WIP** on the board. AD is the first ARTD column with hours; DEV is the DEV column. A row can be DEV-only (Kraken ITR) — billed leftover is studio buffer, not a fake AD on the programmer. MGX stays `SP_MGX_check.xlsx` (shifts × 9). New playables land in the Drive month folder going forward. Playables card has two seats: **AD** and **DEV**. LP/DL pick the person and hours on the same row. Extra people during revisions are splits: **AD → AD**, **DEV → DEV**. Pipeline Time for LP is crew hours; billed hours stay **DL only**. Quote / PO stay on the Slotomania card and on Finance Client.
- **Deadlines** share the Excel `DEADLINE` column (file is the source of truth). Pipeline shows a **Dead Line** cell with the date and a short calendar bar (ok / soon / late). LP edits Dead Line — that writes the xlsx. Closed tasks keep the date, no alarm.
- **URGENT** is a studio flag, not a status and not a date. LP / DL / TL toggle it on the card. The pipeline shows a red **!** on the project name (frozen column) so performers see it while scrolling; it does not replace Dead Line. **Closed** turns the flag off. Portal-only — the Excel sheet stays as it is.
- **Disk is the core.** `data/SP_MGX_check.xlsx` holds hours, deadlines, and assignees. Portal writes (create / assign / hours / Dead Line / delete) go into that sheet and then up to the live Drive file. A new Excel row is enough — no Create task click. Hours in the file still win on Refresh / watch. Invoices and Employeers pay are calculated from that sheet, not from a second set of numbers. Assign / tax / NBU also update `SUPERPLAY_MGX_Calculator.xlsx` for the same month.
- **People identity.** Names can change; role / посада cannot. Seat columns are bound to a stable person id (header comment `lg-id:…`). The visible header is the seat (`LP 1`, `TL 1`, `MD 1`… on MGX; `LP 1`, `ARTD 1`, `DEV 1` on Playables). Rename updates the name on the same column — hours stay. Add a designer or team lead → a new MD/TL column. Remove someone → the column stays empty so neighbouring hours do not shift. The calculator month sheet is rebuilt from the current crew (manager $5 on every hour, then performers).
Not in this slice: live Monday API, client OAuth. Invoices clone the live PE Lisenbart / SuperPlay Ltd Word; the PDF is that same Word, not an HTML rebuild. If NBU is unreachable, type today's USD/UAH rate. Positions are seats — people can change.

## Run locally

Python 3. Needs `openpyxl`. PDF is the cloned Word exported by LibreOffice (`soffice --headless --convert-to pdf`) so the table matches the `.docx`. On a Mac with Microsoft Word, that export is used first.

```bash
pip install -r requirements.txt
python3 server.py
```

Open [http://127.0.0.1:43141](http://127.0.0.1:43141) and sign in as Studio (DL / LP / TL / MD / AD / DEV) or Client (**SuperPlay** / **Slotomania** + that client’s PIN).

Data: `data/db.json` (copied from `data/seed.json` on first start). Live Excel is `data/SP_MGX_check.xlsx`; `ssh board-update` snapshots it under `~/lg-board-backups` before git reset.

Crash tests (Excel ingest, login, roster speed, delete-before-Drive, bad JSON, concurrent `/api/me`):

```bash
python3 tools/test_portal.py
```

## Try it

1. **Dmytro** — Finance → Client (Word invoices) and Employeers (UAH, edit/copy card or IBAN).
2. **Anastasiia** — full pipeline, no Finance tab.
3. **lisenbart.games@gmail.com** → Team lead — assign a designer.
4. Same mailbox → a designer — own queue, Excel is the month picture.
5. Back to Anastasiia: pick Done rows → **Send to client**.
6. **SuperPlay** — `/superplay` for the month. Login `SuperPlay` + that client’s PIN. Switch months with the arrows.
7. **Slotomania** — `/slotomania`. Login `Slotomania` + that client’s PIN. Live October cards: Snakes and Ladders, Battle Ship, Coin Cruiser (all invoiced). Characters Playable is cancelled and stays off the board.
