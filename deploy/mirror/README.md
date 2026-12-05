# Дзеркало конструктора

Трек: **Кабінет → Замовлення → Місця → Конвеєр → Поля → Оновлення**.
Гілка: `cursor/cabinet-constructor-9612`.

## Мета для команди

Кінцева точка — **той самий живий борд**, на якому всі працюють зараз
(`https://board.lisenbart.games`): ті самі екрани, статуси, люди, фінанси, Drive.
Міняємо **конструкцію під ним** (як розкладені кабінет / картка / місце / конвеєр / поля / оновлення),
а не змушуємо людей переходити на інший сайт.

Сторінка `/constructor/` і published `cabinet-board` — **лабораторія** для нас:
перевірити модель і чернетки. Це не робоче місце команди.

План переносу:
1. Зібрати й перевірити модель на цій гілці (готово для читання + roundtrip на картку).
2. Підняти **дзеркало** з **тим самим UI**, що й живий борд (`/` — не лабораторія).
3. Тонкими кроками ганяти `sync_task` / записи через конструктор лише на дзеркалі.
   `_constructor_sync_task` викликає `constructor_io.sync_task` перед `save_db`
   на create / update / comment / move-month / parse-email / export-monday /
   excel import / people delete. Кабінети йдуть через `constructor_io.save_cabinet`
   / `archive_cabinet` + `_constructor_sync_cabinet` (ресник ордерів після зміни ліній).
   На дзеркалі це завжди увімкнено. На живому столі — лише з
   `LG_BOARD_CONSTRUCTOR_WRITES=1` (канарейка тонкого переносу; за замовчуванням вимкнено).
4. **Канарейка** (окремий стіл, не VPS): `bash deploy/canary/run-local.sh` → порт **43161**,
   база `data/canary-desk/`. Див. `deploy/canary/README.md`. Сценарії:
   `python3 tools/run_canary_scenarios.py` (Playtika Who·hours, MGX help, Playables
   seats, excel→sync). Канарейка зелена на цій лінії.
5. Гілка `cursor/cabinet-constructor-9612` і `main` зведені для дзеркала / published
   mirror. Обережний go-live на `studio`: спочатку **лише код** (fast-forward з `main`),
   без `LG_BOARD_CONSTRUCTOR_WRITES` у юніті `lg-board` — thin-transfer на живому лишається
   вимкненим. Прапорець у systemd — окремий другий крок після спокійного дня на новій
   збірці. Локальне дзеркало: `python3 tools/run_mirror_scenarios.py`.

### Обережний go-live (studio)

1. `studio` fast-forward до `main` (thin-transfer у коді є, але `constructor_writes()` на
   живому = false, доки немає `LG_BOARD_CONSTRUCTOR_WRITES=1`).
2. Auto-deploy підхоплює `studio` → VPS `~/lg-board` (webhook / `ssh board-update`).
3. Перевірити `GET /api/version` на живому: **немає** `"constructorWrites": true`
   (або явно false). UI/фікси годин уже з нової лінії.
4. Лише після спокійної зміни: додати в `lg-board.service`
   `Environment=LG_BOARD_CONSTRUCTOR_WRITES=1` і `daemon-reload` + restart **лише**
   `lg-board` — не чіпати mirror unit.

Освіжити тестовий стіл з живої бази (призначення як на проді).

Джерело правди для бекапу: Drive-тека BOARD
`https://drive.google.com/drive/folders/1Q1fk_VIHCB4kP8fTvog5sKNcVHht9vfY`
(файл `db.json`, або свіжий `db-….json`). Або з VPS:

```bash
scp board:~/lg-board/data/db.json data/live-db.json
python3 tools/refresh_test_desk.py --from data/live-db.json
bash deploy/mirror/run-local.sh
```

Локально (той самий UI, копія seed / останній refresh, Drive read-only):

```bash
bash deploy/mirror/run-local.sh
```

Відкрити `http://127.0.0.1:43151/` — це звичайний борд, не `/constructor/`.
На екрані входу є **Mirror desk** (лише коли `/api/version` каже `"mirror": true`) — відкриває стіл без PIN.
База: `data/mirror-desk/db.json` (gitignored). Живий `data/db.json` не чіпається.
На VPS: `bash deploy/mirror/install.sh` у дереві `~/lg-board-mirror`.

Живий борд лишається як є: `~/lg-board`, гілка `studio`, порт **43141**.
Пуш у цю гілку **не** деплоїться. `deploy/update.sh` і далі робить `git reset --hard origin/studio` лише в `~/lg-board`.

## Що вже є в моделі

Зібрано ланцюг: Кабінет, Замовлення, Місця, Конвеєр, Поля й Оновлення.
`id` замовлення = `id` картки на живому столі. Проєкція лише читає `db.json`.
Картка ↔ order ↔ task: години, термін, хто сидить, activity можна знову записати
в поля картки без зміни інших ключів (див. `apply_order_to_task`).
Лабораторія `/constructor/` показує зразок і чернетки; вона навмисно спрощена
і **не** замінює статуси / фінанси / Drive живого стола.

## Де дзеркало живе

| | Живий борд | Дзеркало |
| --- | --- | --- |
| Каталог | `~/lg-board` | `~/lg-board-mirror` |
| Гілка | `studio` | `cursor/cabinet-constructor-9612` |
| Порт | `0.0.0.0:43141` | `127.0.0.1:43151` |
| База | `~/lg-board/data/db.json` | копія `~/lg-board-mirror/data/db.json` |
| Процес | `lg-board` | `lg-board-mirror` |
| Drive | читання і запис | лише читання |

Окремий шлях `/lab/` на тому ж хості не ставимо. Дошка просить `/assets/...` від кореня сайту, тож префікс віддав би статику живого борду. Дзеркало — другий процес. З Mac його відкривають тунелем:

```bash
ssh -L 43151:127.0.0.1:43151 board
```

Потім у браузері: `http://127.0.0.1:43151`.

Окремий vhost (свій `server_name`, свій `location /` на порт 43151) можна додати пізніше. Зразок лежить у `nginx-lab.conf`. `deploy/update.sh` і `deploy/https.sh` його не копіюють.

## База — копія, не той самий файл

`deploy/mirror/install.sh` на VPS:

- відмовляється, якщо каталог дзеркала збігається з `~/lg-board`;
- клонує цю гілку в `~/lg-board-mirror`;
- копіює `data/db.json` лише в бік дзеркала (`--refresh` перезаписує копію з живого);
- копіює `data/secrets/` і xlsx, якщо в дзеркалі їх ще немає, щоб логін і місячні файли відкривались локально;
- ставить копії `meta.mode = mirror` і `meta.driveMode = read`;
- піднімає лише `lg-board-mirror`. `systemctl` живого `lg-board` скрипт не чіпає.

`LG_BOARD_MIRROR=1` у живому дереві `~/lg-board` процес не стартує. Порт 43141 дзеркало теж не візьме.

## Drive

Сервісний акаунт на дзеркалі лишається, щоб **читати** теки й брифи. Запис (папка, док, upload, trash, push xlsx, backup `db.json` на Drive) падає з `mirror is Drive read-only` до сокета.

Тестові теки — наступний шар, разом із Місцями. Поки запис вимкнений, Create task на дзеркалі не створює папок ні в живих, ні в тестових теках. Кліки лишаються в копії `db.json`.

## API цієї скибки

Студійний логін. Клієнтський PIN отримує 403. Записів немає.

```bash
curl -s -b "lg=…" 'http://127.0.0.1:43151/api/constructor'
curl -s -b "lg=…" 'http://127.0.0.1:43151/api/constructor?cabinet=slotomania&month=2026-10'
curl -s 'http://127.0.0.1:43151/api/version'
```

`/api/version` на дзеркалі має `"mirror": true`. На живому порту цього ключа немає.

Дошка, яку можна відкрити й натискати: `/constructor/`. Без PIN вона показує зразок із `seed.json` (сторінка `public/constructor/`). Клік по картці відкриває її, запису в базу немає. Живий борд з логіном на тій самій сторінці читає `GET /api/constructor`.

Локально, без VPS:

```bash
python3 tools/test_constructor.py
```

## Сценарії прогону на дзеркалі

1. **Процес.** `GET /api/version` на `:43151` містить `"mirror": true`. Той самий шлях на `:43141` цього ключа не має. `systemctl is-active lg-board` лишається `active`.
2. **Жива база нерухома.** Сума `sha256sum ~/lg-board/data/db.json` до кліків на дзеркалі і після них однакова. Міняється лише `~/lg-board-mirror/data/db.json`.
3. **Кабінети.** `GET /api/constructor` без фільтра дає `superplay`, `playtika`, `slotomania` і кастомні кабінети з копії. У JSON немає `pin`.
4. **Замовлення Slotomania.** `?cabinet=slotomania&month=2026-10` повертає картки цього клієнта. `id` збігається з `taskId` і з карткою на дошці. Картки SuperPlay у списку немає.
5. **Місяць.** Той самий кабінет з місяцем, де карток немає, дає `orders: []`. Картка іншого місяця не потрапляє у фільтр.
6. **Невідомий кабінет.** `?cabinet=no-such` → 404 `unknown cabinet`. Список не підміняється на SuperPlay.
7. **Порожній clientId.** Картка без клієнта лишається замовленням SuperPlay — як зараз на дошці. Ця скибка це не лікує.
8. **Лише читання моделі.** Повторний GET не змінює `studioStatus`, кількість карток і `rev` копії. `reserved` порожній. `built` містить `cabinet`, `order`, `place`, `conveyor`, `field`, `update`.
9. **Drive-запис.** Save / Create task / upload на дзеркалі відповідає відмовою read-only. Файл у живій теці Drive не змінюється. Локальна копія `db.json` може змінитись — це буфер дзеркала.
10. **Свій кабінет.** Новий кабінет, збережений на дзеркалі, з’являється в `GET /api/constructor` там і не з’являється в живому `~/lg-board/data/db.json`.
11. **Рестарт.** `sudo systemctl restart lg-board-mirror` піднімає ту саму копію. `lg-board` не перезапускається цим кроком.
12. **Ізоляція порту.** Дзеркало не слухає 43141. `ss -ltnp | grep 43151` показує `127.0.0.1`.
13. **Місця.** `?cabinet=playtika&month=2026-10` показує полиці `playtika:mgx:SGH` і `playtika:mgx:JPT`, навіть якщо замовлень у тому місяці нуль. У кожного замовлення `placeId` є в `places`. Сума `places[].orders` дорівнює кількості замовлень. `?cabinet=superplay` має окремі полиці `superplay:mgx:DD` і `superplay:playables:DD`.
14. **Поля.** Той самий кабінет має `fields` з ключами `hours`, `deadline`, `who`. У замовлення `values.hours` — години картки, `values.deadline` — дата `YYYY-MM-DD` або порожньо, `values.who` — хто сидить (веде, DEV, MD, ще). У JSON немає `iban`, `rateUsd`, `bankCard`.
15. **Оновлення.** У замовлення `updates` — рядки `activity`, новіші зверху. `id` лишає індекс у вихідному списку (`t-1:0`). Порожній рядок не потрапляє. Довжина `updates` кабінету дорівнює сумі рядків activity його карток.

Поки VPS-копії немає, сценарії 3–8, 13–15 і відмова Drive покриває `python3 tools/test_constructor.py`. Сценарії 1, 2, 9–12 — вже на машині, після `bash deploy/mirror/install.sh`.
