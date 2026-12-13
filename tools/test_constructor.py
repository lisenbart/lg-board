#!/usr/bin/env python3
"""Constructor slice: cabinet, order, and place projection, plus the mirror write guard.

Run: python3 tools/test_constructor.py
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import board_env
import client_io
import constructor_io
import drive_io
import drive_sync
import server

PASS = 0
FAIL = 0
ERRORS: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    global PASS, FAIL
    if ok:
        PASS += 1
        print(f"  ok  {name}")
    else:
        FAIL += 1
        msg = f"  FAIL  {name}" + (f" — {detail}" if detail else "")
        print(msg)
        ERRORS.append(msg)


def _has_key(obj, key: str) -> bool:
    if isinstance(obj, dict):
        if key in obj:
            return True
        return any(_has_key(v, key) for v in obj.values())
    if isinstance(obj, list):
        return any(_has_key(v, key) for v in obj)
    return False


def _restore_env(saved: dict) -> None:
    for key in (
        "LG_BOARD_MIRROR",
        "LG_BOARD_CANARY",
        "LG_BOARD_PORT",
        "LG_BOARD_DB",
        "LG_BOARD_BIND",
        "LG_BOARD_CONSTRUCTOR_WRITES",
    ):
        if key in saved:
            os.environ[key] = saved[key]
        else:
            os.environ.pop(key, None)


def test_live_defaults() -> None:
    check("import port is the live desk", server.PORT == board_env.LIVE_PORT, str(server.PORT))
    check("import db is data/db.json", server.DB_PATH == ROOT / "data" / "db.json", str(server.DB_PATH))
    check("live bind is all interfaces", board_env.bind_host() == "0.0.0.0", board_env.bind_host())
    check("version payload has no mirror flag", "mirror" not in server.combat_status())


def test_cabinets_and_orders() -> None:
    saved_cabs = client_io._CABINETS
    db = {
        "meta": {},
        "tasks": [
            {
                "id": "t-sl",
                "name": "Snakes and Ladders",
                "clientId": "slotomania",
                "line": "SL",
                "department": "Playables",
                "month": "2026-10",
                "studioStatus": "wip",
                "hours": 32,
            },
            {
                "id": "t-sp",
                "name": "DD-KEEP-1",
                "clientId": "superplay",
                "department": "MGX",
                "month": "2026-10",
                "studioStatus": "new",
                "hours": 9,
            },
            {
                "id": "t-pt",
                "name": "SGH pack",
                "clientId": "playtika",
                "department": "MGX",
                "month": "2026-11",
                "studioStatus": "preview",
                "hours": 4,
            },
            {
                "id": "t-blank",
                "name": "DD-ORPHAN-2",
                "department": "MGX",
                "month": "2026-10",
                "studioStatus": "wip",
                "hours": 1,
            },
            {
                "id": "t-zz",
                "name": "ZZ-ODD-1",
                "clientId": "superplay",
                "department": "MGX",
                "line": "ZZ",
                "month": "2026-10",
                "studioStatus": "new",
                "hours": 1,
            },
        ],
    }
    before = json.dumps(db["tasks"])
    try:
        listed = constructor_io.view(db)
        ids = listed["cabinetIds"]
        check(
            "three builtin cabinets",
            ids[:3] == ["superplay", "playtika", "slotomania"],
            str(ids),
        )
        check(
            "list has no orders yet",
            listed["orders"] == []
            and listed["places"] == []
            and listed["conveyors"] == []
            and listed["fields"] == []
            and listed["updates"] == []
            and listed["cabinet"] is None,
        )
        check("every layer is built", listed["reserved"] == [] and listed["built"][-1] == "update")
        check("pin is not in the cabinet model", not _has_key(listed, "pin"))
        sl = constructor_io.view(db, "slotomania", "2026-10")
        check("slotomania order is the same card", [o["id"] for o in sl["orders"]] == ["t-sl"])
        order = sl["orders"][0]
        check("order id is the task id", order["taskId"] == "t-sl" and order["kind"] == "order")
        check(
            "slotomania order sits on SL",
            order["placeId"] == "slotomania:playables:SL" and order["line"] == "SL",
            str(order),
        )
        check("order direction is playables", order["direction"] == "playables" and order["line"] == "SL")
        check("order status is the card status", order["status"] == "wip" and order["statusLabel"])
        check("superplay card is not in slotomania", "t-sp" not in [o["id"] for o in sl["orders"]])
        check(
            "blank client stays on superplay",
            {o["id"] for o in constructor_io.project_orders(db, "superplay")} == {"t-sp", "t-blank", "t-zz"},
        )
        check(
            "unknown cabinet is not superplay",
            constructor_io.view(db, "no-such")["ok"] is False
            and constructor_io.project_orders(db, "no-such") == [],
        )
        nov = constructor_io.view(db, "playtika", "2026-10")
        check("month filter drops other months", nov["orders"] == [] and nov["counts"]["orders"] == 0)
        pt = constructor_io.view(db, "playtika", "2026-11")
        check(
            "playtika order keeps SGH as a place key",
            pt["orders"][0]["line"] == "SGH" and pt["orders"][0]["status"] == "preview",
            str(pt["orders"][0]),
        )
        check("projection does not write tasks", json.dumps(db["tasks"]) == before)
        again = constructor_io.project_orders(db, "slotomania", "2026-10")
        check("projection is stable", again == sl["orders"])
        cab = sl["cabinet"]
        check("cabinet layers mark order projected", cab["layers"]["order"] == "projected")
        check("place is projected on the cabinet", cab["layers"]["place"] == "projected")
        check("conveyor is projected on the cabinet", cab["layers"]["conveyor"] == "projected")
        check("field is projected on the cabinet", cab["layers"]["field"] == "projected")
        check("update is projected on the cabinet", cab["layers"]["update"] == "projected")
        check(
            "cabinet declares hours, deadline, and who",
            [f["key"] for f in sl["fields"]] == ["hours", "deadline", "who"]
            and all(f["id"].startswith("slotomania:") for f in sl["fields"]),
        )
        sl_col = next(c for c in sl["conveyors"] if c["id"] == "slotomania:playables:wip")
        check("WIP column holds the Slotomania card", sl_col["declared"] is True and sl_col["orders"] == 1 and order["conveyorId"] == sl_col["id"])
        check(
            "Playables columns include to DEV and skip TL Check",
            any(c["status"] == "artready" for c in sl["conveyors"])
            and all(c["status"] != "tlcheck" for c in sl["conveyors"]),
        )
        pt_ids = [c["id"] for c in pt["conveyors"]]
        check(
            "Playtika conveyor has Preview and Finalize",
            "playtika:mgx:preview" in pt_ids and "playtika:mgx:finalize" in pt_ids and "playtika:mgx:tlcheck" not in pt_ids,
            str(pt_ids),
        )
        check(
            "empty Playtika month still shows the pipeline",
            any(c["status"] == "new" and c["orders"] == 0 for c in nov["conveyors"]),
        )
        check("slotomania money stays quote_po", cab["money"] == "quote_po")
        sl_place = next(p for p in sl["places"] if p["id"] == "slotomania:playables:SL")
        check("SL shelf is declared and holds the order", sl_place["declared"] is True and sl_place["orders"] == 1)
        empty_pt = constructor_io.view(db, "playtika", "2026-10")
        check(
            "empty month still shows Playtika shelves",
            [p["id"] for p in empty_pt["places"]] == ["playtika:mgx:SGH", "playtika:mgx:JPT"]
            and all(p["orders"] == 0 for p in empty_pt["places"]),
            str([p["id"] for p in empty_pt["places"]]),
        )
        sgh = next(p for p in pt["places"] if p["line"] == "SGH")
        check("SGH shelf keeps its Drive folder", bool(sgh["drive"]) and sgh["orders"] == 1, str(sgh))
        sp = constructor_io.view(db, "superplay", "2026-10")
        sp_ids = [p["id"] for p in sp["places"]]
        check(
            "SuperPlay DD is two shelves",
            "superplay:mgx:DD" in sp_ids and "superplay:playables:DD" in sp_ids,
            str(sp_ids),
        )
        check(
            "MGX DD holds both SuperPlay cards",
            next(p for p in sp["places"] if p["id"] == "superplay:mgx:DD")["orders"] == 2,
        )
        odd = next(p for p in sp["places"] if p["id"] == "superplay:mgx:ZZ")
        check("a line outside the cabinet still gets a shelf", odd["declared"] is False and odd["orders"] == 1)
    finally:
        client_io._CABINETS = saved_cabs


def test_fields() -> None:
    saved_cabs = client_io._CABINETS
    db = {
        "meta": {},
        "people": [
            {"id": "ada", "name": "Ada", "role": "designer", "iban": "SECRET", "rateUsd": 40},
            {"id": "dev", "name": "Bea", "role": "programmer", "bankCard": "4111"},
            {"id": "mo", "name": "Mo", "role": "designer"},
            {"id": "pal", "name": "Pal", "role": "designer", "taxId": "999"},
        ],
        "tasks": [
            {
                "id": "t-sl",
                "name": "Snakes and Ladders",
                "clientId": "slotomania",
                "line": "SL",
                "department": "Playables",
                "month": "2026-10",
                "studioStatus": "wip",
                "hours": 32,
                "deadline": "2026-10-20T18:00:00",
                "assigneeId": "ada",
                "assigneeHours": 8,
                "programmerId": "dev",
                "programmerHours": 12,
                "motionId": "mo",
                "motionHours": 4,
                "help": [{"id": "pal", "hours": 2}, {"id": "ada", "hours": 9}],
                "activity": [
                    {"at": "2026-10-01T10:00:00Z", "text": "Created on the portal"},
                    {"at": "2026-10-02T12:00:00Z", "text": "Hours set"},
                    {"at": "", "text": ""},
                ],
            },
            {
                "id": "t-mgx",
                "name": "DD-KEEP-1",
                "clientId": "superplay",
                "department": "MGX",
                "month": "2026-10",
                "studioStatus": "wip",
                "hours": 9,
                "deadline": "soon",
                "assigneeId": "ada",
                "help": [{"id": "pal", "hours": 3}],
            },
            {
                "id": "t-empty",
                "name": "DD-EMPTY",
                "clientId": "superplay",
                "department": "MGX",
                "month": "2026-10",
                "studioStatus": "new",
                "hours": 1,
            },
        ],
    }
    try:
        sl = constructor_io.view(db, "slotomania", "2026-10")
        values = sl["orders"][0]["values"]
        who = {row["personId"]: row for row in values["who"]}
        check("hours field is the card hours", values["hours"] == 32)
        check("deadline keeps the date", values["deadline"] == "2026-10-20", values["deadline"])
        check(
            "playable seats are lead, DEV, MD, help",
            [row["seat"] for row in values["who"]] == ["assignee", "dev", "md", "help"],
            str([row["seat"] for row in values["who"]]),
        )
        check("lead hours stay on the assignee field", who["ada"]["hours"] == 8 and who["ada"]["name"] == "Ada")
        check("DEV and MD keep their hours", who["dev"]["hours"] == 12 and who["mo"]["hours"] == 4)
        check("help is a separate seat", who["pal"]["seat"] == "help" and who["pal"]["hours"] == 2)
        check("known role gets a Ukrainian label", who["dev"]["seatLabel"] == "DEV" and who["ada"]["seatLabel"] == "Дизайнер")
        blob = json.dumps(sl)
        for banned in ("iban", "rateUsd", "bankCard", "taxId", "SECRET", "4111"):
            check(f"field view has no {banned}", banned not in blob)
        sp = constructor_io.view(db, "superplay", "2026-10")
        by_id = {row["id"]: row for row in sp["orders"]}
        lead = by_id["t-mgx"]["values"]
        check("bad deadline is blank", lead["deadline"] == "")
        check(
            "MGX lead hours are the card minus help",
            lead["who"][0]["hours"] == 6 and lead["who"][1]["personId"] == "pal",
            str(lead["who"]),
        )
        check("a card with nobody has an empty who list", by_id["t-empty"]["values"]["who"] == [])
        check("field catalog is the same three keys", [f["key"] for f in sp["fields"]] == ["hours", "deadline", "who"])
        check("fields do not write the task", db["tasks"][0]["deadline"] == "2026-10-20T18:00:00")
        updates = sl["orders"][0]["updates"]
        check(
            "updates are newest first and skip blanks",
            [row["text"] for row in updates] == ["Hours set", "Created on the portal"]
            and updates[0]["id"] == "t-sl:1"
            and updates[1]["id"] == "t-sl:0",
            str(updates),
        )
        check("cabinet update list follows the orders", sl["updates"] == updates)
        check("a card with no activity has no updates", by_id["t-empty"]["updates"] == [])
        check("updates do not rewrite activity", db["tasks"][0]["activity"][0]["text"] == "Created on the portal")
    finally:
        client_io._CABINETS = saved_cabs


def test_blueprints() -> None:
    board = constructor_io.view_blueprint(
        {"label": "Acme Ads", "pipeline": "mgx", "lines": "AA, BB", "money": "quote_po"}
    )
    cab = board["cabinet"]
    check("blueprint makes a draft cabinet", cab["draft"] is True and cab["id"] == "acme-ads")
    check("blueprint keeps the money kind", cab["money"] == "quote_po")
    check(
        "blueprint places come from the form",
        [p["line"] for p in board["places"]] == ["AA", "BB"] and board["orders"] == [],
        str(board["places"]),
    )
    check(
        "MGX blueprint has Ready and TL Check",
        any(c["status"] == "new" for c in board["conveyors"])
        and any(c["status"] == "tlcheck" for c in board["conveyors"]),
    )
    play = constructor_io.view_blueprint({"label": "Game Pack", "pipeline": "playables"})
    check(
        "Playables blueprint skips TL Check and has to DEV",
        all(c["status"] != "tlcheck" for c in play["conveyors"])
        and any(c["status"] == "artready" for c in play["conveyors"]),
    )
    pt = constructor_io.view_blueprint({"label": "PT Copy", "pipeline": "playtika"})
    check(
        "Playtika blueprint has Preview and default SGH/JPT",
        any(c["status"] == "preview" for c in pt["conveyors"])
        and [p["line"] for p in pt["places"]] == ["SGH", "JPT"],
    )
    clash = constructor_io.normalize_blueprint({"label": "SuperPlay", "pipeline": "mgx"})
    check("builtin names get a draft prefix", clash["id"] == "draft-superplay")
    order = constructor_io.draft_order(
        cab,
        {"name": "AA-TEST-1", "line": "AA", "status": "wip", "hours": 3, "who": "Ira", "deadline": "2026-12-01"},
    )
    filled = constructor_io.view_blueprint(
        {"label": "Acme Ads", "pipeline": "mgx", "lines": "AA, BB"},
        [order],
    )
    check("draft order sits on the AA place", filled["orders"][0]["placeId"] == "acme-ads:mgx:AA")
    check("draft order keeps who and deadline", filled["orders"][0]["values"]["who"][0]["name"] == "Ira" and filled["orders"][0]["values"]["deadline"] == "2026-12-01")
    check("draft board lists the update", filled["updates"] and "constructor draft" in filled["updates"][0]["text"])
    patched = constructor_io.patch_draft_order(
        cab,
        filled["orders"][0],
        {"status": "done", "hours": 5, "who": "Olya", "deadline": "2026-12-20", "line": "BB"},
    )
    check(
        "patch moves the draft card",
        patched["status"] == "done"
        and patched["placeId"] == "acme-ads:mgx:BB"
        and patched["values"]["who"][0]["name"] == "Olya"
        and patched["values"]["deadline"] == "2026-12-20"
        and patched["hours"] == 5,
        str(patched),
    )
    check("patch appends an update line", "Updated" in patched["updates"][0]["text"] and "status:" in patched["updates"][0]["text"])
    same = constructor_io.patch_draft_order(cab, patched, {})
    check("empty patch writes no update", same["updates"][0]["text"] == patched["updates"][0]["text"])
    check("blueprint does not need a db", "db" not in filled)
    recipes = constructor_io.templates()
    check("three pipeline templates ship with the sample", [t["id"] for t in recipes] == ["mgx", "playables", "playtika"])
    pack = constructor_io.export_draft(filled)
    check(
        "export marks the draft pack",
        pack["kind"] == "lg-constructor-draft" and pack["board"]["cabinet"]["id"] == "acme-ads",
        str(pack.get("kind")),
    )
    try:
        constructor_io.export_draft(constructor_io.view({"meta": {}, "tasks": []}, "superplay"))
        check("live cabinets do not export", False, "exported")
    except ValueError as e:
        check("live cabinets do not export", "draft" in str(e), str(e))
    restored = constructor_io.import_draft(pack, used_ids={"acme-ads"})
    check(
        "import renames when the id is taken",
        restored["cabinet"]["id"] != "acme-ads"
        and restored["cabinet"]["draft"] is True
        and restored["orders"][0]["cabinetId"] == restored["cabinet"]["id"],
        restored["cabinet"]["id"],
    )
    same = constructor_io.import_draft(pack, used_ids=set())
    check("import keeps the id when free", same["cabinet"]["id"] == "acme-ads")
    try:
        constructor_io.import_draft({"kind": "nope"})
        check("bad import is refused", False, "accepted")
    except ValueError as e:
        check("bad import is refused", "draft file" in str(e), str(e))


def test_custom_cabinet() -> None:
    saved_cabs = client_io._CABINETS
    db = {"meta": {}, "tasks": []}
    try:
        client_io.save_cabinet(
            db,
            {"id": "acme", "label": "Acme", "directions": ["mgx"], "pin": "9999", "money": "month_end"},
        )
        db["tasks"].append(
            {
                "id": "t-acme",
                "name": "DD-ACME-1",
                "clientId": "acme",
                "department": "MGX",
                "month": "2026-12",
                "studioStatus": "new",
                "hours": 2,
            }
        )
        shown = constructor_io.view(db, "acme", "2026-12")
        check("custom cabinet projects", shown["ok"] and shown["cabinet"]["id"] == "acme", str(shown.get("error")))
        check("custom cabinet has no pin", "pin" not in shown["cabinet"])
        check("custom order uses the new cabinet", shown["orders"][0]["cabinetId"] == "acme")
        check(
            "custom order lands on the DD shelf",
            shown["orders"][0]["placeId"] == "acme:mgx:DD"
            and shown["places"][0]["declared"] is True
            and shown["places"][0]["orders"] == 1,
            str(shown["places"]),
        )
        check("builtin list still has the custom id", "acme" in constructor_io.view(db)["cabinetIds"])
    finally:
        client_io._CABINETS = saved_cabs


def test_sync_preserves_live_only_fields() -> None:
    """Thin transfer must not wipe brief/urls/statusLog or non-ISO deadlines."""
    saved_cabs = client_io._CABINETS
    db = {
        "meta": {},
        "people": [{"id": "ada", "name": "Ada", "role": "designer"}],
        "tasks": [
            {
                "id": "t-keep",
                "name": "DD-KEEP",
                "clientId": "superplay",
                "department": "MGX",
                "line": "DD",
                "month": "2026-10",
                "studioStatus": "wip",
                "hours": 4,
                "deadline": "soon",
                "urgent": True,
                "assigneeId": "ada",
                "help": [],
                "brief": "keep brief",
                "folderUrl": "https://example.test/folder",
                "docUrl": "https://example.test/doc",
                "resultUrl": "https://example.test/result",
                "excelStatus": "ok",
                "statusLog": [{"at": "a", "from": "new", "to": "wip"}],
                "comments": [{"id": "c1", "text": "hi"}],
                "activity": [{"at": "2026-10-02T10:00:00Z", "text": "note"}],
            }
        ],
    }
    try:
        task = db["tasks"][0]
        constructor_io.sync_task(db, task)
        check("sync keeps non-ISO deadline", task.get("deadline") == "soon", str(task.get("deadline")))
        check("sync keeps brief", task.get("brief") == "keep brief")
        check("sync keeps folder/doc/result", task.get("folderUrl") and task.get("docUrl") and task.get("resultUrl"))
        check("sync keeps excelStatus", task.get("excelStatus") == "ok")
        check("sync keeps statusLog", bool(task.get("statusLog")))
        check("sync keeps comments", bool(task.get("comments")))
        check("sync keeps urgent", task.get("urgent") is True)
        check("sync does not invent programmerHelp on MGX", "programmerHelp" not in task)
        # ISO deadline still round-trips.
        task["deadline"] = "2026-10-18"
        constructor_io.sync_task(db, task)
        check("sync keeps ISO deadline", task.get("deadline") == "2026-10-18", str(task.get("deadline")))
    finally:
        client_io._CABINETS = saved_cabs


def test_sync_preserves_length_hours_and_dev_help() -> None:
    """Constructor thin transfer must not strip Playtika lengths or fold DEV help into MD help."""
    saved_cabs = client_io._CABINETS
    db = {
        "meta": {},
        "people": [
            {"id": "designer2", "name": "Lead", "role": "designer"},
            {"id": "designer3", "name": "Help", "role": "designer"},
            {"id": "dev1", "name": "Dev", "role": "programmer"},
            {"id": "dev2", "name": "DevHelp", "role": "programmer"},
        ],
        "tasks": [
            {
                "id": "t-pt-len",
                "name": "13143544985",
                "clientId": "playtika",
                "department": "MGX",
                "line": "SGH",
                "month": "2026-10",
                "studioStatus": "closed",
                "hours": 13,
                "assigneeId": "designer2",
                "assigneeHours": 8,
                "lengthHours": [{"sec": 30, "hours": 8}],
                "help": [{"id": "designer3", "hours": 5, "lengthHours": [{"sec": 15, "hours": 5}]}],
                "programmerHelp": [],
                "activity": [],
            },
            {
                "id": "t-play-help",
                "name": "Snakes",
                "clientId": "slotomania",
                "department": "Playables",
                "line": "SL",
                "month": "2026-10",
                "studioStatus": "wip",
                "hours": 17,
                "assigneeId": "designer2",
                "assigneeHours": 5,
                "programmerId": "dev1",
                "programmerHours": 8,
                "help": [{"id": "designer3", "hours": 2}],
                "programmerHelp": [{"id": "dev2", "hours": 2}],
                "activity": [],
            },
        ],
    }
    try:
        pt = db["tasks"][0]
        constructor_io.sync_task(db, pt)
        check(
            "sync keeps lead lengthHours",
            (pt.get("lengthHours") or [{}])[0].get("sec") == 30 and pt.get("assigneeHours") == 8,
            str({k: pt.get(k) for k in ("assigneeHours", "lengthHours")}),
        )
        help_row = (pt.get("help") or [{}])[0]
        check(
            "sync keeps help lengthHours",
            help_row.get("id") == "designer3"
            and help_row.get("hours") == 5
            and (help_row.get("lengthHours") or [{}])[0].get("sec") == 15,
            str(help_row),
        )
        play = db["tasks"][1]
        who = {
            row["personId"]: row
            for row in constructor_io.project_who(play, constructor_io._people(db))
        }
        check(
            "DEV help is its own seat, not folded into help",
            who.get("dev2", {}).get("seat") == "devHelp" and who.get("designer3", {}).get("seat") == "help",
            str(who),
        )
        constructor_io.sync_task(db, play)
        check(
            "sync keeps programmerHelp separate",
            play.get("programmerHelp") == [{"id": "dev2", "hours": 2}]
            and play.get("help") == [{"id": "designer3", "hours": 2}],
            str({"help": play.get("help"), "programmerHelp": play.get("programmerHelp")}),
        )
        check(
            "sync does not double-count DEV help into card help",
            not any(str(r.get("id")) == "dev2" for r in play.get("help") or []),
        )
    finally:
        client_io._CABINETS = saved_cabs


def test_sync_task_matches_roundtrip() -> None:
    saved_cabs = client_io._CABINETS
    db = {
        "meta": {},
        "people": [{"id": "ada", "name": "Ada", "role": "designer"}],
        "tasks": [
            {
                "id": "t-sync",
                "name": "DD-SYNC-1",
                "clientId": "superplay",
                "department": "MGX",
                "line": "DD",
                "month": "2026-10",
                "studioStatus": "wip",
                "hours": 4,
                "deadline": "2026-10-18",
                "assigneeId": "ada",
                "help": [],
                "brief": "stay",
                "activity": [{"at": "2026-10-02T10:00:00Z", "text": "hi"}],
            }
        ],
    }
    try:
        n = constructor_io.sync_db_tasks(db)
        task = db["tasks"][0]
        check("sync walks every task", n == 1)
        check("sync keeps brief", task["brief"] == "stay")
        check("sync keeps assignee and hours", task["assigneeId"] == "ada" and task["hours"] == 4)
        check("sync keeps status and line", task["studioStatus"] == "wip" and task["line"] == "DD")
    finally:
        client_io._CABINETS = saved_cabs


def test_order_roundtrip_keeps_live_card() -> None:
    saved_cabs = client_io._CABINETS
    db = {
        "meta": {},
        "people": [
            {"id": "ada", "name": "Ada", "role": "designer"},
            {"id": "pal", "name": "Pal", "role": "designer"},
        ],
        "tasks": [
            {
                "id": "t-rt",
                "name": "DD-KEEP-1",
                "clientId": "superplay",
                "department": "MGX",
                "line": "DD",
                "month": "2026-10",
                "studioStatus": "wip",
                "mondayStatus": "WIP · MD",
                "hours": 9,
                "deadline": "2026-10-15",
                "assigneeId": "ada",
                "help": [{"id": "pal", "hours": 3}],
                "folderUrl": "https://example.test/folder",
                "brief": "keep me",
                "activity": [{"at": "2026-10-01T10:00:00Z", "text": "Pulled from sheet"}],
            }
        ],
    }
    before = json.dumps(db["tasks"][0])
    try:
        order = constructor_io.project_order(db["tasks"][0], "superplay", constructor_io._people(db))
        again = json.loads(before)
        constructor_io.apply_order_to_task(again, order)
        check("roundtrip keeps the task id", again["id"] == "t-rt")
        check("roundtrip keeps name and line", again["name"] == "DD-KEEP-1" and again["line"] == "DD")
        check("roundtrip keeps status and hours", again["studioStatus"] == "wip" and again["hours"] == 9)
        check("roundtrip keeps deadline and assignee", again["deadline"] == "2026-10-15" and again["assigneeId"] == "ada")
        check("roundtrip keeps help", again["help"] == [{"id": "pal", "hours": 3}])
        check("roundtrip keeps folder and brief", again["folderUrl"] == "https://example.test/folder" and again["brief"] == "keep me")
        check("roundtrip keeps activity text", again["activity"][0]["text"] == "Pulled from sheet")
        check("projection still does not write the source task", json.dumps(db["tasks"][0]) == before)
        order["values"]["hours"] = 11
        order["status"] = "done"
        order["statusLabel"] = "Ready to send"
        constructor_io.apply_order_to_task(again, order)
        check("apply can change hours and status", again["hours"] == 11 and again["studioStatus"] == "done" and again["mondayStatus"] == "Ready to send")
        check("apply still leaves unrelated keys", again["brief"] == "keep me" and again["folderUrl"] == "https://example.test/folder")
    finally:
        client_io._CABINETS = saved_cabs


def test_seed_orders_match_cards() -> None:
    path = ROOT / "data" / "seed.json"
    if not path.exists():
        check("seed.json present", False, "missing")
        return
    saved_cabs = client_io._CABINETS
    try:
        db = json.loads(path.read_text(encoding="utf-8"))
        before = json.dumps(db.get("tasks"))
        client_io.load_cabinets(db)
        want = []
        for task in db.get("tasks") or []:
            if isinstance(task, dict):
                want.append(str(task.get("id") or ""))
        got = []
        for cid in client_io.known_ids():
            for row in constructor_io.project_orders(db, cid):
                got.append(row["id"])
                check_row = row["cabinetId"] == cid and row["taskId"] == row["id"]
                if not check_row:
                    check("seed order points at its card", False, str(row))
                    return
        check("every seed card is one order", sorted(got) == sorted(want), f"{len(got)} vs {len(want)}")
        for cid in client_io.visible_ids():
            shown = constructor_io.view(db, cid)
            shelf = {p["id"] for p in shown["places"]}
            cols = {c["id"] for c in shown["conveyors"]}
            held = sum(p["orders"] for p in shown["places"])
            col_held = sum(c["orders"] for c in shown["conveyors"])
            if (
                held != len(shown["orders"])
                or col_held != len(shown["orders"])
                or any(o["placeId"] not in shelf or o["conveyorId"] not in cols for o in shown["orders"])
            ):
                check("seed orders sit on a shelf", False, cid)
                return
        check("seed orders sit on a shelf", True)
        seated = 0
        dated = 0
        for task in db.get("tasks") or []:
            if not isinstance(task, dict):
                continue
            if str(task.get("assigneeId") or task.get("programmerId") or task.get("motionId") or ""):
                seated += 1
            if str(task.get("deadline") or "")[:10].count("-") == 2:
                dated += 1
        got_seated = 0
        got_dated = 0
        for cid in client_io.visible_ids():
            shown = constructor_io.view(db, cid)
            keys = [f["key"] for f in shown["fields"]]
            if keys != ["hours", "deadline", "who"]:
                check("seed cabinet has the three fields", False, cid)
                return
            for order in shown["orders"]:
                values = order.get("values") or {}
                if not isinstance(values.get("who"), list):
                    check("seed order has a who list", False, order["id"])
                    return
                if values["who"]:
                    got_seated += 1
                if values.get("deadline"):
                    got_dated += 1
                if any(row.get("iban") or row.get("rateUsd") for row in values["who"]):
                    check("seed who rows stay free of payroll", False, order["id"])
                    return
        check("seed who matches cards that have a seat", got_seated == seated, f"{got_seated} vs {seated}")
        check("seed deadlines match dated cards", got_dated == dated, f"{got_dated} vs {dated}")
        want_updates = 0
        got_updates = 0
        for task in db.get("tasks") or []:
            if isinstance(task, dict):
                want_updates += sum(1 for row in (task.get("activity") or []) if isinstance(row, dict) and (row.get("text") or row.get("at")))
        for cid in client_io.visible_ids():
            shown = constructor_io.view(db, cid)
            got_updates += len(shown.get("updates") or [])
        check("seed updates match activity lines", got_updates == want_updates, f"{got_updates} vs {want_updates}")
        check("seed projection writes nothing", json.dumps(db.get("tasks")) == before)
    finally:
        client_io._CABINETS = saved_cabs


def test_sample_pack_hides_secrets() -> None:
    saved = client_io._CABINETS
    try:
        pack = constructor_io.sample_pack()
        blob = json.dumps(pack)
        check("sample opens without a cabinet filter", pack.get("sample") is True and "superplay" in pack["cabinetIds"])
        board = pack["boards"]["slotomania"]
        check("sample board has columns and cards", board["orders"] and board["conveyors"] and board["places"])
        check("sample ships the three templates", [t["id"] for t in pack.get("templates") or []] == ["mgx", "playables", "playtika"])
        for banned in ("pin", "rates", "drive", "iban", "bankCard", "taxId"):
            check(f"sample has no {banned}", not _has_key(pack, banned))
        check("sample json matches the pack", json.loads((ROOT / "public" / "constructor" / "sample.json").read_text(encoding="utf-8")) == pack)
        check("sample blob has no raw secret words", "iban" not in blob and "bankCard" not in blob)
    finally:
        client_io._CABINETS = saved


def test_mirror_login_door_is_gated() -> None:
    src = (ROOT / "server.py").read_text(encoding="utf-8")
    chunk = src.split('if path == "/api/login":', 1)[1].split("if path ==", 1)[0]
    check("mirror login door exists", 'door == "mirror"' in chunk)
    check("mirror login requires mirror mode", "board_env.mirror_on()" in chunk)
    check("mirror login requires a studio PIN", "pin_unlocks" in chunk and "wrong login or PIN" in chunk)
    check("live desk still checks studio PIN", "pin_unlocks" in chunk)
    check("login throttles failed attempts", "login_blocked" in chunk and "note_login_fail" in chunk)
    peer = src.split("def _peer_ip", 1)[1].split("\n    def ", 1)[0]
    check("lockout starts from TCP peer", "client_address" in peer)
    check("lockout only trusts proxy headers from loopback", "is_loopback" in peer)
    check("lockout trusts last X-Forwarded-For hop behind nginx", "reversed(parts)" in peer)
    check("lockout ignores spoofed first XFF hop", "Never trust the first X-Forwarded-For" in peer)
    check("bind_actor overwrites body role from session", 'data["role"] = str(sess.get("role") or "")' in src)
    check("POST auth gates use session role", 'if sess.get("role") != "finance":' in src)
    check("POST auth does not prefer body role", "data.get(\"role\") or sess.get(\"role\")" not in src)
    app = (ROOT / "public" / "assets" / "app.js").read_text(encoding="utf-8")
    check("mirror door opens a PIN form", 'showDoorForm("mirror")' in app)
    check("mirror door no longer says no PIN", "no PIN" not in app.split("doorMirror")[1].split("</button>")[0])
    # Runtime: direct clients cannot spoof lockout via X-Real-IP / XFF.
    import server as board_server

    peer_cls = next(
        cls
        for cls in vars(board_server).values()
        if isinstance(cls, type) and hasattr(cls, "_peer_ip")
    )

    class _Hdr(dict):
        def get(self, key, default=None):
            return super().get(key, default)

    class _Req:
        def __init__(self, headers, client=("10.0.0.9", 1234)):
            self.headers = _Hdr(headers)
            self.client_address = client
            self._peer_ip = peer_cls._peer_ip.__get__(self, peer_cls)

    spoof_direct = _Req({"X-Forwarded-For": "1.2.3.4, 203.0.113.10", "X-Real-IP": "203.0.113.10"})
    check(
        "direct peer ignores spoofed X-Real-IP",
        spoof_direct._peer_ip() == "10.0.0.9",
        spoof_direct._peer_ip(),
    )
    via_nginx = _Req(
        {"X-Forwarded-For": "1.2.3.4, 203.0.113.10", "X-Real-IP": "203.0.113.10"},
        client=("127.0.0.1", 1234),
    )
    check("loopback proxy honors X-Real-IP", via_nginx._peer_ip() == "203.0.113.10", via_nginx._peer_ip())
    only_xff = _Req({"X-Forwarded-For": "1.2.3.4, 198.51.100.7"}, client=("127.0.0.1", 1234))
    check("last XFF hop wins without X-Real-IP", only_xff._peer_ip() == "198.51.100.7", only_xff._peer_ip())
    bare = _Req({})
    check("falls back to socket peer", bare._peer_ip() == "10.0.0.9", bare._peer_ip())


def test_finance_desk_hop() -> None:
    import auth_io

    people = [
        {"id": "dl", "name": "D", "role": "finance"},
        {"id": "lp", "name": "A", "role": "manager"},
        {"id": "md", "name": "M", "role": "designer"},
        {"id": "sp", "name": "Client", "role": "client"},
    ]
    token = auth_io.create_session("dmytro@lisenbart.games", people[0])
    sess = auth_io.session_of(token)
    check("finance session can hop", auth_io.finance_can_hop(sess) is True)
    nxt, err = auth_io.hop_seat(token, people, "lp")
    check("hop to LP works", err == "" and (nxt or {}).get("role") == "manager", str(err or nxt))
    check("hop keeps homeRole finance", (nxt or {}).get("homeRole") == "finance")
    check("hop still allowed as LP view", auth_io.finance_can_hop(nxt) is True)
    back, err2 = auth_io.hop_seat(token, people, "dl")
    check("hop back to DL", err2 == "" and (back or {}).get("role") == "finance", str(err2 or back))
    bad, err3 = auth_io.hop_seat(token, people, "sp")
    check("hop refuses client seat", bad is None and "studio" in err3, err3)
    lp_token = auth_io.create_session("anastasiia@lisenbart.games", people[1])
    refused, err4 = auth_io.hop_seat(lp_token, people, "dl")
    check("LP cannot desk-hop on live", refused is None and "finance" in err4, err4)
    src = (ROOT / "server.py").read_text(encoding="utf-8")
    chunk = src.split('if path == "/api/seat":', 1)[1].split("if path ==", 1)[0]
    # Live: finance only. Canary pinless widens hop via studio_can_hop.
    check("seat route uses studio hop gate", "studio_can_hop" in chunk and "hop_seat" in chunk)
    check("studio_can_hop helper exists", "def studio_can_hop" in (ROOT / "auth_io.py").read_text(encoding="utf-8"))


def test_model_adaptivity() -> None:
    """Small and whole-layer changes keep the constructor graph coherent."""
    saved_cabs = client_io._CABINETS
    db = {
        "meta": {
            "clientCabinets": {
                "acme": {
                    "id": "acme",
                    "label": "Acme",
                    "directions": ["mgx"],
                    "lines": {"mgx": ["AA"]},
                    "money": "month_end",
                }
            }
        },
        "people": [
            {"id": "ada", "name": "Ada", "role": "designer"},
            {"id": "dev", "name": "Bea", "role": "programmer"},
            {"id": "mo", "name": "Mo", "role": "designer"},
        ],
        "tasks": [
            {
                "id": "t-ok",
                "name": "AA-KEEP",
                "clientId": "acme",
                "line": "AA",
                "department": "MGX",
                "month": "2026-10",
                "studioStatus": "wip",
                "hours": 10,
                "assigneeId": "ada",
                "assigneeHours": 4,
                "programmerId": "dev",
                "programmerHours": 4,
                "motionId": "mo",
                "motionHours": 2,
            },
            {
                "id": "t-ghost-person",
                "name": "Ghost card",
                "clientId": "acme",
                "line": "ZZ",
                "department": "MGX",
                "month": "2026-10",
                "studioStatus": "weird",
                "hours": 5,
                "assigneeId": "gone",
                "programmerId": "dev",
                "programmerHours": 2,
                "motionId": "vanished",
                "motionHours": 1,
            },
            {
                "id": "t-orphan-cab",
                "name": "ORPHAN",
                "clientId": "deleted-cab",
                "line": "XX",
                "department": "MGX",
                "month": "2026-10",
                "studioStatus": "new",
                "hours": 1,
                "assigneeId": "ada",
            },
        ],
    }
    try:
        client_io.load_cabinets(db)
        shown = constructor_io.view(db, "acme", "2026-10")
        health = shown["integrity"]
        check("view carries integrity", health.get("adaptive") is True, str(health))
        missing_ids = {(row["orderId"], row["personId"], row["seat"]) for row in health["missingPeople"]}
        check(
            "missing people flagged on seats",
            ("t-ghost-person", "gone", "assignee") in missing_ids
            and ("t-ghost-person", "vanished", "md") in missing_ids,
            str(sorted(missing_ids)),
        )
        check(
            "undeclared place appears from order line",
            "acme:mgx:ZZ" in health["undeclaredPlaces"],
            str(health["undeclaredPlaces"]),
        )
        check(
            "undeclared conveyor appears from order status",
            "acme:mgx:weird" in health["undeclaredConveyors"],
            str(health["undeclaredConveyors"]),
        )
        check(
            "orphan cabinet order is reported",
            any(row["orderId"] == "t-orphan-cab" and row["cabinetId"] == "deleted-cab" for row in health["orphanOrders"]),
            str(health["orphanOrders"]),
        )
        check("integrity not ok while relations break", health["ok"] is False)

        ghost = next(row for row in shown["orders"] if row["id"] == "t-ghost-person")
        who = {row["personId"]: row for row in ghost["values"]["who"]}
        check("ghost assignee marked missing", who["gone"]["missing"] is True and who["gone"]["name"] == "")
        check("known DEV not missing", who["dev"]["missing"] is False and who["dev"]["name"] == "Bea")

        # Small change: drop DEV and MD from who → sync clears those seats.
        order = constructor_io.project_order(db["tasks"][0], "acme", constructor_io._people(db))
        order["values"]["who"] = [row for row in order["values"]["who"] if row["seat"] == "assignee"]
        constructor_io.apply_order_to_task(db["tasks"][0], order)
        check(
            "removed seats clear programmer/motion",
            db["tasks"][0]["programmerId"] == ""
            and db["tasks"][0]["motionId"] == ""
            and db["tasks"][0]["assigneeId"] == "ada",
            str(
                {
                    "programmerId": db["tasks"][0].get("programmerId"),
                    "motionId": db["tasks"][0].get("motionId"),
                    "assigneeId": db["tasks"][0].get("assigneeId"),
                }
            ),
        )

        # Missing people on sync: project marks missing, apply drops them.
        constructor_io.sync_task(db, db["tasks"][1])
        ghost_task = db["tasks"][1]
        check(
            "sync clears missing assignee and md",
            ghost_task.get("assigneeId") == ""
            and ghost_task.get("motionId") == ""
            and ghost_task.get("programmerId") == "dev",
            str(
                {
                    "assigneeId": ghost_task.get("assigneeId"),
                    "motionId": ghost_task.get("motionId"),
                    "programmerId": ghost_task.get("programmerId"),
                }
            ),
        )

        # Whole layer: add a line → declared place appears; remove → shelf gone.
        cab = constructor_io.save_cabinet(
            db,
            {
                "id": "acme",
                "label": "Acme",
                "directions": ["mgx"],
                "lines": {"mgx": ["AA", "BB"]},
                "money": "month_end",
            },
        )
        check("save_cabinet returns projected cabinet", cab.get("kind") == "cabinet" and cab.get("id") == "acme")
        n = constructor_io.sync_cabinet_orders(db, "acme")
        check("sync_cabinet_orders walks acme cards", n >= 2, str(n))
        with_bb = constructor_io.view(db, "acme", "2026-10")
        place_ids = [row["id"] for row in with_bb["places"]]
        check("added line BB is a declared place", "acme:mgx:BB" in place_ids, str(place_ids))
        check(
            "BB place is declared",
            any(row["id"] == "acme:mgx:BB" and row.get("declared") for row in with_bb["places"]),
            str(with_bb["places"]),
        )
        constructor_io.save_cabinet(
            db,
            {
                "id": "acme",
                "label": "Acme",
                "directions": ["mgx"],
                "lines": {"mgx": ["AA"]},
                "money": "month_end",
            },
        )
        constructor_io.sync_cabinet_orders(db, "acme")
        without_bb = constructor_io.view(db, "acme", "2026-10")
        place_ids = [row["id"] for row in without_bb["places"]]
        check("removed line BB drops declared place", "acme:mgx:BB" not in place_ids, str(place_ids))
        check(
            "AA order placeId stays coherent after line edit",
            any(row["id"] == "t-ok" and row.get("placeId") == "acme:mgx:AA" for row in without_bb["orders"]),
            str([(row["id"], row.get("placeId")) for row in without_bb["orders"]]),
        )

        # Whole layer: remove custom cabinet → places/conveyors gone; orphan remains.
        db["meta"]["clientCabinets"] = {}
        client_io.load_cabinets(db)
        after = constructor_io.integrity(db)
        check(
            "deleted cabinet leaves orphan orders",
            any(row["cabinetId"] == "acme" for row in after["orphanOrders"]),
            str(after["orphanOrders"]),
        )
        # Declared AA place vanishes with the cabinet; undeclared ZZ only when viewed.
        bare = constructor_io.view(db, "acme")
        check("removed cabinet view fails cleanly", bare.get("ok") is False, str(bare.get("error")))

        # Add person back → missing clears on next projection.
        db["people"].append({"id": "gone", "name": "Gone", "role": "designer"})
        db["tasks"][1]["assigneeId"] = "gone"
        db["tasks"][1]["motionId"] = ""
        healed = constructor_io.project_who(db["tasks"][1], constructor_io._people(db))
        check(
            "re-added person is no longer missing",
            any(row["personId"] == "gone" and row["missing"] is False and row["name"] == "Gone" for row in healed),
            str(healed),
        )
    finally:
        client_io._CABINETS = saved_cabs
        client_io.load_cabinets({"meta": {}})


def test_static_preview_pack_ships() -> None:
    pack_path = ROOT / "public" / "assets" / "preview-state.json"
    check("preview-state.json exists", pack_path.is_file())
    pack = json.loads(pack_path.read_text(encoding="utf-8"))
    check("preview pack marks preview mode", (pack.get("meta") or {}).get("preview") is True)
    check("preview pack has people", len(pack.get("people") or []) >= 1)
    check("preview pack has tasks", len(pack.get("tasks") or []) >= 1)
    roles = {str(p.get("role") or "") for p in pack.get("people") or []}
    clients = {
        str(p.get("clientId") or p.get("name") or "").lower()
        for p in pack.get("people") or []
        if p.get("role") == "client"
    }
    check("preview has Playtika client", "playtika" in clients)
    check("preview has art director", "art_director" in roles)
    check("preview has programmer", "programmer" in roles)
    scrub = json.dumps(pack.get("people") or [])
    check("preview people hide bank secrets", "bankCard" not in scrub and "iban" not in scrub)
    app = (ROOT / "public" / "assets" / "app.js").read_text(encoding="utf-8")
    check("boot opens static preview without API", "openStaticPreview" in app and "apiAlive()" in app)
    check("preview can switch seats", "switchPreviewSeat" in app and "previewSeatRoles" in app)
    check(
        "desk hop opens role menu then seat picker",
        "openDeskHopRolesMenu" in app and "openDeskHopMenu" in app and "deskHopTrigger" in app,
    )
    check("desk hop repairs removed seats", "repairDeskHopSeat" in app and "pruneDeskHopMemory" in app)
    html = (ROOT / "public" / "index.html").read_text(encoding="utf-8")
    check("desk hop lives in who rail", "deskHop" in html and "who-rail" in html and "paintDeskHop" in app)
    check("person strip removed from who box", "deskHopPeople" not in html)
    check("yellow preview banner removed from UI path", "preview-banner" not in (ROOT / "public" / "assets" / "board.css").read_text(encoding="utf-8"))


def test_constructor_writes_gate() -> None:
    saved = {
        k: os.environ[k]
        for k in ("LG_BOARD_MIRROR", "LG_BOARD_CANARY", "LG_BOARD_CONSTRUCTOR_WRITES")
        if k in os.environ
    }
    try:
        os.environ.pop("LG_BOARD_MIRROR", None)
        os.environ.pop("LG_BOARD_CANARY", None)
        os.environ.pop("LG_BOARD_CONSTRUCTOR_WRITES", None)
        check("live default: constructor writes off", board_env.constructor_writes() is False)
        check("live_constructor_writes helper off by default", board_env.live_constructor_writes() is False)
        check("live default: canary off", board_env.canary_on() is False)
        os.environ["LG_BOARD_CONSTRUCTOR_WRITES"] = "1"
        check("live canary flag enables writes", board_env.constructor_writes() is True)
        check("live_constructor_writes helper follows flag", board_env.live_constructor_writes() is True)
        check(
            "live+flag keeps Drive writable",
            board_env.drive_mutation("POST") is False and board_env.port() == board_env.LIVE_PORT,
        )
        unit = (ROOT / "deploy" / "lg-board.service").read_text(encoding="utf-8")
        upd = (ROOT / "deploy" / "update.sh").read_text(encoding="utf-8")
        check("live unit ships constructor writes flag", "LG_BOARD_CONSTRUCTOR_WRITES=1" in unit)
        check("update.sh installs lg-board.service", "lg-board.service" in upd and "daemon-reload" in upd)
        os.environ.pop("LG_BOARD_CONSTRUCTOR_WRITES", None)
        os.environ.pop("LG_BOARD_PORT", None)
        os.environ["LG_BOARD_CANARY"] = "1"
        check("canary desk enables writes", board_env.constructor_writes() is True)
        check("canary desk flagged", board_env.canary_on() is True)
        check("canary default port is 43161", board_env.port() == board_env.CANARY_PORT)
        os.environ.pop("LG_BOARD_CANARY", None)
        os.environ["LG_BOARD_MIRROR"] = "1"
        check("mirror always enables writes", board_env.constructor_writes() is True)
    finally:
        _restore_env(saved)


def test_mirror_writes_run_constructor_sync() -> None:
    src = (ROOT / "server.py").read_text(encoding="utf-8")
    helper = src.split("def _constructor_sync_task(", 1)
    check("constructor sync helper exists", len(helper) > 1)
    helper_body = helper[1].split("def ", 1)[0] if len(helper) > 1 else ""
    check("helper calls constructor sync", "constructor_io.sync_task(db, task)" in helper_body)
    check("helper gated on constructor_writes", "board_env.constructor_writes()" in helper_body)
    for route, label in (
        ("/api/tasks/update", "update"),
        ("/api/tasks/create", "create"),
        ("/api/tasks/comment", "comment"),
        ("/api/tasks/move-month", "move-month"),
        ("/api/parse-email", "parse-email"),
        ("/api/export-monday", "export-monday"),
        ("/api/excel/import", "excel-import"),
        ("/api/people/delete", "people-delete"),
    ):
        marker = f'if path == "{route}":'
        parts = src.split(marker, 1)
        check(f"constructor {label} route present", len(parts) > 1)
        chunk = parts[1].split("if path ==", 1)[0] if len(parts) > 1 else ""
        check(
            f"constructor {label} syncs via helper",
            "_constructor_sync_task" in chunk or "_constructor_sync_tasks" in chunk,
            chunk[-160:] if chunk else "empty chunk",
        )
    for route, label in (
        ("/api/clients/cabinets/save", "cabinets-save"),
        ("/api/clients/cabinets/archive", "cabinets-archive"),
    ):
        marker = f'if path == "{route}":'
        parts = src.split(marker, 1)
        check(f"constructor {label} route present", len(parts) > 1)
        chunk = parts[1].split("if path ==", 1)[0] if len(parts) > 1 else ""
        check(
            f"constructor {label} uses cabinet helpers",
            "constructor_io.save_cabinet" in chunk
            or "constructor_io.archive_cabinet" in chunk
            or "_constructor_sync_cabinet" in chunk,
            chunk[-200:] if chunk else "empty chunk",
        )
    check("constructor sync_cabinet helper exists", "def _constructor_sync_cabinet(" in src)


def test_pins_are_not_shipped_in_source() -> None:
    auth = (ROOT / "auth_io.py").read_text(encoding="utf-8")
    client = (ROOT / "client_io.py").read_text(encoding="utf-8")
    check("auth has no DEFAULT_PINS table", "DEFAULT_PINS" not in auth)
    check("client has no DEFAULT_PINS table", "DEFAULT_PINS" not in client)
    check("ensure_pins reads deploy overlay env", "BOARD_PINS_JSON" in auth)
    check(
        "BOARD_PINS_JSON overlay wins when set",
        "if pin:" in auth.split("def ensure_pins")[1].split("def write_pins")[0]
        and 'pins[key] = pin' in auth.split("def ensure_pins")[1].split("def write_pins")[0],
    )
    # Working desk PINs must not be baked into modules that ship with the app.
    for pin in ("3245", "1726", "4429", "3500", "3535", "4182"):
        check(f"auth_io does not embed {pin}", pin not in auth)
        check(f"client_io does not embed {pin}", pin not in client)
    portal = (ROOT / "tools" / "test_portal.py").read_text(encoding="utf-8")
    check(
        "portal tests load TL PIN from secrets",
        '"pin": _desk_pins()["tl"]' in portal and '"pin": "2026"' not in portal,
    )
    import auth_io

    auth_io.clear_login_fails("test-throttle")
    for _ in range(auth_io.LOGIN_MAX_FAILS):
        auth_io.note_login_fail("test-throttle")
    check("login lockout engages after max fails", bool(auth_io.login_blocked("test-throttle")))
    auth_io.clear_login_fails("test-throttle")
    check("login lockout clears", auth_io.login_blocked("test-throttle") == "")


def test_route_is_read_only() -> None:
    src = (ROOT / "server.py").read_text(encoding="utf-8")
    chunk = src.split('if path == "/api/constructor":', 1)[1].split("if path ==", 1)[0]
    check("constructor route exists", "constructor_io.view" in chunk)
    check("constructor route does not save", "save_db" not in chunk, chunk[-180:])
    sample = src.split('if path == "/api/constructor/sample":', 1)[1].split("if path ==", 1)[0]
    check("sample route is the seed pack", "constructor_io.sample_pack" in sample and "peek_db" not in sample and "save_db" not in sample)


def test_mirror_guard() -> None:
    saved_env = {k: os.environ[k] for k in ("LG_BOARD_MIRROR", "LG_BOARD_PORT", "LG_BOARD_DB") if k in os.environ}
    saved_root = board_env.ROOT
    try:
        os.environ["LG_BOARD_MIRROR"] = "1"
        os.environ.pop("LG_BOARD_PORT", None)
        os.environ.pop("LG_BOARD_DB", None)
        check("mirror port is 43151", board_env.port() == board_env.MIRROR_PORT, str(board_env.port()))
        check("mirror bind is loopback", board_env.bind_host() == "127.0.0.1")
        check("version can say mirror", server.combat_status().get("mirror") is True)
        os.environ["LG_BOARD_PORT"] = "43141"
        try:
            board_env.port()
            check("mirror cannot take 43141", False, "port() returned")
        except SystemExit as e:
            check("mirror cannot take 43141", "43141" in str(e), str(e))
        os.environ.pop("LG_BOARD_PORT", None)

        board_env.ROOT = Path("/home/ubuntu/lg-board")
        try:
            board_env.assert_mirror_isolated()
            check("mirror refuses the live tree", False, "no exit")
        except SystemExit as e:
            check("mirror refuses the live tree", "lg-board" in str(e), str(e))

        board_env.ROOT = Path("/home/ubuntu/lg-board-mirror")
        os.environ["LG_BOARD_DB"] = "/home/ubuntu/lg-board/data/db.json"
        try:
            board_env.assert_mirror_isolated()
            check("mirror refuses the live db path", False, "no exit")
        except SystemExit as e:
            check("mirror refuses the live db path", "live desk" in str(e), str(e))

        os.environ["LG_BOARD_DB"] = "/home/ubuntu/lg-board-mirror/data/db.json"
        try:
            board_env.assert_mirror_isolated()
            check("mirror accepts its own tree", True)
        except SystemExit as e:
            check("mirror accepts its own tree", False, str(e))

        called = {"n": 0}
        orig = drive_io._host_conn

        def boom(*_a, **_k):
            called["n"] += 1
            raise AssertionError("network")

        drive_io._host_conn = boom
        try:
            try:
                drive_io._http("www.googleapis.com", "POST", "/drive/v3/files", {}, b"{}")
                check("Drive POST is refused", False, "no error")
            except drive_io.DriveError as e:
                check("Drive POST is refused", "read-only" in str(e).lower(), str(e))
            check("Drive POST opens no socket", called["n"] == 0, str(called))
            try:
                drive_io._http("www.googleapis.com", "GET", "/drive/v3/files", {}, None)
                check("Drive GET is not a write", False, "returned")
            except AssertionError:
                check("Drive GET is not a write", True)
            except drive_io.DriveError as e:
                check("Drive GET is not a write", "read-only" not in str(e), str(e))
        finally:
            drive_io._host_conn = orig

        try:
            drive_sync.upload_media("file", b"abc", "text/plain")
            check("Drive upload is refused", False, "no error")
        except drive_sync.DriveSyncError as e:
            check("Drive upload is refused", "read-only" in str(e), str(e))
        try:
            drive_sync._trash_drive_file("token", "file")
            check("Drive trash is refused", False, "no error")
        except drive_sync.DriveSyncError as e:
            check("Drive trash is refused", "read-only" in str(e), str(e))

        os.environ["LG_BOARD_MIRROR"] = "1"
        shown = constructor_io.view({"meta": {}, "tasks": []}, "superplay")
        check("mirror cabinet drive mode is read", shown["cabinet"]["drive"]["mode"] == "read")
        books = drive_sync.push_workbooks()
        backup = drive_sync.push_board_backup()
        check(
            "workbook push is skipped",
            books.get("skipped") is True and "read-only" in str(books.get("reason")),
            str(books),
        )
        check(
            "board backup push is skipped",
            backup.get("skipped") is True and "read-only" in str(backup.get("reason")),
            str(backup),
        )
    finally:
        board_env.ROOT = saved_root
        _restore_env(saved_env)
        client_io.load_cabinets({"meta": {}})
        check("env restored, not a mirror", board_env.mirror_on() is False)


def main() -> int:
    print("Constructor")
    for fn in (
        test_live_defaults,
        test_cabinets_and_orders,
        test_fields,
        test_model_adaptivity,
        test_blueprints,
        test_sync_preserves_live_only_fields,
        test_sync_preserves_length_hours_and_dev_help,
        test_sync_task_matches_roundtrip,
        test_order_roundtrip_keeps_live_card,
        test_custom_cabinet,
        test_seed_orders_match_cards,
        test_sample_pack_hides_secrets,
        test_mirror_login_door_is_gated,
        test_finance_desk_hop,
        test_static_preview_pack_ships,
        test_constructor_writes_gate,
        test_mirror_writes_run_constructor_sync,
        test_pins_are_not_shipped_in_source,
        test_route_is_read_only,
        test_mirror_guard,
    ):
        try:
            fn()
        except Exception:
            import traceback

            check(fn.__name__, False, traceback.format_exc()[-500:])
    print(f"\n{PASS} passed, {FAIL} failed")
    if ERRORS:
        print("\n".join(ERRORS))
    return 1 if FAIL else 0


if __name__ == "__main__":
    raise SystemExit(main())
