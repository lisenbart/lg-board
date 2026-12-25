#!/usr/bin/env python3
"""Lock Employees · FOP person-card contract (Yulia-shaped packs survive migrate)."""
from __future__ import annotations

import sys
from copy import deepcopy
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import fop_io  # noqa: E402


REQUIRED_FOP_KEYS = (
    "enabled",
    "seat",
    "rateUsd",
    "contractNo",
    "contractDate",
    "workTitle",
    "legalName",
    "shortName",
    "edrpou",
    "edrpouDate",
    "rnokpp",
    "address",
    "iban",
    "bank",
    "mfo",
    "driveFolderId",
    "actsFolderId",
    "paidFolderId",
    "taxNote",
)


def main() -> int:
    fails: list[str] = []

    def ok(msg: str) -> None:
        print("ok  ", msg)

    def fail(msg: str) -> None:
        fails.append(msg)
        print("FAIL", msg)

    # --- SYSTEM docs ---
    employees_md = ROOT / "system" / "EMPLOYEES.md"
    finance_md = ROOT / "system" / "FINANCE.md"
    front_emp = ROOT / ".cursor" / "prompts" / "front-employees-person-card.md"
    front_fin = ROOT / ".cursor" / "prompts" / "front-finance-money.md"

    if not employees_md.is_file():
        fail("system/EMPLOYEES.md missing")
    else:
        text = employees_md.read_text(encoding="utf-8")
        for needle in (
            "FOP_CARD_APPLY",
            "ensure_profiles",
            "agreementFolderId",
            "paidFolderId",
            "1k7syE3mVA5CT1dpwpsoUzDqqpIYbteMA",
            "pcFopBankEdrpou",
            "lisenbart/lg-board",
            "openPersonCard",
        ):
            if needle not in text:
                fail(f"system/EMPLOYEES.md must document {needle}")
                break
        else:
            ok("system/EMPLOYEES.md person-card / FOP contract")

    if not front_emp.is_file():
        fail(".cursor/prompts/front-employees-person-card.md missing")
    elif "Complete FOP pack" not in front_emp.read_text(encoding="utf-8"):
        fail("front-employees-person-card.md must require complete FOP pack")
    else:
        ok("front employees person-card prompt")

    fin_text = finance_md.read_text(encoding="utf-8") if finance_md.is_file() else ""
    if "EMPLOYEES.md" not in fin_text and "Employees" not in fin_text:
        fail("system/FINANCE.md must point FOP profile SoT to Employees")
    else:
        ok("Finance defers FOP profile to Employees")

    if front_fin.is_file() and "EMPLOYEES" not in front_fin.read_text(encoding="utf-8"):
        fail("front-finance-money.md should point person FOP profile to Employees")
    else:
        ok("front finance prompt points profile to Employees")

    # --- Seed packs: Yulia complete; Anastasiia / Bohdan same shape ---
    yulia = fop_io.SEED_PROFILES.get("artdir2") or {}
    ana = fop_io.SEED_PROFILES.get("manager") or {}
    bohdan = fop_io.SEED_PROFILES.get("programmer1") or {}
    missing_y = [k for k in REQUIRED_FOP_KEYS if not yulia.get(k) and yulia.get(k) is not False]
    missing_a = [k for k in REQUIRED_FOP_KEYS if not ana.get(k) and ana.get(k) is not False]
    missing_b = [k for k in REQUIRED_FOP_KEYS if not bohdan.get(k) and bohdan.get(k) is not False]
    if missing_y:
        fail(f"artdir2 seed incomplete: {missing_y}")
    elif not yulia.get("agreementFolderId") or not yulia.get("paidFolderId"):
        fail("Yulia seed missing agreementFolderId / paidFolderId")
    else:
        ok("Yulia SEED_PROFILES complete")
    if missing_a:
        fail(f"manager (Anastasiia) seed incomplete: {missing_a}")
    elif not ana.get("agreementFolderId") or not ana.get("bankEdrpou") or not ana.get("paidFolderId"):
        fail("Anastasiia seed missing agreementFolderId / bankEdrpou / paidFolderId")
    else:
        ok("Anastasiia SEED_PROFILES matches Yulia density")
    if missing_b:
        fail(f"programmer1 (Bohdan) seed incomplete: {missing_b}")
    elif not bohdan.get("agreementFolderId") or not bohdan.get("bankEdrpou") or not bohdan.get("paidFolderId"):
        fail("Bohdan seed missing agreementFolderId / bankEdrpou / paidFolderId")
    elif bohdan.get("contractNo") != "21/12/26" or bohdan.get("contractDate") != "2026-12-21":
        fail("Bohdan contract must be 21/12/26 dated 2026-12-21")
    else:
        ok("Bohdan SEED_PROFILES matches Yulia density")

    if not getattr(fop_io, "FOP_CARD_APPLY", {}).get("manager"):
        fail("FOP_CARD_APPLY must stamp manager for one-shot card fill")
    else:
        ok("FOP_CARD_APPLY stamps manager")
    if not getattr(fop_io, "FOP_CARD_APPLY", {}).get("programmer1"):
        fail("FOP_CARD_APPLY must stamp programmer1 for one-shot card fill")
    else:
        ok("FOP_CARD_APPLY stamps programmer1")

    # --- ensure_profiles force-fills a half-empty live card ---
    db = {
        "meta": {},
        "people": [
            {
                "id": "manager",
                "name": "Анастасія",
                "role": "manager",
                "fop": {
                    "enabled": True,
                    "seat": "LP",
                    "rateUsd": 100,
                    "workTitle": "Просування інтерактивних рекламних анімацій",
                    "actSeq": 2,
                },
            }
        ],
    }
    if not fop_io.ensure_profiles(db):
        fail("ensure_profiles should dirty on manager stamp")
    else:
        person = db["people"][0]
        fop = person.get("fop") or {}
        miss = [k for k in REQUIRED_FOP_KEYS if k != "enabled" and not fop.get(k) and fop.get(k) is not False]
        if miss:
            fail(f"force-apply left empty: {miss}")
        elif int(fop.get("actSeq") or 0) < 2:
            fail("force-apply must keep higher live actSeq")
        elif person.get("taxId") != fop.get("rnokpp") or not person.get("legalName"):
            fail("force-apply must mirror Pay fields from FOP")
        else:
            ok("ensure_profiles force-applies Anastasiia card + mirrors Pay")

    # second pass: no wipe of hand edit when stamp unchanged
    person["legalName"] = "HAND EDIT"
    fop_io.ensure_profiles(deepcopy(db))  # run on copy of stamped db
    # mutate same db
    before = person["legalName"]
    fop_io.ensure_profiles(db)
    if person["legalName"] != before:
        fail("second ensure_profiles must not overwrite Pay after stamp applied")
    else:
        ok("stamp is one-shot (Pay hand edit kept)")

    # --- Front card fields ---
    js = (ROOT / "public" / "assets" / "app.js").read_text(encoding="utf-8")
    for needle, msg in (
        ('id="pcFopLegal"', "FOP legal name field"),
        ('id="pcFopIban"', "FOP IBAN field"),
        ('id="pcFopEdrpouDate"', "EDR date field"),
        ('id="pcFopBankEdrpou"', "Bank EDRPOU field"),
        ("pcDriveFolderFieldHtml", "Drive folder Copy/Open helper"),
        ("driveFolderHref", "Drive folder href helper"),
        ('data-drive-folder="1"', "Drive folder link-row marker"),
        ("pcDriveFolderFieldHtml(\"pcFopDrive\"", "Drive root uses Copy/Open row"),
        ("pcDriveFolderFieldHtml(\"pcFopAgreement\"", "Agreement uses Copy/Open row"),
        ("pcDriveFolderFieldHtml(\"pcFopActs\"", "ACTs uses Copy/Open row"),
        ("pcDriveFolderFieldHtml(\"pcFopPaid\"", "Paid uses Copy/Open row"),
        ("bindLinkRows(body)", "person card binds Copy/Open"),
        ("agreementFolderId:", "savePersonCard writes agreementFolderId"),
        ("paidFolderId:", "savePersonCard writes paidFolderId"),
        ("bankEdrpou:", "savePersonCard writes bankEdrpou"),
        ("fop.legalName ||", "Pay/FOP display fallbacks"),
    ):
        if needle not in js:
            fail(f"person card UI: {msg} missing ({needle})")
            break
    else:
        ok("person card UI + save payload + Drive Copy/Open")

    emp_md = employees_md.read_text(encoding="utf-8") if employees_md.is_file() else ""
    if "Copy / Open" not in emp_md and "pcDriveFolderFieldHtml" not in emp_md:
        fail("system/EMPLOYEES.md must document Drive Copy/Open on folder ids")
    else:
        ok("EMPLOYEES.md documents Drive Copy/Open")

    # --- Deploy writes profiles into live db ---
    update = (ROOT / "deploy" / "update.sh").read_text(encoding="utf-8")
    if "fop_io.ensure_profiles" not in update:
        fail("deploy/update.sh must run fop_io.ensure_profiles on live db.json")
    else:
        ok("deploy/update.sh applies FOP profiles")

    # --- Act/contract renderer must stamp each executor, not Yulia leftover ---
    from datetime import date
    import io
    import zipfile

    def _docx_text(blob: bytes) -> str:
        xml = zipfile.ZipFile(io.BytesIO(blob)).read("word/document.xml").decode("utf-8")
        return xml

    contract_path = ROOT / "data" / "finance" / "templates" / "contract_fop.docx"
    if not contract_path.is_file():
        fail("data/finance/templates/contract_fop.docx missing")
    else:
        ok("contract_fop.docx template present")

    packs = {
        "artdir2": yulia,
        "manager": ana,
        "programmer1": bohdan,
    }
    yulia_marks = ("Пахомова Юлія Олегівна", "UA223052990000026003020225467", "yulia.pakhomova90@gmail.com")
    for pid, pack in packs.items():
        try:
            act = fop_io.render_act_docx(
                act_no=f"{pack.get('contractNo')}-1",
                contract_no=str(pack.get("contractNo") or ""),
                contract_date=date.fromisoformat(str(pack.get("contractDate"))),
                act_day=date(2026, 12, 31),
                period_from=date.fromisoformat(str(pack.get("contractDate"))),
                period_to=date(2026, 12, 31),
                qty=1,
                unit_uah=100.0,
                total_uah=100.0,
                work_title=str(pack.get("workTitle") or ""),
                pack=pack,
            )
            contract = fop_io.render_contract_docx(
                pack=pack,
                contract_no=str(pack.get("contractNo") or ""),
                contract_date=date.fromisoformat(str(pack.get("contractDate"))),
            )
        except Exception as e:  # noqa: BLE001
            fail(f"{pid} render failed: {e}")
            continue
        act_xml = _docx_text(act)
        con_xml = _docx_text(contract)
        legal = str(pack.get("legalName") or "")
        iban = str(pack.get("iban") or "")
        if legal not in act_xml or iban not in act_xml:
            fail(f"{pid} act missing executor identity")
        elif legal not in con_xml or iban not in con_xml:
            fail(f"{pid} contract missing executor identity")
        elif pid != "artdir2" and any(m in act_xml or m in con_xml for m in yulia_marks):
            fail(f"{pid} act/contract still contains Yulia identity")
        elif str(pack.get("contractNo") or "") not in act_xml:
            fail(f"{pid} act missing contract number")
        else:
            ok(f"{pid} act+contract stamp executor identity")

    if fails:
        print(f"\n{len(fails)} failure(s)")
        return 1
    print("\nall fop person-card locks ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
