"""LG Board SYSTEM — backend modules.

Four modules. Front only displays / edits through the desk; calculation and
storage live here.

  Client     — cabinets, terms, rates, portal seats
  Employees  — people, roles, PIN, bank, FOP profile (SoT for person)
               Desk: Team person card. Contract: system/EMPLOYEES.md
  Work       — tasks, statuses, who, hours on the card
  Finance    — client-in, studio cost, payouts, invoices, FOP acts
               (reads Client + Employees + Work; does not own person profiles)
               Desk: Cabinet Money. Contract: system/FINANCE.md

Pipeline on the front is the Work UI. It is not a fifth backend module.
Front prompts: .cursor/prompts/front-*.md
"""

from __future__ import annotations

from system import client, employees, finance, work

MODULES = ("client", "employees", "work", "finance")

__all__ = ["MODULES", "client", "employees", "work", "finance"]
