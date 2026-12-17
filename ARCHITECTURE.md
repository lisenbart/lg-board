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
| **Employees** | `system.employees` | `auth_io` (PIN), people[], `fop_io.profile`, rates | людина: роль, банк, FOP-профіль, ставка; SoT read = `roster(db)` | акти/інвойси (це Finance) |
| **Work** | `system.work` | `direction_io`, `playables_io`, tasks[] | картки, статуси, who, години; SoT read = `month_tasks` / `task_card` / `work_contract`; Playables SFX = `system/WORK.md` | умови клієнта, payroll totals |
| **Finance** | `system.finance` | `finance_io`, `fop_io` acts, `playtika_bank` | snapshot, client-in, studio cost, payouts, invoices, FOP acts | редагування профілю людини |

Контракти для desk:
- Finance: **`system.finance.picture(db, month)`** → `/api/finance/snapshot` (калькулятор)
- Ставка картки: **`client.rate_of(client_id, direction)`** — у кожного клієнта свої умови. SuperPlay / Playtika / Slotomania — просто записи в Client, жоден не «основа модуля».
- `direction_io.client_rate` — лише legacy meta-кнопки стола для клієнта SuperPlay (не глобальний default).
- Увесь SYSTEM зріз: **`GET /api/system/registry`** → clients + employees + work cards + `work.contract`
- Work статуси / SFX: **`system/WORK.md`**. Front prompt (Pipeline): **`.cursor/prompts/front-work-pipeline.md`**.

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
3. ~~SoT + Finance `picture` + per-client rates + Work status maps + paid flags у Finance + dead helpers~~.
4. Аудит: `python3 tools/audit_backend_system.py` (+ canary). Інфра-адаптери (`excel_io`, Drive, session `auth_io`) лишаються під капотом — це не доменні модулі.
5. Playtika bank: Ordered = квота (робота стартує), Paid = сплачені години. Квоти, інвойси, оплати, $ — **лише DL**. LP/клієнт лише бачать години.
6. Crew: один запис на клієнта · напрямок (`meta.crews`, лід + виконавці). Редагують LP і DL. Ставки, PIN, ФОП лишаються в Team (DL). Поки Crew не збережений — старі `leadTeam` / `leadScopes`. Після збереження TL бачить лише свої борди. На картці таску новий assignee / help / AD·DEV·MD — лише з members цього борду; хто вже на картці, але знятий з Crew, у селекті `disabled`.
7. Фронт: нарізка зон — **після повного бекенду**, за інструкцією власника (`CLIENTS` → registry).

## 6. Structure lock (перед дизайном)

Порядок: бек SoT → одна фронт-поверхня → cold UI тест → наступна поверхня. Canary only.

| Поверхня | Статус | Замок |
|----------|--------|-------|
| SYSTEM audit (`tools/audit_backend_system.py`) | locked | portal seats 1×builtin, Finance picture, rates |
| Login / session gate | locked | cold UI: Studio seats + `/superplay\|playtika\|slotomania` (`tools/test_login_gate.py`) |
| Sidebar Pipeline | locked | Pipeline = clients×dirs; Cabinet = Money/Hours/Settings (DL) / Settings (LP); performers = Pipeline only |
| Cabinet Money | locked | DL-only Month/Payouts; Finance snapshot SoT; no Overview tab; NBU/Tax edit without remount; hourly Paid ≠ fixed DM Paid (`system/FINANCE.md`, `tools/test_money_structure.py`, `tools/test_employee_paid_modes.py`) |
| Hours (+ Playtika bank) | locked | reconciliation list; DL bank edit; no Money tabs (`tools/test_hours_structure.py`) |
| Settings Team / Crew | locked | DL Clients/Team/Crew; LP Crew only; Team=people SoT (`tools/test_settings_structure.py`) |
| Employees · person card FOP | locked | Pay+FOP pack like Yulia; `SEED_PROFILES` + `FOP_CARD_APPLY`; live = GitHub `studio` (`system/EMPLOYEES.md`, `tools/test_fop_person_card.py`, `.cursor/prompts/front-employees-person-card.md`) |
| Pipeline sheet + status pop | locked | Work board; status pill → pop only (`tools/test_pipeline_structure.py`) |
| Client doors | locked | Hours contract per clientId; no Money/Settings (`tools/test_client_doors_structure.py`) |

Дизайн (візуал) — лише коли всі рядки **locked**.  
Design SoT: `design/DESIGN.md` + `design/system/` (Claude Design pack). Sew onto canary surface-by-surface.
