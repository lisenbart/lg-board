"""SYSTEM · Work — tasks, statuses, who, hours on the card.

This is what the Pipeline UI edits. Client owns *which* boards exist;
Employees owns *who* can sit; Work owns the cards themselves.

Does not own: client terms (Client), person bank/FOP (Employees),
invoices/payouts totals (Finance).
"""

from __future__ import annotations

import client_io
import direction_io
import finance_io
import playables_io

# --- task identity / routing ---------------------------------------------

of_task_client = client_io.of_task
of_task_direction = direction_io.of_task
line_of = client_io.line_of
norm_dir = direction_io.norm_dir
board_label = direction_io.board_label
pack_direction = direction_io.pack_direction
is_playables = direction_io.is_playables
tasks_for_client = client_io.tasks_for

# --- hours on the card ---------------------------------------------------

hours_of = finance_io.hours_of

# --- status / pipeline labels --------------------------------------------

studio_status_label = direction_io.studio_status_label
studio_monday_label = direction_io.studio_monday_label
playable_norm_status = direction_io.playable_norm_status
playable_status_receipt_label = direction_io.playable_status_receipt_label

# --- seats / open parts --------------------------------------------------

on_playable_seat = direction_io.on_playable_seat
playable_has_ad = direction_io.playable_has_ad
playable_part_open = direction_io.playable_part_open
task_part_open = direction_io.task_part_open

# --- playable links / sequence -------------------------------------------

playable_storyboard_url = direction_io.playable_storyboard_url
playable_html_url = direction_io.playable_html_url
playable_art_url = direction_io.playable_art_url
playable_sequence_url = direction_io.playable_sequence_url
playable_sequence_ready = direction_io.playable_sequence_ready

# --- repairs / ensure (seed + heal) --------------------------------------

repair_task_lines = direction_io.repair_task_lines
repair_task_departments = direction_io.repair_task_departments

# playables_io holds pack/seat helpers used when creating/updating cards
# Re-export the module for callers that need deeper pack ops during migration.
playables = playables_io

__all__ = [
    "of_task_client",
    "of_task_direction",
    "line_of",
    "norm_dir",
    "board_label",
    "pack_direction",
    "is_playables",
    "tasks_for_client",
    "hours_of",
    "studio_status_label",
    "studio_monday_label",
    "playable_norm_status",
    "playable_status_receipt_label",
    "on_playable_seat",
    "playable_has_ad",
    "playable_part_open",
    "task_part_open",
    "playable_storyboard_url",
    "playable_html_url",
    "playable_art_url",
    "playable_sequence_url",
    "playable_sequence_ready",
    "repair_task_lines",
    "repair_task_departments",
    "playables",
]
