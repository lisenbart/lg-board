# LG Board — SYSTEM (backend first)

> Один desk на фронті. Спочатку лад у **бекенд-модулях**.  
> Як нарізати зони на фронті — окремо, коли власник скаже.  
> Canary = той самий UI + окрема db. Live / `studio` — лише після «переносимо».

---

## 1. Модель

```
 BACK END = SYSTEM                    FRONT = один desk
 ┌─────────────────────┐              ┌──────────────────────┐
 │ Client              │   транслює   │ Pipeline  (= Work UI)│
 │ Employees           │ ──────────►  │ Studio / Client views│
 │ Work                │              │ (нарізка зон — пізніше)
 │ Finance             │ ◄──────────  │ редагування          │
 └─────────────────────┘              └──────────────────────┘
```

Потік:

1. Люди працюють у Pipeline / Studio (фронт).
2. SYSTEM зберігає (Client · Employees · Work).
3. **Finance** на бекенді рахує з Client + Employees + Work.
4. Фронт лише показує результат.

**Pipeline — не окремий бекенд-модуль.** Це UI поверх **Work**.

Назви модулів (зафіксовано): **Client · Employees · Work · Finance**.

---

## 2. Модулі SYSTEM

Код входу: пакет `system/` (фасади над існуючими `*_io.py`).  
Старі файли лишаються під капотом; новий код і server entry points йдуть через `system.*`.

| Модуль | Фасад | Під капотом | Володіє | Не володіє |
|--------|-------|-------------|---------|------------|
| **Client** | `system.client` | `client_io` | кабінети, умови $ нам, ставки, portal seats; SoT read = `registry(db)` / `spec(id)` (SPECS + `meta.clientCabinets`) | таски, профілі людей, totals |
| **Employees** | `system.employees` | `auth_io` (PIN), people[], `fop_io.profile`, rates | людина: роль, банк, FOP-профіль, ставка | акти/інвойси (це Finance) |
| **Work** | `system.work` | `direction_io`, `playables_io`, tasks[] | картки, статуси, who, години на картці | умови клієнта, payroll totals |
| **Finance** | `system.finance` | `finance_io`, `fop_io` acts, `playtika_bank` | snapshot, client-in, studio cost, payouts, invoices, FOP acts | редагування профілю людини |

Головний контракт Finance для desk: **`system.finance.snapshot(db, month)`** → `/api/finance/snapshot`.

---

## 3. Джерела правди

| Що | Де |
|----|----|
| Місяць / tasks / people / meta | `data/db.json` (canary: `data/canary-desk/db.json`) |
| PIN | `data/secrets/pins.json` |
| Drive folder ids | `data/drive_roots.json` |
| Excel / калькулятори / акти на диску | дзеркала, не SoT |

---

## 4. Правила змін

1. Бекенд-модулі спочатку; фронтові зони — коли власник скаже як різати.
2. Canary (`bash deploy/canary/run-local.sh` → `:43161`). Не пушити в `studio` без команди.
3. Новий клієнт → конфіг Client, не форк SuperPlay.
4. Playtika prepaid і Slotomania quote/PO — exception-режими всередині Client/Finance, не ламати під «як усі».
5. Employees = SoT профілю. Finance лише читає / Copy / Act.

---

## 5. Наступні кроки

1. ~~Зафіксувати модулі + `system/` фасади~~.
2. ~~Finance / FOP / Playtika / Work / Employees / Client helpers → `system.*`~~.
3. ~~Client SoT read: `registry(db)` / `spec(id)`; RATE_USD з SPECS; `/api/system/registry`~~.
4. Далі: прибрати дублі всередині `*_io.py`; front `CLIENTS` у `app.js` → читати registry (коли нарізка фронту).
5. Фронт: нарізка зон — **після повного бекенду**, за інструкцією власника.
