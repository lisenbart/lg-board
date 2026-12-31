# Canary = той самий борд

Окремий процес з **тією ж UI**, що live desk. Не новий продукт і не `/lab`.

| | Живий борд | Дзеркало | Канарейка |
| --- | --- | --- | --- |
| Прапор | — | `LG_BOARD_MIRROR=1` | `LG_BOARD_CANARY=1` |
| UI | desk SPA | desk SPA | **та сама desk SPA** |
| Порт локально | 43141 | 43151 | **43161** |
| База | `data/db.json` / VPS | `data/mirror-desk/` | `data/canary-desk/` |
| Drive | live | read-only | read-only |

## Навіщо

Помацати / ламати / мігрувати **той самий** стіл (Boards, Team, Finance, Hours…), не чіпаючи `board.lisenbart.games`.

## Локально

**PIN на canary за замовчуванням вимкнений (pinless)** — клік по ролі / клієнту
відкриває seat без PIN (`LG_BOARD_PINLESS=1` у `run-local.sh`). Лише для соло-тестів;
live ніколи не pinless. Повернути PIN: `LG_BOARD_PINLESS=0`.

Fallback: canary читає `data/secrets/pins.json` або env `BOARD_PINS_JSON`.
Файл не в git. На свіжій VM `prep_canary_desk.py` сам кладе **canary-local** PIN
(див. `data/secrets/CANARY_PINS.txt`). Краще підставити live PIN з Mac, коли є:

```bash
mkdir -p data/secrets
cp ~/lg-board/data/secrets/pins.json data/secrets/pins.json
chmod 600 data/secrets/pins.json
```

```bash
# опційно: свіжа копія живої бази
python3 tools/prep_canary_desk.py --from data/live-db.json
# або без --from: live-db → mirror-desk → seed (що є)
bash deploy/canary/run-local.sh
```

Відкрити **`http://127.0.0.1:43161/`** — Studio / Client без PIN (pinless).
`GET /api/version` → `"canary": true`, `"pinless": true`.

Сценарії (PIN з `data/secrets/pins.json`):

```bash
python3 tools/run_canary_scenarios.py
```

### Телефон через Cloudflare tunnel

1. `bash deploy/canary/run-local.sh`
2. `cloudflared tunnel --url http://127.0.0.1:43161`
3. На телефоні — корінь тунелю, hard refresh після pull.

## Що це НЕ робить

- Не деплоїть на live
- Не змінює `data/db.json` live-дерева
- Не є окремим «lab shell» з іншою структурою

## VPS canary, beside live

This section is the install package only. It does not change the live desk.

| | Live | VPS canary |
| --- | --- | --- |
| Tree | `~/lg-board`, GitHub `lisenbart/lg-board` `studio` | `~/lg-board-canary`, `cursor/board-redesign-6126` |
| Process | `lg-board`, `127.0.0.1:43141` | `lg-board-canary`, `127.0.0.1:43191` |
| UI | `public/` | `public-v2` |
| Login | PIN | PIN (`LG_BOARD_PINLESS=0`) |
| Database | `~/lg-board/data/db.json` | snapshot `~/lg-board-canary/data/canary-desk-v2/db.json` |
| Drive | read and write | read-only |

`cursor/board-redesign-6126` is on Origin. The VPS live clone is GitHub `lisenbart/lg-board`, and that GitHub repo is not given this branch by the install script. Do not push the branch to GitHub as part of this install. Bring it over with a bundle from a checkout that already has it, then clone that bundle into `~/lg-board-canary`. `deploy/canary/install.sh` refuses to install if the canary path resolves to `~/lg-board`, or if `cursor/board-redesign-6126` is missing.

The script copies live `data/db.json` into the canary snapshot and marks `meta.canarySnapshot`. On the first install and on `--refresh`, it also copies the live VPS workbooks, calculators, and Drive index files over the tracked repo copies, both in `~/lg-board-canary/data/` and in `~/lg-board-canary/data/canary-desk-v2/`. `SUPERPLAY_Playable_Calculator.xlsx` is copied when the live file exists. Live files are only read. It copies live `pins.json` only when the canary does not already have pins, and it does not print PIN values. It starts only `lg-board-canary`. It does not restart `lg-board`, does not write live `data/db.json`, and does not install nginx.

Later, after the process answers on `127.0.0.1:43191`, a separate vhost can use `deploy/canary/nginx-canary.conf` with `server_name canary.board.lisenbart.games`. Do not add that proxy as a path on `board.lisenbart.games`. HTTPS and the DNS A record to `15.235.127.163` stay a later step.

The local canary on this development machine stays on `127.0.0.1:43191`. Do not run the VPS install script there.
