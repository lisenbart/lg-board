# Канарейка конструктора

Окремий стіл «як живий», але **не** VPS і **не** `studio`.

| | Живий борд | Дзеркало | Канарейка |
| --- | --- | --- | --- |
| Прапор | — | `LG_BOARD_MIRROR=1` | `LG_BOARD_CANARY=1` |
| Записи через конструктор | `LG_BOARD_CONSTRUCTOR_WRITES=1` у `lg-board.service` | завжди | завжди |
| Порт локально | 43141 | 43151 | **43161** |
| База | `data/db.json` / VPS | `data/mirror-desk/` | `data/canary-desk/` |
| Drive | live | read-only | read-only |

## Lab shell (словник Client · Pipeline · Studio)

Окремий spike без `db.json`: відкрий **`/lab`** на цьому ж процесі
(`http://127.0.0.1:43161/lab`). Дані лише в браузері. Див. `public/lab/README.md`.

## Навіщо

Перевірити thin-transfer: create / update / comment / cabinet save ходять через
`constructor_io.sync_task`, поки команда ще працює на старому живому столі.

## Локально

```bash
# опційно освіжити з копії живої бази
python3 tools/refresh_test_desk.py --from data/live-db.json
bash deploy/canary/run-local.sh
```

Відкрити `http://127.0.0.1:43161/` — звичайний логін Studio (не Mirror door).
`GET /api/version` має `"canary": true`, `"constructorWrites": true`.
`phoneBoard` на живому studio вимкнений (повна ширина `phone-queue`); на canary
увімкнути альтернативні картки: `LG_BOARD_PHONE_BOARD=1`.

### Телефон через Cloudflare tunnel

1. `bash deploy/canary/run-local.sh` → `http://127.0.0.1:43161/`
2. В іншому терміналі:

```bash
cloudflared tunnel --url http://127.0.0.1:43161
```

3. На телефоні відкривай **корінь** надрукованого `https://….trycloudflare.com`
   (не `/Team`). Після `git pull` на Mac перезапусти canary + tunnel і зроби
   hard refresh у Safari (тримай Reload).

Тунельний хост вважається studio-host: борд не повинен показувати
«Open https://board.lisenbart.games» — якщо таке знову з’явилось, на Mac лежить
старий `app.js` (без pull / без рестарту).

Сценарії (той самий стіл, PIN з `data/secrets/pins.json`):

```bash
python3 tools/run_canary_scenarios.py
```

## Що це НЕ робить

- Не деплоїть на `board.lisenbart.games` сама по собі
- Не ставить прапорець у systemd `lg-board`
- На живому VPS thin-transfer вмикає `deploy/lg-board.service`
  (`LG_BOARD_CONSTRUCTOR_WRITES=1`); `update.sh` ставить юніт на кожному деплої.
  Див. `deploy/mirror/README.md`.
