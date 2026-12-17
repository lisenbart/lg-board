#!/usr/bin/env python3
"""Money FX prefers Monobank public currency over manual meta / bank.gov."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import finance_io


def check(cond: bool, msg: str) -> None:
    if not cond:
        raise AssertionError(msg)
    print("ok:", msg)


def main() -> None:
    finance_io._NBU_CACHE.clear()

    # monobank_io itself: sell-USD path uses rateBuy, not rateSell
    import monobank_io as mono

    mono._fx_cache = {"at": 0.0, "usdUah": None, "raw": None, "side": None}
    mono._request = lambda *a, **k: [  # type: ignore
        {"currencyCodeA": 840, "currencyCodeB": 980, "rateBuy": 41.1, "rateSell": 42.9}
    ]
    buy = mono.fetch_usd_uah(force=True)
    check(buy.get("side") == "rateBuy", "monobank_io prefers rateBuy (sell USD)")
    check(abs(float(buy.get("usdUah") or 0) - 41.1) < 1e-9, "rateBuy value 41.1")

    class FakeMono:
        @staticmethod
        def fetch_usd_uah(force: bool = False):
            return {
                "ok": True,
                "usdUah": 42.55,
                "source": "monobank",
                "side": "rateBuy",
                "cached": False,
                "at": "2026-12-17T12:00:00+00:00",
            }

    sys.modules["monobank_io"] = FakeMono()  # type: ignore
    # finance_io imports monobank_io inside fetch_nbu — patch module dict is enough
    import monobank_io as mono_mod

    # Ensure name resolves
    sys.modules["monobank_io"] = FakeMono()  # type: ignore

    out = finance_io.fetch_nbu(force=True)
    check(out.get("source") == "monobank", "fetch_nbu uses monobank")
    check(abs(float(out.get("rate") or 0) - 42.55) < 0.0001, "monobank rate 42.55")

    # Live Mono beats stale manual meta
    pack = finance_io._nbu_from({"meta": {"nbuRate": 30.0}})
    check(pack.get("source") == "monobank", "_nbu_from prefers monobank over meta")
    check(abs(float(pack.get("rate") or 0) - 42.55) < 0.0001, "meta 30 ignored when mono live")

    # Explicit pack still wins
    passed = finance_io._nbu_from({"meta": {"nbuRate": 30.0}}, {"rate": 50.0, "source": "passed"})
    check(abs(float(passed.get("rate") or 0) - 50.0) < 0.0001, "explicit nbu pack wins")

    print({"pass": True})


if __name__ == "__main__":
    main()
