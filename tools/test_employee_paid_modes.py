#!/usr/bin/env python3
"""Hourly Paid must not flip Fixed DM Paid (Money · Payouts)."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

try:
    import finance_io as _paid  # noqa: E402
    if not hasattr(_paid, "employee_paid_key"):
        raise ImportError("paid helpers live on client_io in this tree")
except Exception:
    import client_io as _paid  # noqa: E402
finance_io = _paid  # noqa: F811 — alias for assertions below


def main() -> int:
    fails: list[str] = []

    def ok(msg: str) -> None:
        print("ok  ", msg)

    def fail(msg: str) -> None:
        fails.append(msg)
        print("FAIL", msg)

    # Keys
    h = finance_io.employee_paid_key("artdir2", "playables", "hourly")
    f = finance_io.employee_paid_key("artdir2", "playables", "fixed")
    if h == f:
        fail("hourly and fixed keys must differ")
    elif h != "hourly:playables:artdir2" or f != "fixed:playables:artdir2":
        fail(f"unexpected keys {h!r} {f!r}")
    else:
        ok("employee_paid_key splits hourly vs fixed")

    db: dict = {"meta": {}}
    # Stamp hourly playables
    n = finance_io.set_employee_paid(
        db, "superplay", "2026-12", "artdir2", True, "playables", mode="hourly"
    )
    if n != 1:
        fail("set hourly paid should change once")
    if not finance_io.is_employee_paid(db, "superplay", "2026-12", "artdir2", "playables", mode="hourly"):
        fail("hourly should read paid")
    if finance_io.is_employee_paid(db, "superplay", "2026-12", "artdir2", "playables", mode="fixed"):
        fail("fixed must stay unpaid when only hourly stamped")
    else:
        ok("hourly stamp does not mark fixed")

    # Stamp fixed independently
    finance_io.set_employee_paid(
        db, "superplay", "2026-12", "artdir2", True, "playables", mode="fixed"
    )
    if not finance_io.is_employee_paid(db, "superplay", "2026-12", "artdir2", "playables", mode="fixed"):
        fail("fixed should read paid")
    if not finance_io.is_employee_paid(db, "superplay", "2026-12", "artdir2", "playables", mode="hourly"):
        fail("hourly should remain paid after fixed stamp")
    else:
        ok("hourly and fixed can both be paid independently")

    # Undo hourly only
    finance_io.set_employee_paid(
        db, "superplay", "2026-12", "artdir2", False, "playables", mode="hourly"
    )
    if finance_io.is_employee_paid(db, "superplay", "2026-12", "artdir2", "playables", mode="hourly"):
        fail("hourly undo failed")
    if not finance_io.is_employee_paid(db, "superplay", "2026-12", "artdir2", "playables", mode="fixed"):
        fail("fixed must survive hourly undo")
    else:
        ok("undo hourly leaves fixed paid")

    # Legacy key counts as hourly only
    db2 = {"meta": {"employeePaid": {"superplay": {"2026-12": {"playables:yulia": "2026-12-01T00:00:00Z"}}}}}
    if not finance_io.is_employee_paid(db2, "superplay", "2026-12", "yulia", "playables", mode="hourly"):
        fail("legacy dir:person should count as hourly")
    if finance_io.is_employee_paid(db2, "superplay", "2026-12", "yulia", "playables", mode="fixed"):
        fail("legacy dir:person must not count as fixed")
    else:
        ok("legacy keys are hourly-only")

    # Writing hourly migrates/drops legacy
    finance_io.set_employee_paid(
        db2, "superplay", "2026-12", "yulia", True, "playables", mode="hourly"
    )
    paid_map = finance_io.employee_paid_map(db2, "superplay", "2026-12")
    if "playables:yulia" in paid_map:
        fail("legacy key should be dropped on new hourly stamp")
    elif "hourly:playables:yulia" not in paid_map:
        fail("new hourly key missing after migrate write")
    else:
        ok("new stamp replaces legacy hourly key")

    # Docs + front contract
    fin_md = (ROOT / "system" / "FINANCE.md").read_text(encoding="utf-8")
    for needle in ("hourly:playables", "fixed:playables", "To pay", "mode"):
        if needle not in fin_md:
            fail(f"system/FINANCE.md missing {needle}")
            break
    else:
        ok("system/FINANCE.md documents Paid modes")

    js = (ROOT / "public" / "assets" / "app.js").read_text(encoding="utf-8")
    for needle, msg in (
        ('data-mode="${escapeHtml(payMode)}"', "Paid button data-mode"),
        ('employeePaidLookup(fin, row.id, "playables", "fixed")', "fixed DM lookup"),
        ('employeePayRow(row, "playables", fin, "hourly")', "hourly playables rows"),
        ("mode: payMode", "API sends mode"),
        ('data-pay-mode="fixed"', "fixed block marker"),
    ):
        if needle not in js:
            fail(f"front: {msg} missing ({needle})")
            break
    else:
        ok("desk separates hourly vs fixed Paid UI")

    prompt = ROOT / ".cursor" / "prompts" / "front-finance-money.md"
    if prompt.is_file() and "mode: \"fixed\"" not in prompt.read_text(encoding="utf-8"):
        fail("front-finance-money.md must mention fixed mode")
    else:
        ok("front finance prompt mentions Paid modes")

    if fails:
        print(f"\n{len(fails)} failure(s)")
        return 1
    print("\nall employee paid mode locks ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
