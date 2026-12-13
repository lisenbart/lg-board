"""SYSTEM · Employees — people roster, roles, PIN, bank, FOP profile.

Source of truth for a person. Finance / FOP acts only *read* profile fields
(bank, FOP, rates); they must not become a second home for person data.

PIN secrets live in data/secrets/pins.json via auth_io — not in git.
"""

from __future__ import annotations

import auth_io
import client_io
import direction_io
import finance_io
import fop_io

# --- roster --------------------------------------------------------------

ensure_people = client_io.ensure_people
ensure_crew = direction_io.ensure_crew
person_by_id = auth_io.person_by_id
people_for_role = auth_io.people_for_role
people_for_roles = auth_io.people_for_roles
studio_roster = auth_io.studio_roster
seat_payload = auth_io.seat_payload
email_for_person = auth_io.email_for_person
view_state = auth_io.view_state
STUDIO_ROLE_IDS = auth_io.STUDIO_ROLE_IDS

# --- directions / rates on the person ------------------------------------

person_directions = direction_io.person_directions
person_on = direction_io.person_on
person_rate_for = direction_io.person_rate_for
default_direction_for = direction_io.default_direction_for
# finance_io mirrors pay-rate defaults used by payroll
default_pay_rate = finance_io.default_pay_rate
person_rate = finance_io.person_rate

# --- bank / card ---------------------------------------------------------

normalize_bank_card = finance_io.normalize_bank_card
normalize_iban = finance_io.normalize_iban
apply_bank_card_fixes = finance_io.apply_bank_card_fixes

# --- FOP profile (person fields; acts themselves are Finance) ------------

fop_profile = fop_io.profile
is_fop = fop_io.is_fop
ensure_fop_profiles = fop_io.ensure_profiles
person_is_fop = finance_io.person_is_fop

# --- PIN / login seats ---------------------------------------------------

effective_pin = auth_io.effective_pin
set_person_pin = auth_io.set_person_pin
drop_person_pin = auth_io.drop_person_pin
resolve_studio_login = auth_io.resolve_studio_login
people_who_accept_pin = auth_io.people_who_accept_pin

# --- payroll person lists (read helpers for Finance) ---------------------

hours_people = finance_io.hours_people
empl_people = finance_io.empl_people
pay_people = finance_io.pay_people

__all__ = [
    "ensure_people",
    "ensure_crew",
    "person_by_id",
    "people_for_role",
    "people_for_roles",
    "studio_roster",
    "seat_payload",
    "email_for_person",
    "view_state",
    "STUDIO_ROLE_IDS",
    "person_directions",
    "person_on",
    "person_rate_for",
    "default_direction_for",
    "default_pay_rate",
    "person_rate",
    "normalize_bank_card",
    "normalize_iban",
    "apply_bank_card_fixes",
    "fop_profile",
    "is_fop",
    "ensure_fop_profiles",
    "person_is_fop",
    "effective_pin",
    "set_person_pin",
    "drop_person_pin",
    "resolve_studio_login",
    "people_who_accept_pin",
    "hours_people",
    "empl_people",
    "pay_people",
]
