"""SYSTEM · Client — cabinets, money terms, rates, portal seats.

Owns: client identity, billing model (month_end / prepaid_hours / quote_po),
board directions/lines, client portal login seats.

Does not own: tasks (Work), people profiles (Employees), money totals (Finance).
"""

from __future__ import annotations

import client_io

# --- identity constants --------------------------------------------------

SUPERPLAY = client_io.SUPERPLAY
PLAYTIKA = client_io.PLAYTIKA
SLOTOMANIA = client_io.SLOTOMANIA
CLIENTS = client_io.CLIENTS
BUILTIN_IDS = client_io.BUILTIN_IDS
MONEY_KINDS = client_io.MONEY_KINDS

# --- registry / cabinets -------------------------------------------------
# SoT read: registry(db) = SPECS + meta.clientCabinets. spec(id) = one row.

load_cabinets = client_io.load_cabinets
known_ids = client_io.known_ids
visible_ids = client_io.visible_ids
boards = client_io.boards
registry = client_io.registry
cabinet_list = client_io.cabinet_list
save_cabinet = client_io.save_cabinet
set_cabinet_archived = client_io.set_cabinet_archived
ensure_client_seat = client_io.ensure_client_seat
spec = client_io.spec

# --- identity / terms ----------------------------------------------------

label = client_io.label
norm = client_io.norm
resolve_client_id = client_io.resolve_client_id
parse_login = client_io.parse_login
email_of = client_io.email_of
path_of = client_io.path_of
money_of = client_io.money_of
rate_of = client_io.rate_of
lines_of = client_io.lines_of
of_task = client_io.of_task
of_email = client_io.of_email
is_client_email = client_io.is_client_email

# --- client money status on a task (quote/PO chips — status only) --------
# Amounts still come from Finance.snapshot; this is the Client-side rule.

money_status = client_io.money_status
quote_hours = client_io.quote_hours
quote_amount = client_io.quote_amount
po_number = client_io.po_number
hours_approved = client_io.hours_approved

# --- helpers -------------------------------------------------------------

is_superplay = client_io.is_superplay
is_playtika = client_io.is_playtika
is_slotomania = client_io.is_slotomania
tasks_for = client_io.tasks_for
line_of = client_io.line_of
playtika_line = client_io.playtika_line
playtika_line_from_name = client_io.playtika_line_from_name
ensure_meta = client_io.ensure_meta
sync_slotomania_quotes_from_drive = client_io.sync_slotomania_quotes_from_drive
sync_slotomania_invoices_from_drive = client_io.sync_slotomania_invoices_from_drive

__all__ = [
    "SUPERPLAY",
    "PLAYTIKA",
    "SLOTOMANIA",
    "CLIENTS",
    "BUILTIN_IDS",
    "MONEY_KINDS",
    "load_cabinets",
    "known_ids",
    "visible_ids",
    "boards",
    "registry",
    "cabinet_list",
    "save_cabinet",
    "set_cabinet_archived",
    "ensure_client_seat",
    "spec",
    "label",
    "norm",
    "resolve_client_id",
    "parse_login",
    "email_of",
    "path_of",
    "money_of",
    "rate_of",
    "lines_of",
    "of_task",
    "of_email",
    "is_client_email",
    "money_status",
    "quote_hours",
    "quote_amount",
    "po_number",
    "hours_approved",
    "is_superplay",
    "is_playtika",
    "is_slotomania",
    "tasks_for",
    "line_of",
    "playtika_line",
    "playtika_line_from_name",
    "ensure_meta",
    "sync_slotomania_quotes_from_drive",
    "sync_slotomania_invoices_from_drive",
]
