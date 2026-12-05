# Канарейка конструктора

Окремий стіл «як живий», але **не** VPS і **не** `studio`.

| | Живий борд | Дзеркало | Канарейка |
| --- | --- | --- | --- |
| Прапор | — | `LG_BOARD_MIRROR=1` | `LG_BOARD_CANARY=1` |
| Записи через конструктор | вимкнено (або ручний `LG_BOARD_CONSTRUCTOR_WRITES=1` на VPS) | завжди | завжди |
| Порт локально | 43141 | 43151 | **43161** |
| База | `data/db.json` / VPS | `data/mirror-desk/` | `data/canary-desk/` |
| Drive | live | read-only | read-only |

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
`GET /api/version` має `"canary": true` і `"constructorWrites": true`.

Сценарії (той самий стіл, PIN з `data/secrets/pins.json`):

```bash
python3 tools/run_canary_scenarios.py
```

## Що це НЕ робить

- Не деплоїть на `board.lisenbart.games` сама по собі
- Не ставить прапорець у systemd `lg-board`
- Merge в `studio` може вже бути (код), але **без** `LG_BOARD_CONSTRUCTOR_WRITES`
  thin-transfer на живому не крутиться

Увімкнути записи через конструктор на живому VPS — окремий крок: лише прапорець у
юніті `lg-board` після спокійного дня на новій збірці. Див. `deploy/mirror/README.md`.
