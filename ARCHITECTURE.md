# LG Board — архітектура (як є → системність)

> **Це карта поточного борду**, не новий продукт і не greenfield UI.
> Мета: укласти те, що вже є, у блоки як у Monday (workspace / board / item / people / automations), щоб далі підлаштовувати клієнтів конфігом, а не форком.
>
> Cursor: не вигадуй паралельний desk. Зміни лише з власником. Canary = той самий UI.

---

## 1. Два генеральні модулі (ментальна модель власника)

```
 CLIENT                         STUDIO
 умови · портал · $ in          Team · Accounting · (частка DL)
        \                         /
         \______ PIPELINE ______/
              задачі · статуси · who · години на картці
```

- **Client** — зовнішнє: кабінет клієнта, умови оплати нам, тонкий портал годин/статусів.
- **Pipeline** — між ними: дошки напрямів, картки, статуси, призначення, notes.
- **Studio** — внутрішнє: люди (Team), виплати/акти, інвойси/PO/bank, маржа DL.

Пояснювальні слова Accounting / Employees / DL — **шари всередині Studio**, не окремі топ-продукти.

Аналог Monday (орієнтир, не клон):

| Monday | У нас зараз |
|--------|-------------|
| Workspace | Client / Cabinet |
| Board | Дошка клієнт × напрям (MGX / Playables) |
| Item | Task (картка) |
| Columns / status | Статуси + who + години + money chips |
| Users / teams | Team (`people[]`, PIN, ролі) |
| Automations / notifs | `notice_io` + push + переходи статусів |
| Dashboards | Hours / Finance views (DL) |

---

## 2. Модулі поточного desk (інвентар)

### A. Client (кабінет)

| Що в UI зараз | Дані / код |
|---------------|------------|
| Sidebar група клієнта | `client_io.SPECS` + `meta.clientCabinets` + `CLIENTS` у `app.js` |
| Studio · Clients | CRUD кабінетів, money model, rates, login/PIN |
| `/superplay` `/playtika` `/slotomania` | Client portal — години/статуси без ставок студії |
| Умови $ нам | `SPECS.rates` / `money` (`month_end`, `prepaid_hours`, `quote_po`) + Fixed DM як виняток Playables |

**Системність (ціль без нового UI):** один реєстр клієнтів у даних; front лише читає. Імена клієнтів і ставки — у конфігу, поступово геть з `if client == …`.

### B. Pipeline (робота)

| Що в UI зараз | Дані / код |
|---------------|------------|
| Boards MGX / Playables | `tasks[]`, `direction_io` статуси |
| Картка: brief, Drive, notes/@, who, години | поля на `task` (+ help hours) |
| Create task / Shift email / Send | `server.py` + Drive packs |
| Queue (phone) | той самий `view=board`, інший chrome |
| Notices / For you / Pings | `notice_io`, `push_io` |

**Системність:** Board = клієнт×напрям×workflow; Item = task; години на item лишаються, поки окремо не винесемо assignments **міграцією**, не окремим lab.

### C. Studio · Team (люди)

| Що в UI зараз | Дані / код |
|---------------|------------|
| Studio · Team | roster, Person card |
| PIN / роль / банк / FOP | `people[]` + `data/secrets/pins.json`; FOP у `people.fop` |
| Ставки людині | `rateUsd`, `rates{mgx,playables}`, `fop.rateUsd` |

**SoT профілю = Team.** Finance лише читає / Copy / Act.

### D. Studio · Accounting (гроші)

| Шар | Де в UI | Дані |
|-----|---------|------|
| Client money (нам) | Під клієнтом → **Finance** → вкладки Client (+ Playtika bank, SL quote/PO) і Studio (cost/ledger) | `finance_io.snapshot`, invoices, `playtikaBank` |
| Payouts людям | **Studio · Payouts** (sidebar + studio tabs); перемикач клієнта на сторінці | `employeePaid`, `crewPaid*`, FOP acts `fop_io` |

**Системність:**  
- під клієнтом — лише **client money** (і studio cost цього кабінету);  
- **payouts / FOP acts** — студійний шар, не вкладка всередині Finance клієнта;  
- профіль людини не живе у Finance (SoT = Team).

### E. Інфраструктура (не топ-модулі)

Login doors · Desk hop · Excel tab (дзеркало файлу) · Guides · Constructor lab (`/constructor`, лише експеримент) · Deploy webhook · Drive backup.

---

## 3. Джерела правди

| Що | Де |
|----|----|
| Стан місяця / tasks / people / meta | `data/db.json` (canary: `data/canary-desk/db.json`) |
| PIN | `data/secrets/pins.json` |
| Drive folder ids | `data/drive_roots.json` |
| Excel / калькулятори / акти | диск + Drive = **дзеркала**, не SoT |

---

## 4. Правила змін

1. Canary (`bash deploy/canary/run-local.sh` → `:43161`) = **той самий борд**, своя db. Live / `studio` — лише коли власник сказав.
2. Не створювати паралельний UI «нової структури». Словник Client / Pipeline / Studio — для голови й рефактору **існуючих** екранів.
3. Новий клієнт у ідеалі = конфіг кабінету (умови + дошки), не копіпаста SuperPlay.
4. Playtika prepaid і Slotomania quote/PO — явні exception-режими всередині Client money, не ламати під «як усі».
5. Документ Клода ARCHITECTURE v3 — **чернетка цілі**; цей файл — **карта правди**. Розбіжність → питати власника.

---

## 5. Наступні кроки впорядкування (без greenfield)

1. ~~Зафіксувати словник~~ · ~~розрізати Finance vs Studio · Payouts~~ (у desk SPA; перевірка лише на canary).
2. Працювати далі на **canary**; на live / `studio` — лише коли власник сказав.
3. Звести реєстр клієнтів (SPECS/CLIENTS/cabinets) → один SoT.
4. Прибрати мертве (legacy flags, дублі словників статусів).
5. Глибші міграції схеми (`assignments` тощо) — лише якщо власник скаже «роби».
