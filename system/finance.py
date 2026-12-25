"""SYSTEM · Finance — client-in, studio cost, payouts, invoices, FOP acts.

Reads Client terms, Employees profiles/rates, and Work hours/tasks.
Writes money flags (employeePaid, crewPaid), invoice files, FOP acts.

Does not own: person profile edits (Employees), task status pipeline (Work),
cabinet terms (Client).

Desk UX: Monobank FX (readonly) + Tax edits (no Money remount) — ``system/FINANCE.md``.
FOP person profile / card SoT: ``system/EMPLOYEES.md`` (Finance only builds acts).
"""

from __future__ import annotations

import finance_io
import fop_io
import playtika_bank

# --- month picture (main contract for the desk) --------------------------

snapshot = finance_io.snapshot
fetch_nbu = finance_io.fetch_nbu


def picture(db: dict, month: str, nbu: dict | None = None) -> dict:
    """Finance month picture: snapshot + which SYSTEM modules it read.

    Calculator only — Client terms, Employees rates/FOP, Work hours/who.
    Extra ``system`` key is additive; existing desk fields stay unchanged.
    """
    snap = dict(snapshot(db, month, nbu=nbu) or {})
    snap["system"] = {
        "modules": ["client", "employees", "work", "finance"],
        "role": "calculator",
        "reads": {
            "client": "each client's rates, money terms, lines (never one client as default)",
            "employees": "pay rates, FOP flags, bank",
            "work": "hours, assignees, per-client task lanes",
        },
        "writes": ["employeePaid", "crewPaid", "invoices", "fopActs", "playtikaBank"],
    }
    return snap

# --- billing mode helpers (derived from Work + Client rules) -------------

playable_billing_mode = finance_io.playable_billing_mode
superplay_playable_fixed = finance_io.superplay_playable_fixed
ensure_dm_prepaid = finance_io.ensure_dm_prepaid
dm_prepaid_view = finance_io.dm_prepaid_view
slotomania_playables = finance_io.slotomania_playables
hours_of = finance_io.hours_of
bill_rate_for_task = finance_io.bill_rate_for_task

# --- paid flags (Finance owns payout stamps) -----------------------------

is_employee_paid = finance_io.is_employee_paid
employee_paid_key = finance_io.employee_paid_key
employee_paid_map = finance_io.employee_paid_map
norm_employee_pay_mode = finance_io.norm_employee_pay_mode
set_employee_paid = finance_io.set_employee_paid
set_crew_paid = finance_io.set_crew_paid
set_person_crew_paid = finance_io.set_person_crew_paid
person_crew_paid = finance_io.person_crew_paid
crew_paid = finance_io.crew_paid
crew_paid_people = finance_io.crew_paid_people
crew_pay_status = finance_io.crew_pay_status
crew_person_ids = finance_io.crew_person_ids

# --- invoices ------------------------------------------------------------

list_invoices = finance_io.list_invoices
resolve_invoice_file = finance_io.resolve_invoice_file
build_invoice = finance_io.build_invoice
clone_invoice = finance_io.clone_invoice
issue_invoice = finance_io.issue_invoice
invoice_destinations = finance_io.invoice_destinations
write_month = finance_io.write_month
write_playable_month = finance_io.write_playable_month
write_slotomania_month = finance_io.write_slotomania_month
pdf_engine = finance_io.pdf_engine
CALC_PATH = finance_io.CALC_PATH
PLAY_CALC_PATH = finance_io.PLAY_CALC_PATH
SLOTO_CALC_PATH = finance_io.SLOTO_CALC_PATH

# --- FOP acts (money documents; profile SoT stays Employees) -------------

fop_pct = fop_io.fop_pct
with_fop = fop_io.with_fop
fop_tax = fop_io.fop_tax
acts_list = fop_io.acts_list
list_open_packs = fop_io.list_open_packs
build_act = fop_io.build_act
set_act_status = fop_io.set_act_status
delete_act = fop_io.delete_act
resolve_act_file = fop_io.resolve_act_file
push_act_to_drive = fop_io.push_act_to_drive
person_act_summary = fop_io.person_act_summary
suggest_act_date = fop_io.suggest_act_date

# --- Playtika hour bank (client prepaid ledger) --------------------------

playtika = playtika_bank

# --- Owner Finance (FOP balances / inflows — owner session only) ---------

try:
    import owner_finance_io as owner_finance
except Exception:  # pragma: no cover
    owner_finance = None  # type: ignore

__all__ = [
    "snapshot",
    "picture",
    "fetch_nbu",
    "playable_billing_mode",
    "superplay_playable_fixed",
    "slotomania_playables",
    "hours_of",
    "bill_rate_for_task",
    "is_employee_paid",
    "employee_paid_key",
    "employee_paid_map",
    "norm_employee_pay_mode",
    "set_employee_paid",
    "set_crew_paid",
    "set_person_crew_paid",
    "person_crew_paid",
    "crew_paid",
    "crew_paid_people",
    "crew_pay_status",
    "crew_person_ids",
    "list_invoices",
    "resolve_invoice_file",
    "build_invoice",
    "clone_invoice",
    "issue_invoice",
    "invoice_destinations",
    "write_month",
    "write_playable_month",
    "write_slotomania_month",
    "pdf_engine",
    "CALC_PATH",
    "PLAY_CALC_PATH",
    "SLOTO_CALC_PATH",
    "fop_pct",
    "with_fop",
    "fop_tax",
    "acts_list",
    "list_open_packs",
    "build_act",
    "set_act_status",
    "delete_act",
    "resolve_act_file",
    "push_act_to_drive",
    "person_act_summary",
    "suggest_act_date",
    "playtika",
    "owner_finance",
]
