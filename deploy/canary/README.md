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
