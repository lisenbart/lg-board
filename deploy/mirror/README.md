# Дзеркало конструктора

Трек: **Кабінет → Замовлення → Місця → Конвеєр → Поля → Оновлення**.
Гілка: `cursor/cabinet-constructor-9612`.

Живий борд лишається як є: `~/lg-board`, гілка `studio`, порт **43141**, `https://board.lisenbart.games`.
Пуш у цю гілку **не** деплоїться. `deploy/update.sh` і далі робить `git reset --hard origin/studio` лише в `~/lg-board`.

Зараз зібрано: Кабінет, Замовлення і Місця (`constructor_io.py`, `GET /api/constructor`).
Картки в `db.json` не переписуються. `id` замовлення = `id` картки.
Місце — це лінія, яка в картки вже є: `superplay:mgx:DD` і `superplay:playables:DD` — дві полиці.
Порожня лінія з опису кабінету теж видна, з `orders: 0`.
Конвеєр, поля й оновлення в відповіді стоять як `reserved`.

Наступний крок у коді: проєкція **Конвеєра** зі статусів картки (`studioStatus`), теж лише читання.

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
8. **Лише читання моделі.** Повторний GET не змінює `studioStatus`, кількість карток і `rev` копії. `reserved` = `conveyor`, `field`, `update`. `built` містить `cabinet`, `order`, `place`.
9. **Drive-запис.** Save / Create task / upload на дзеркалі відповідає відмовою read-only. Файл у живій теці Drive не змінюється. Локальна копія `db.json` може змінитись — це буфер дзеркала.
10. **Свій кабінет.** Новий кабінет, збережений на дзеркалі, з’являється в `GET /api/constructor` там і не з’являється в живому `~/lg-board/data/db.json`.
11. **Рестарт.** `sudo systemctl restart lg-board-mirror` піднімає ту саму копію. `lg-board` не перезапускається цим кроком.
12. **Ізоляція порту.** Дзеркало не слухає 43141. `ss -ltnp | grep 43151` показує `127.0.0.1`.
13. **Місця.** `?cabinet=playtika&month=2026-10` показує полиці `playtika:mgx:SGH` і `playtika:mgx:JPT`, навіть якщо замовлень у тому місяці нуль. У кожного замовлення `placeId` є в `places`. Сума `places[].orders` дорівнює кількості замовлень. `?cabinet=superplay` має окремі полиці `superplay:mgx:DD` і `superplay:playables:DD`.

Поки VPS-копії немає, сценарії 3–8, 13 і відмова Drive покриває `python3 tools/test_constructor.py`. Сценарії 1, 2, 9–12 — вже на машині, після `bash deploy/mirror/install.sh`.
