"""Create MGX project folders + brief Docs in the live month DD / DX / DS folders."""
from __future__ import annotations

import http.client
import json
import os
import re
import threading
import time
import urllib.parse
from datetime import datetime
from pathlib import Path

import board_env

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
CACHE_PATH = DATA / "drive_cache.json"
PACKS_PATH = DATA / "drive_packs.json"
TOKEN_PATH = DATA / "secrets" / "google_drive_token.txt"

FOLDER_MIME = "application/vnd.google-apps.folder"
DOC_MIME = "application/vnd.google-apps.document"
FOLDER_ID_RE = re.compile(r"(?:/folders/|open\?id=)([a-zA-Z0-9_-]+)")
DRIVE_FOLDER_URL_RE = re.compile(
    r"https://drive\.google\.com/(?:drive/folders/|open\?id=)[a-zA-Z0-9_-]+",
    re.I,
)
WORK_LABEL_RE = re.compile(
    r"(?:working folder|робоча папка|pls work here|please work here|work here|pls work)"
    r"[:\s\-]*[^\n]{0,60}?\n?\s*"
    r"(https://drive\.google\.com/(?:drive/folders/|open\?id=)[a-zA-Z0-9_-]+)",
    re.I,
)
API = "https://www.googleapis.com/drive/v3"
DRIVE_HOST = "www.googleapis.com"
DOCS_HOST = "docs.googleapis.com"
HTTP_TIMEOUT = 20
_TLS = threading.local()
_LAST_BRIEF: dict[str, str] = {}
_LOCKS_GUARD = threading.Lock()
_PACK_LOCKS: dict[str, threading.Lock] = {}
_FOLDER_LOCKS: dict[tuple[str, str], threading.Lock] = {}
_CREATED_FOLDERS: dict[tuple[str, str], str] = {}


def _named_lock(bag: dict, key) -> threading.Lock:
    with _LOCKS_GUARD:
        lock = bag.get(key)
        if lock is None:
            lock = threading.Lock()
            bag[key] = lock
        return lock


def _pack_lock(name: str) -> threading.Lock:
    return _named_lock(_PACK_LOCKS, str(name or "").strip().lower())


def _folder_lock(parent_id: str, title: str) -> threading.Lock:
    return _named_lock(_FOLDER_LOCKS, (parent_id, title))


class DriveError(RuntimeError):
    pass


def normalize_folder_url(url: str) -> str:
    fid = folder_id_from_url(url)
    return folder_url(fid) if fid else ""


def client_folder_from_brief(brief: str) -> str:
    """Working folder labeled in the brief — never the first source-asset URL."""
    text = brief or ""
    labeled = WORK_LABEL_RE.search(text)
    if labeled:
        return normalize_folder_url(labeled.group(1))
    return ""


def work_folder(task: dict) -> str:
    """Where the performer puts files: labeled Working folder, else folderUrl."""
    return client_folder_from_brief(task.get("brief") or "") or str(task.get("folderUrl") or "").strip()


def apply_work_folder(task: dict) -> str:
    client = client_folder_from_brief(task.get("brief") or "")
    if client:
        task["folderUrl"] = client
    return work_folder(task)


def folder_id_from_url(url: str) -> str:
    m = FOLDER_ID_RE.search(url or "")
    return m.group(1) if m else ""


def folder_url(fid: str) -> str:
    return f"https://drive.google.com/drive/folders/{fid}"


def file_url(fid: str) -> str:
    return f"https://drive.google.com/file/d/{fid}/view"


def doc_url(fid: str) -> str:
    return f"https://docs.google.com/document/d/{fid}/edit"


def month_folder_name(ym: str) -> str:
    y, m = [int(x) for x in ym.split("-")]
    label = datetime(y, m, 1).strftime("%B")
    return f"{m:02d}_{label}"


def drive_token() -> str:
    env = (os.environ.get("LG_DRIVE_TOKEN") or os.environ.get("GOOGLE_DRIVE_TOKEN") or "").strip()
    if env:
        return env
    if TOKEN_PATH.exists():
        raw = TOKEN_PATH.read_text(encoding="utf-8").strip()
        if raw and not raw.startswith("{"):
            return raw
    try:
        import drive_sync

        return drive_sync.access_token()
    except Exception:
        return ""


def _load_cache() -> dict:
    if not CACHE_PATH.exists():
        return {"byName": {}}
    try:
        return json.loads(CACHE_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {"byName": {}}


def _save_cache(cache: dict) -> None:
    DATA.mkdir(exist_ok=True)
    CACHE_PATH.write_text(json.dumps(cache, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def remember(name: str, folder_id: str, doc_id: str) -> dict:
    cache = _load_cache()
    pack = {
        "folderId": folder_id,
        "docId": doc_id,
        "folderUrl": folder_url(folder_id),
        "docUrl": doc_url(doc_id),
    }
    cache.setdefault("byName", {})[name] = pack
    _save_cache(cache)
    return pack


def _load_packs() -> dict:
    if not PACKS_PATH.exists():
        return {"byName": {}}
    try:
        return json.loads(PACKS_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {"byName": {}}


def cached_pack(name: str) -> dict | None:
    for store in (_load_cache(), _load_packs()):
        pack = (store.get("byName") or {}).get(name)
        if pack and pack.get("folderUrl") and pack.get("docUrl"):
            return pack
    return None


def attach_cached_packs(db: dict) -> bool:
    """Fill empty folder/doc URLs from the local Drive cache (e.g. after a git pull)."""
    token = drive_token()
    changed = False
    for task in db.get("tasks") or []:
        if task.get("folderUrl") and task.get("docUrl"):
            continue
        hit = cached_pack(str(task.get("name") or "").strip())
        if not hit:
            continue
        fid = str(hit.get("folderId") or "") or folder_id_from_url(str(hit.get("folderUrl") or ""))
        if token and fid:
            meta = _file_state(token, fid)
            if not meta.get("id") or meta.get("trashed"):
                continue
        task["folderUrl"] = hit["folderUrl"]
        task["docUrl"] = hit["docUrl"]
        changed = True
    return changed


def _headers(token: str, extra: dict | None = None) -> dict:
    h = {"Authorization": f"Bearer {token}", "Connection": "keep-alive"}
    if extra:
        h.update(extra)
    return h


def _host_conn(host: str) -> http.client.HTTPSConnection:
    bag = getattr(_TLS, "conns", None)
    if bag is None:
        bag = {}
        _TLS.conns = bag
    conn = bag.get(host)
    if conn is None:
        conn = http.client.HTTPSConnection(host, timeout=HTTP_TIMEOUT)
        bag[host] = conn
    return conn


def _drop_conn(host: str) -> None:
    bag = getattr(_TLS, "conns", None) or {}
    conn = bag.pop(host, None)
    if conn is None:
        return
    try:
        conn.close()
    except OSError:
        pass


def _refuse_mirror_write(method: str) -> None:
    if board_env.drive_mutation(method):
        raise DriveError("mirror/canary is Drive read-only")


def _http(host: str, method: str, path: str, headers: dict, body: bytes | None = None) -> tuple[int, str]:
    _refuse_mirror_write(method)
    last_err: Exception | None = None
    for _ in range(2):
        try:
            conn = _host_conn(host)
            conn.request(method, path, body=body, headers=headers)
            res = conn.getresponse()
            raw = res.read().decode("utf-8", errors="replace")
            return res.status, raw
        except (http.client.HTTPException, OSError, TimeoutError) as e:
            last_err = e
            _drop_conn(host)
    raise DriveError(f"Drive HTTP failed: {last_err}") from last_err


def _api(token: str, method: str, path: str, query: dict | None = None, body: dict | None = None) -> dict:
    q = {"supportsAllDrives": "true"}
    if query:
        q.update(query)
    loc = f"/drive/v3/{path}?" + urllib.parse.urlencode(q)
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = _headers(token, {"Content-Type": "application/json"} if data is not None else None)
    status, raw = _http(DRIVE_HOST, method, loc, headers, data)
    if status >= 400:
        raise DriveError(f"Drive API {status}: {raw[:300]}")
    return json.loads(raw) if raw else {}


def _find_child(token: str, parent_id: str, title: str, mime: str | None = None) -> dict | None:
    safe = title.replace("\\", "\\\\").replace("'", "\\'")
    q = f"name = '{safe}' and '{parent_id}' in parents and trashed = false"
    if mime:
        q += f" and mimeType = '{mime}'"
    out = _api(
        token,
        "GET",
        "files",
        query={
            "q": q,
            "fields": "files(id,name,mimeType,webViewLink,size)",
            "pageSize": "10",
            "includeItemsFromAllDrives": "true",
        },
    )
    files = out.get("files") or []
    return files[0] if files else None


def _list_children(token: str, parent_id: str, mime: str | None = None, page_size: int = 100) -> list[dict]:
    parent_id = str(parent_id or "").strip()
    if not parent_id:
        return []
    q = f"'{parent_id}' in parents and trashed = false"
    if mime:
        q += f" and mimeType = '{mime}'"
    out = _api(
        token,
        "GET",
        "files",
        query={
            "q": q,
            "fields": "files(id,name,mimeType,webViewLink,size)",
            "pageSize": str(max(1, min(int(page_size or 100), 200))),
            "includeItemsFromAllDrives": "true",
        },
    )
    return list(out.get("files") or [])


def _find_brief_doc(token: str, parent_id: str, title: str) -> dict | None:
    """Reuse the project brief Doc — never spawn a second empty one in the same pack."""
    title = str(title or "").strip()
    found = _find_child(token, parent_id, title, DOC_MIME)
    if found:
        return found
    docs = _list_children(token, parent_id, DOC_MIME, page_size=50)
    if not docs:
        return None
    fold = title.casefold()
    for row in docs:
        if str(row.get("name") or "").strip().casefold() == fold:
            return row
    if len(docs) == 1:
        return docs[0]
    return None


def find_reusable_card_file(
    parent_id: str,
    original_name: str,
    preferred_name: str = "",
    size: int = 0,
) -> dict | None:
    """If the pack already has this file, link it — do not upload a twin."""
    token = drive_token()
    parent_id = str(parent_id or "").strip()
    if not token or not parent_id:
        return None
    names: list[str] = []
    for raw in (original_name, preferred_name):
        text = str(raw or "").strip()
        if text and text not in names:
            names.append(text)
    if not names:
        return None
    want_size = int(size or 0)
    hits: list[dict] = []
    for title in names:
        found = _find_child(token, parent_id, title)
        if found:
            hits.append(found)
    if not hits:
        fold_names = {n.casefold() for n in names}
        for row in _list_children(token, parent_id, page_size=100):
            if str(row.get("mimeType") or "") == FOLDER_MIME:
                continue
            if str(row.get("name") or "").strip().casefold() in fold_names:
                hits.append(row)
    if not hits:
        return None
    if want_size > 0:
        sized = []
        for row in hits:
            try:
                n = int(str(row.get("size") or "0").strip() or 0)
            except (TypeError, ValueError):
                n = 0
            if n == want_size:
                sized.append(row)
        if sized:
            hits = sized
    row = hits[0]
    fid = str(row.get("id") or "").strip()
    if not fid:
        return None
    try:
        got_size = int(str(row.get("size") or "0").strip() or 0)
    except (TypeError, ValueError):
        got_size = want_size
    return {
        "id": fid,
        "name": str(row.get("name") or names[0]),
        "url": str(row.get("webViewLink") or "") or file_url(fid),
        "size": got_size or want_size,
        "existing": True,
    }


def _prev_ym(ym: str) -> str:
    try:
        y, m = [int(x) for x in str(ym).split("-")[:2]]
    except (TypeError, ValueError):
        return ""
    m -= 1
    if m == 0:
        y -= 1
        m = 12
    return f"{y:04d}-{m:02d}"


def _file_state(token: str, fid: str) -> dict:
    if not fid:
        return {}
    try:
        return _api(
            token,
            "GET",
            f"files/{fid}",
            query={"fields": "id,name,trashed,parents,webViewLink"},
        )
    except DriveError:
        return {}


def _place_folder(token: str, fid: str, new_parent: str) -> dict:
    """Untrash if needed and put the folder under new_parent. Same Drive id, so card links keep working."""
    meta = _file_state(token, fid)
    if not meta.get("id"):
        return {}
    body = {}
    if meta.get("trashed"):
        body["trashed"] = False
    query: dict[str, str] = {}
    parents = [str(p) for p in (meta.get("parents") or [])]
    if new_parent and new_parent not in parents:
        query["addParents"] = new_parent
        drop = parents[0] if parents else ""
        if drop and drop != new_parent:
            query["removeParents"] = drop
    if body or query:
        _api(token, "PATCH", f"files/{fid}", query=query or None, body=body or {})
        meta = _file_state(token, fid)
    if meta.get("trashed"):
        return {}
    return meta


def _task_folder_candidates(name: str, task: dict | None = None) -> list[str]:
    ids: list[str] = []
    for fid in (
        _folder_id_from_pack(name),
        studio_pack_folder_id(task or {"name": name}),
        folder_id_from_url(str((task or {}).get("folderUrl") or "")),
    ):
        if fid and fid not in ids:
            ids.append(fid)
    return ids


def _ensure_folder(token: str, parent_id: str, title: str) -> tuple[str, bool]:
    """One folder per parent+name. Create and ensure used to race and make twins."""
    key = (str(parent_id or ""), str(title or ""))
    with _folder_lock(*key):
        local = _CREATED_FOLDERS.get(key)
        if local:
            return local, False
        found = _find_child(token, parent_id, title, FOLDER_MIME)
        if found:
            fid = str(found["id"])
            _CREATED_FOLDERS[key] = fid
            return fid, False
        created = _api(
            token,
            "POST",
            "files",
            query={"fields": "id,webViewLink"},
            body={"name": title, "mimeType": FOLDER_MIME, "parents": [parent_id]},
        )
        fid = str(created.get("id") or "")
        if not fid:
            raise DriveError(f"Drive did not return an id for folder {title}")
        again = _find_child(token, parent_id, title, FOLDER_MIME)
        if again and str(again.get("id") or "") and str(again["id"]) != fid:
            # Listing caught a twin from a previous race — keep the older one.
            try:
                _trash_file(token, fid)
            except DriveError:
                pass
            fid = str(again["id"])
            _CREATED_FOLDERS[key] = fid
            return fid, False
        _CREATED_FOLDERS[key] = fid
        return fid, True


def _mkdir(token: str, parent_id: str, title: str) -> str:
    fid, _ = _ensure_folder(token, parent_id, title)
    return fid


_DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
_PDF_MIME = "application/pdf"


def _http_upload(method: str, path: str, headers: dict, body: bytes) -> tuple[int, str]:
    _refuse_mirror_write(method)
    conn = http.client.HTTPSConnection(DRIVE_HOST, timeout=90)
    try:
        conn.request(method, path, body=body, headers=headers)
        res = conn.getresponse()
        raw = res.read().decode("utf-8", errors="replace")
        return res.status, raw
    except (http.client.HTTPException, OSError, TimeoutError) as e:
        raise DriveError(f"Drive upload failed: {e}") from e
    finally:
        try:
            conn.close()
        except OSError:
            pass


VIDEO_CHUNK = 8 * 1024 * 1024  # Drive resumable chunks must be a multiple of 256 KiB.


def unique_child_name(token: str, parent_id: str, name: str) -> str:
    """Keep the original name when free; otherwise stem_02.ext in that folder."""
    raw = str(name or "clip.mp4").strip() or "clip.mp4"
    if not _find_child(token, parent_id, raw):
        return raw
    stem, ext = os.path.splitext(raw)
    stem = stem or "clip"
    ext = ext or ".mp4"
    for i in range(2, 80):
        cand = f"{stem}_{i:02d}{ext}"
        if not _find_child(token, parent_id, cand):
            return cand
    return f"{stem}_{int(time.time())}{ext}"


def start_card_session(parent_id: str, name: str, mime: str, size: int) -> dict:
    """Open a Drive resumable session. The browser PUTs the bytes; the board never sees the file."""
    token = drive_token()
    if not token:
        raise DriveError("Drive is not connected on this server")
    parent_id = str(parent_id or "").strip()
    if not parent_id:
        raise DriveError("task has no Drive folder")
    size = int(size or 0)
    if size <= 0:
        raise DriveError("file is empty")
    final_name = unique_child_name(token, parent_id, name)
    session = _start_resumable(token, parent_id, final_name, mime or "application/octet-stream", size)
    return {"sessionUrl": session, "name": final_name}


def card_file_meta(file_id: str) -> dict:
    token = drive_token()
    fid = str(file_id or "").strip()
    if not token:
        raise DriveError("Drive is not connected on this server")
    if not fid:
        raise DriveError("Drive file missing")
    return _api(
        token,
        "GET",
        f"files/{fid}",
        {"fields": "id,name,webViewLink,parents,size,mimeType"},
    )


def _start_resumable(token: str, parent_id: str, name: str, mime: str, size: int) -> str:
    _refuse_mirror_write("POST")
    meta = json.dumps({"name": name, "parents": [parent_id]}).encode("utf-8")
    path = (
        "/upload/drive/v3/files?uploadType=resumable&supportsAllDrives=true"
        "&fields=id,name,webViewLink"
    )
    headers = _headers(
        token,
        {
            "Content-Type": "application/json; charset=UTF-8",
            "Content-Length": str(len(meta)),
            "X-Upload-Content-Type": mime or "video/mp4",
            "X-Upload-Content-Length": str(int(size)),
        },
    )
    conn = http.client.HTTPSConnection(DRIVE_HOST, timeout=60)
    try:
        conn.request("POST", path, body=meta, headers=headers)
        res = conn.getresponse()
        raw = res.read().decode("utf-8", errors="replace")
        if res.status >= 400:
            raise DriveError(f"Drive API {res.status}: {raw[:300]}")
        loc = res.getheader("Location") or ""
        if not loc:
            raise DriveError("Drive did not start a resumable upload")
        return loc
    except (http.client.HTTPException, OSError, TimeoutError) as e:
        raise DriveError(f"Drive upload failed: {e}") from e
    finally:
        try:
            conn.close()
        except OSError:
            pass


def _put_resumable_chunk(session_url: str, token: str, blob: bytes, start: int, total: int) -> tuple[int, str]:
    _refuse_mirror_write("PUT")
    parsed = urllib.parse.urlparse(session_url)
    end = start + len(blob) - 1
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Length": str(len(blob)),
        "Content-Range": f"bytes {start}-{end}/{int(total)}",
        "Content-Type": "application/octet-stream",
    }
    host = parsed.hostname or DRIVE_HOST
    path = parsed.path + (f"?{parsed.query}" if parsed.query else "")
    conn = http.client.HTTPSConnection(host, timeout=180)
    try:
        conn.request("PUT", path, body=blob, headers=headers)
        res = conn.getresponse()
        raw = res.read().decode("utf-8", errors="replace")
        return res.status, raw
    except (http.client.HTTPException, OSError, TimeoutError) as e:
        raise DriveError(f"Drive upload failed: {e}") from e
    finally:
        try:
            conn.close()
        except OSError:
            pass


def upload_card_video(parent_id: str, name: str, mime: str, size: int, reader, on_progress=None) -> dict:
    """Stream a video into the task folder. The board does not keep the file."""
    token = drive_token()
    if not token:
        raise DriveError("Drive is not connected on this server")
    parent_id = str(parent_id or "").strip()
    if not parent_id:
        raise DriveError("task has no Drive folder")
    size = int(size or 0)
    if size <= 0:
        raise DriveError("video is empty")
    final_name = unique_child_name(token, parent_id, name)
    session = _start_resumable(token, parent_id, final_name, mime or "video/mp4", size)
    sent = 0
    last = {}
    while sent < size:
        want = min(VIDEO_CHUNK, size - sent)
        chunk = reader.read(want)
        if not chunk:
            raise DriveError("upload ended before the file finished")
        if on_progress:
            on_progress(sent + len(chunk), size)
        status, raw = _put_resumable_chunk(session, token, chunk, sent, size)
        sent += len(chunk)
        if on_progress:
            on_progress(sent, size)
        if status in {200, 201}:
            try:
                last = json.loads(raw) if raw else {}
            except json.JSONDecodeError:
                last = {}
            break
        if status != 308:
            raise DriveError(f"Drive API {status}: {raw[:300]}")
    fid = str(last.get("id") or "")
    if not fid:
        raise DriveError("Drive did not return a file id")
    return {
        "id": fid,
        "name": last.get("name") or final_name,
        "url": last.get("webViewLink") or file_url(fid),
    }


def trash_card_video(file_id: str) -> None:
    token = drive_token()
    fid = str(file_id or "").strip()
    if not token or not fid:
        return
    _trash_file(token, fid)


def trash_file(file_id: str) -> bool:
    """Move a Drive file to trash. Returns True when a trash/delete call was made."""
    token = drive_token()
    fid = str(file_id or "").strip()
    if not token or not fid:
        return False
    _trash_file(token, fid)
    return True


def _upload_file(token: str, parent_id: str, name: str, blob: bytes, mime: str) -> dict:
    if not blob:
        raise DriveError(f"{name} is empty")
    found = _find_child(token, parent_id, name)
    if found:
        loc = (
            f"/upload/drive/v3/files/{found['id']}"
            f"?uploadType=media&supportsAllDrives=true&fields=id,name,webViewLink"
        )
        headers = _headers(token, {"Content-Type": mime, "Content-Length": str(len(blob))})
        status, raw = _http_upload("PATCH", loc, headers, blob)
        if status >= 400:
            raise DriveError(f"Drive API {status}: {raw[:300]}")
        out = json.loads(raw) if raw else {}
        fid = str(out.get("id") or found["id"])
        return {
            "id": fid,
            "name": name,
            "updated": True,
            "url": out.get("webViewLink") or file_url(fid),
        }
    boundary = f"lgboard{os.urandom(8).hex()}"
    meta = json.dumps({"name": name, "parents": [parent_id]})
    body = (
        f"--{boundary}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n{meta}\r\n"
        f"--{boundary}\r\nContent-Type: {mime}\r\n\r\n"
    ).encode("utf-8") + blob + f"\r\n--{boundary}--\r\n".encode("utf-8")
    loc = "/upload/drive/v3/files?uploadType=multipart&supportsAllDrives=true&fields=id,name,webViewLink"
    headers = _headers(
        token,
        {
            "Content-Type": f"multipart/related; boundary={boundary}",
            "Content-Length": str(len(body)),
        },
    )
    status, raw = _http_upload("POST", loc, headers, body)
    if status >= 400:
        raise DriveError(f"Drive API {status}: {raw[:300]}")
    out = json.loads(raw) if raw else {}
    fid = str(out.get("id") or "")
    if not fid:
        raise DriveError(f"Drive did not return an id for {name}")
    return {
        "id": fid,
        "name": name,
        "updated": False,
        "url": out.get("webViewLink") or file_url(fid),
    }


def upload_bytes(parent_id: str, name: str, blob: bytes, mime: str) -> dict:
    """Small file into a Drive folder (comment note + shots)."""
    token = drive_token()
    if not token:
        raise DriveError("Drive is not connected on this server")
    parent_id = str(parent_id or "").strip()
    if not parent_id:
        raise DriveError("task has no Drive folder")
    return _upload_file(token, parent_id, str(name or "file").strip() or "file", blob, mime or "application/octet-stream")


def ensure_comments_folder(task: dict) -> dict:
    """Studio task folder / Comments. Not the client working folder."""
    parent = studio_pack_folder_id(task)
    if not parent:
        raise DriveError("task has no Drive folder")
    token = drive_token()
    if not token:
        raise DriveError("Drive is not connected on this server")
    fid, _ = _ensure_folder(token, parent, "Comments")
    url = folder_url(fid)
    task["commentsFolderId"] = fid
    task["commentsFolderUrl"] = url
    return {"id": fid, "url": url}


def comment_slot_title(index: int, loop: str = "") -> str:
    label = f"{int(index):02d}"
    key = str(loop or "").strip().lower()
    if key in {"both", "art/html", "art+html"}:
        return f"{label} Art-HTML"
    if key == "html":
        return f"{label} HTML"
    if key == "art":
        return f"{label} Art"
    return label


def ensure_comment_slot(task: dict, index: int, loop: str = "") -> dict:
    """Comments/01 Art, Comments/02 HTML, … one folder per client note."""
    comments = ensure_comments_folder(task)
    token = drive_token()
    title = comment_slot_title(index, loop)
    fid, _ = _ensure_folder(token, comments["id"], title)
    return {"id": fid, "url": folder_url(fid), "index": int(index), "name": title}


def _forget_created_folder(fid: str = "", parent_id: str = "", title: str = "") -> None:
    fid = str(fid or "")
    parent_id = str(parent_id or "")
    title = str(title or "")
    with _LOCKS_GUARD:
        if parent_id or title:
            _CREATED_FOLDERS.pop((parent_id, title), None)
        if fid:
            for key, value in list(_CREATED_FOLDERS.items()):
                if value == fid:
                    _CREATED_FOLDERS.pop(key, None)


def _comment_drive_index(comment: dict | None) -> int:
    try:
        return int((comment or {}).get("driveIndex") or 0)
    except (TypeError, ValueError):
        return 0


def drop_comment_from_drive(task: dict | None, comment: dict | None) -> str | None:
    """Trash Comments/01 for this note. Last Drive note also trashes Comments."""
    task = task or {}
    comment = comment or {}
    token = drive_token()
    if not token:
        return None
    parent = studio_pack_folder_id(task)
    comments_id = str(task.get("commentsFolderId") or "").strip()
    if not comments_id and parent:
        found = _find_child(token, parent, "Comments", FOLDER_MIME)
        comments_id = str((found or {}).get("id") or "")
    slot_id = str(comment.get("folderId") or "").strip()
    idx = _comment_drive_index(comment)
    label = f"{idx:02d}" if idx else ""
    loop = str(comment.get("loop") or "").strip().lower()
    titles = []
    if idx:
        titles.append(comment_slot_title(idx, loop))
        titles.extend([f"{label} Art", f"{label} HTML", label])
    if not slot_id and comments_id:
        seen = set()
        for title in titles:
            if not title or title in seen:
                continue
            seen.add(title)
            found = _find_child(token, comments_id, title, FOLDER_MIME)
            slot_id = str((found or {}).get("id") or "")
            if slot_id:
                label = title
                break
    try:
        if slot_id:
            _trash_file(token, slot_id)
            _forget_created_folder(slot_id, comments_id, label)
            for title in titles:
                _forget_created_folder("", comments_id, title)
        keep = [
            row
            for row in (task.get("comments") or [])
            if isinstance(row, dict) and (row.get("folderId") or _comment_drive_index(row))
        ]
        if keep:
            return None
        if comments_id:
            _trash_file(token, comments_id)
            _forget_created_folder(comments_id, parent, "Comments")
        task.pop("commentsFolderId", None)
        task.pop("commentsFolderUrl", None)
        return None
    except DriveError as e:
        return str(e)


def _list_slotomania_money_files(
    root_key: str,
    *,
    skip_substrings: tuple[str, ...] = (),
    exts: tuple[str, ...] = (".pdf", ".docx", ".doc"),
) -> list[dict]:
    """Money files under a Slotomania LLC folder root. Empty when Drive is off."""
    token = drive_token()
    if not token:
        return []
    import drive_sync

    parent = str((drive_sync.roots() or {}).get(root_key) or "").strip()
    if not parent:
        return []
    rows = []
    for row in _list_children(token, parent, page_size=200):
        name = str(row.get("name") or "").strip()
        low = name.lower()
        if not any(low.endswith(ext) for ext in exts):
            continue
        if any(bit in low for bit in skip_substrings):
            continue
        rows.append(
            {
                "id": str(row.get("id") or ""),
                "name": name,
                "mimeType": str(row.get("mimeType") or ""),
                "webViewLink": str(row.get("webViewLink") or ""),
                "size": row.get("size"),
            }
        )
    return rows


def list_slotomania_invoices() -> list[dict]:
    """Files in LLC Slotomania invoice folder (PDF / Word). Empty when Drive is off."""
    return _list_slotomania_money_files("slotomaniaInvoice", skip_substrings=("how to invoice",))


def list_slotomania_quotes() -> list[dict]:
    """Files in LLC/docs/_clients/SLOTOMANIA/quote (PDF / Excel). Empty when Drive is off."""
    return _list_slotomania_money_files(
        "slotomaniaQuote",
        exts=(".pdf", ".docx", ".doc", ".xlsx", ".xls"),
    )


def ensure_invoice_month_folder(ym: str, direction: str = "mgx") -> dict:
    """LLC/docs/_clients/SUPERPLAY/invoice/MGX|Playable / 10_October."""
    token = drive_token()
    if not token:
        raise DriveError("Drive is not connected on this server")
    import drive_sync

    cfg = drive_sync.roots() or {}
    playable = str(direction or "").lower().startswith("play")
    key = "playableInvoices" if playable else "mgxInvoices"
    parent = str(cfg.get(key) or "")
    folder_name = "Playable" if playable else "MGX"
    if not parent:
        raise DriveError(f"{folder_name} invoice folder is not configured")
    title = month_folder_name(ym)
    folder_id, created = _ensure_folder(token, parent, title)
    return {
        "ok": True,
        "folderId": folder_id,
        "folderUrl": folder_url(folder_id),
        "folder": title,
        "created": created,
        "direction": "playables" if playable else "mgx",
        "path": f"LLC/docs/_clients/SUPERPLAY/invoice/{folder_name}/{title}",
    }


def publish_invoices(ym: str, files: list[tuple[str, bytes]], direction: str = "mgx") -> dict:
    """Write Word + PDF into the live Superplay invoice month folder for that direction."""
    pack = ensure_invoice_month_folder(ym, direction)
    token = drive_token()
    uploaded = []
    for name, blob in files:
        if not name or not blob:
            continue
        mime = _PDF_MIME if str(name).lower().endswith(".pdf") else _DOCX_MIME
        uploaded.append(_upload_file(token, pack["folderId"], name, blob, mime))
    return {**pack, "uploaded": uploaded, "count": len(uploaded)}


def _create_doc(token: str, parent_id: str, title: str, brief: str = "", *, skip_find: bool = False) -> str:
    if not skip_find:
        found = _find_brief_doc(token, parent_id, title)
        if found:
            return str(found["id"])
    # Last chance before create — never twin an existing brief Doc in this pack.
    found = _find_brief_doc(token, parent_id, title)
    if found:
        return str(found["id"])
    created = _api(
        token,
        "POST",
        "files",
        query={"fields": "id,webViewLink"},
        body={"name": title, "mimeType": DOC_MIME, "parents": [parent_id]},
    )
    did = str(created.get("id") or "")
    if did:
        _LAST_BRIEF[did] = ""
    if did and (brief or "").strip() and (brief or "").strip() != "Brief":
        write_brief_doc(doc_url(did), brief)
    return did


def line_from_name(name: str) -> str:
    import direction_io

    return direction_io.line_from_name(name)


def is_test_task_name(task: dict) -> bool:
    return bool(re.search(r"test[-_]?task", str((task or {}).get("name") or ""), re.I))


def is_deletable_task(task: dict) -> bool:
    return bool(str((task or {}).get("id") or "").strip())


LIVE_LINE_META = {"DD": "driveLiveDD", "DX": "driveLiveDX", "DS": "driveLiveDS"}
LIVE_LINE_CFG = {"DD": "octoberDD", "DX": "octoberDX", "DS": "octoberDS"}


def remember_line_parent(db: dict, line: str, fid: str) -> None:
    if not fid or line not in LIVE_LINE_META:
        return
    meta = db.setdefault("meta", {})
    meta[LIVE_LINE_META[line]] = folder_url(fid)
    if line == "DS":
        meta["driveOctoberDS"] = folder_url(fid)
    import drive_sync

    cfg = drive_sync.roots()
    cfg[LIVE_LINE_CFG[line]] = fid
    drive_sync.save_json(drive_sync.ROOTS_PATH, cfg)


def pack_client_id(task: dict | None = None, client_id: str = "") -> str:
    """Client that owns a Drive pack. Infers SL / SGH / JPT when clientId was blank."""
    import client_io

    return client_io.resolve_client_id(
        client_id or (task or {}).get("clientId") or "",
        line=(task or {}).get("line") or "",
        name=(task or {}).get("name") or "",
        task=task,
        default=client_io.SUPERPLAY,
    )


def live_line_parent_id(
    db: dict,
    ym: str,
    line: str,
    token: str,
    *,
    playable: bool = False,
    client_id: str = "",
    task: dict | None = None,
) -> str:
    """Line folder for packs: Slotomania/month/, Playable/month/…, PLAYTIKA/SGH|JPT, or SuperPlay Projects/month/…."""
    meta = db.get("meta") or {}
    import client_io
    import drive_sync

    cfg = drive_sync.roots()
    cid = pack_client_id(task, client_id)
    # Playtika: packs land in the line folder (SGH_RD / JPT). Never SuperPlay, never 10_October.
    if cid == client_io.PLAYTIKA:
        pt_line = client_io.playtika_line(line or client_io.SPECS[client_io.PLAYTIKA]["lineDefault"]["mgx"])
        fid = folder_id_from_url(client_io.playtika_line_folder_url(pt_line, meta))
        if fid:
            return fid
        root = folder_id_from_url(meta.get("drivePlaytika") or "") or folder_id_from_url(
            str(client_io.SPECS[client_io.PLAYTIKA].get("driveRoot") or "")
        )
        if not root:
            raise DriveError("Playtika Drive root is not configured")
        # Fallback title matches the shared-drive folder names (SGH_RD, JPT).
        title = "SGH_RD" if pt_line == "SGH" else pt_line
        fid, _ = _ensure_folder(token, root, title)
        return fid
    # Slotomania: own shared-drive tree — packs sit directly in month/ (no SL subfolder).
    if cid == client_io.SLOTOMANIA:
        projects = str(cfg.get("slotomaniaProjects") or "") or folder_id_from_url(
            meta.get("driveSlotomaniaProjects") or ""
        )
        if not projects:
            raise DriveError("Slotomania Drive projects root is not configured")
        return _mkdir(token, projects, month_folder_name(ym))
    # SuperPlay only past this point — refuse any other client id that somehow slipped through.
    if cid and cid not in {client_io.SUPERPLAY}:
        raise DriveError(f"{cid} must not use SuperPlay Drive roots")
    line = (line or "DD").upper()
    if not playable and line not in {"DD", "DX", "DS"}:
        line = "DD"
    if playable:
        projects = str(cfg.get("playableProjects") or "") or folder_id_from_url(meta.get("drivePlayableProjects") or "")
        if projects:
            month_id = _mkdir(token, projects, month_folder_name(ym))
            fid, _ = _ensure_folder(token, month_id, line)
            return fid
    url = meta.get(LIVE_LINE_META[line]) or "" if line in LIVE_LINE_META else ""
    fid = folder_id_from_url(url) or str(cfg.get(LIVE_LINE_CFG[line]) or "") if line in LIVE_LINE_CFG else ""
    if fid and ym == "2026-10":
        return fid
    oct_id = folder_id_from_url(meta.get("driveLiveOctober") or "") or str(cfg.get("october") or "")
    if ym == "2026-10" and oct_id:
        fid, _ = _ensure_folder(token, oct_id, line)
        remember_line_parent(db, line, fid)
        return fid
    projects = folder_id_from_url(meta.get("driveLiveProjects") or "") or "1IBEGffspl0b7Ze6jH9BZNoyMybHxWSGH"
    month_id = _mkdir(token, projects, month_folder_name(ym))
    fid, _ = _ensure_folder(token, month_id, line)
    remember_line_parent(db, line, fid)
    return fid


def remember_live_folder(name: str, url: str) -> None:
    import excel_io
    import mirror_io

    key = excel_io._id_key(name)
    if not key or not url:
        return
    mapped = mirror_io.folder_map()
    mapped[key] = url
    mirror_io.FOLDERS_PATH.parent.mkdir(parents=True, exist_ok=True)
    mirror_io.FOLDERS_PATH.write_text(
        json.dumps(mapped, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def ensure_live_pack(db: dict, task: dict, ym: str | None = None) -> dict:
    """Idempotent live folder + brief Doc under Playable or Projects / month / line."""
    name = (task.get("name") or "").strip()
    if not name:
        return {"ok": False, "error": "task has no name"}
    apply_work_folder(task)
    ym = str(ym or task.get("month") or (db.get("meta") or {}).get("month") or "2026-10")
    line = task.get("line") or line_from_name(name)
    before = str(task.get("folderUrl") or "").strip()
    pack = create_live_pack(db, name, ym, line, task=task)
    missing = not before
    moved = before and pack.get("folderUrl") and pack.get("folderUrl") != before
    restored = bool(pack.get("restored") or pack.get("moved"))
    task["folderUrl"] = pack.get("folderUrl") or task.get("folderUrl") or ""
    task["docUrl"] = pack.get("docUrl") or task.get("docUrl") or ""
    apply_work_folder(task)
    if missing or restored:
        import direction_io

        import client_io

        if client_io.is_slotomania(task):
            root = "Slotomania"
            shown = month_folder_name(ym)
        elif client_io.is_playtika(task):
            root = "PLAYTIKA"
            shown = line
        elif direction_io.pack_direction(task, name) == direction_io.PLAYABLES:
            root = "Playable"
            shown = line
        else:
            root = "Projects"
            shown = line
        task.setdefault("activity", []).append(
            {
                "at": datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
                "text": f"Drive folder + brief Doc in {root}/{shown}",
            }
        )
    return {"ok": True, "created": missing, "moved": bool(moved or restored), **pack}


def ensure_live_packs(db: dict, tasks: list[dict], ym: str | None = None) -> dict:
    created = 0
    skipped = 0
    errors = []
    for task in tasks:
        try:
            out = ensure_live_pack(db, task, ym)
        except DriveError as e:
            errors.append({"name": task.get("name"), "error": str(e)})
            continue
        if out.get("created"):
            created += 1
        elif out.get("ok"):
            skipped += 1
        else:
            errors.append({"name": task.get("name"), "error": out.get("error")})
    ready = sum(1 for t in tasks if t.get("folderUrl") and t.get("docUrl"))
    return {"created": created, "linked": skipped, "ready": ready, "errors": errors}


def create_live_pack(db: dict, name: str, ym: str, line: str, task: dict | None = None) -> dict:
    """Create the project folder + empty brief Doc in the live month line folder.

    Never reuse a trashed Drive id. If a live folder exists in the previous month
    (or in Trash with the same id), move/restore it into this month instead.
    """
    name = (name or "").strip()
    if not name:
        raise DriveError("task has no name")
    with _pack_lock(name):
        token = drive_token()
        if not token:
            hit = cached_pack(name)
            if hit:
                remember_live_folder(name, hit["folderUrl"])
                return hit
            raise DriveError(
                "Drive is not connected on this server. Put Google service-account JSON in "
                "data/secrets/google_service.json and share October DD/DX with that account."
            )
        import direction_io

        import client_io

        cid = pack_client_id(task)
        if task is not None and not str(task.get("clientId") or "").strip():
            task["clientId"] = cid
        if cid == client_io.SLOTOMANIA:
            line = "SL"
        elif cid == client_io.PLAYTIKA:
            line = client_io.playtika_line(
                (task or {}).get("line")
                or line
                or client_io.playtika_line_from_name(name)
            )
        else:
            line = direction_io.line_from_name(name, default=(line or "DD"))
        playable = (
            False
            if cid in {client_io.SLOTOMANIA, client_io.PLAYTIKA}
            else direction_io.pack_direction(task, name) == direction_io.PLAYABLES
        )
        parent = live_line_parent_id(
            db, ym, line, token, playable=playable, client_id=cid, task=task
        )
        hit = cached_pack(name) or {}
        candidates = _task_folder_candidates(name, task)
        found = _find_child(token, parent, name, FOLDER_MIME)
        if found and str(found.get("id") or "") not in candidates:
            candidates.insert(0, str(found["id"]))
        prev = _prev_ym(ym)
        if prev:
            try:
                old_parent = live_line_parent_id(
                    db, prev, line, token, playable=playable, client_id=cid, task=task
                )
            except DriveError:
                old_parent = ""
            if old_parent:
                old = _find_child(token, old_parent, name, FOLDER_MIME)
                if old and str(old.get("id") or "") not in candidates:
                    candidates.append(str(old["id"]))
        placed = {}
        restored = False
        moved = False
        for fid in candidates:
            before = _file_state(token, fid)
            if not before.get("id"):
                continue
            placed = _place_folder(token, fid, parent)
            if not placed.get("id"):
                continue
            restored = restored or bool(before.get("trashed"))
            moved = moved or parent not in [str(p) for p in (before.get("parents") or [])]
            folder_id = str(placed["id"])
            doc_id = _doc_id_from_url(str((task or {}).get("docUrl") or "")) or str(hit.get("docId") or "")
            if not doc_id:
                # Existing pack: always prefer the Doc already in the folder.
                doc_id = _create_doc(token, folder_id, name, skip_find=False)
            pack = remember(name, folder_id, doc_id)
            remember_live_folder(name, pack["folderUrl"])
            pack["restored"] = restored
            pack["moved"] = moved
            pack["created"] = False
            return pack
        folder_id, is_new = _ensure_folder(token, parent, name)
        doc_id = _create_doc(token, folder_id, name, skip_find=is_new)
        pack = remember(name, folder_id, doc_id)
        remember_live_folder(name, pack["folderUrl"])
        pack["restored"] = False
        pack["moved"] = False
        pack["created"] = is_new
        return pack


def _doc_id_from_url(url: str) -> str:
    m = re.search(r"/document/d/([a-zA-Z0-9_-]+)", url or "")
    return m.group(1) if m else ""


def studio_pack_folder_id(task: dict) -> str:
    """October DD/DX/DS project folder — not the client working folder from the brief."""
    name = str((task or {}).get("name") or "").strip()
    fid = _folder_id_from_pack(name)
    if fid:
        return fid
    import excel_io
    import mirror_io

    key = excel_io._id_key(name)
    try:
        import drive_sync

        pack = (drive_sync.load_brief_packs() or {}).get(key) or {}
        fid = str(pack.get("folderId") or "") or folder_id_from_url(str(pack.get("folderUrl") or ""))
        if fid:
            return fid
    except Exception:
        pass
    if key:
        fid = folder_id_from_url(str(mirror_io.folder_map().get(key) or ""))
        if fid:
            return fid
    work = folder_id_from_url(client_folder_from_brief(str((task or {}).get("brief") or "")))
    cand = folder_id_from_url(str((task or {}).get("folderUrl") or ""))
    if cand and cand != work:
        return cand
    return ""


def rename_live_pack(db: dict, task: dict, new_name: str) -> dict:
    """Rename the studio folder + brief Doc. Moves the folder if DD/DX/DS changed."""
    old_name = str((task or {}).get("name") or "").strip()
    new_name = (new_name or "").strip()
    if not new_name:
        raise DriveError("task has no name")
    if new_name == old_name:
        return {"ok": True, "renamed": False}
    token = drive_token()
    fid = studio_pack_folder_id(task)
    did = _doc_id_from_url(str(task.get("docUrl") or ""))
    hit = cached_pack(old_name) or {}
    did = did or str(hit.get("docId") or "")
    if not token and (fid or did):
        raise DriveError("Drive is not connected on this server")
    import client_io

    cid = pack_client_id(task)
    if not str(task.get("clientId") or "").strip():
        task["clientId"] = cid
    if cid == client_io.SLOTOMANIA:
        old_line = new_line = "SL"
    elif cid == client_io.PLAYTIKA:
        old_line = client_io.playtika_line(task.get("line") or "SGH")
        new_line = client_io.playtika_line(
            task.get("line") or client_io.playtika_line_from_name(new_name) or "SGH"
        )
    else:
        old_line = str(task.get("line") or line_from_name(old_name) or "DD")
        new_line = line_from_name(new_name)
    ym = str(task.get("month") or (db.get("meta") or {}).get("month") or "2026-10")
    if fid and token:
        body = {"name": new_name}
        query = {}
        if new_line != old_line or cid in {client_io.SLOTOMANIA, client_io.PLAYTIKA}:
            import direction_io

            playable = (
                False
                if cid in {client_io.SLOTOMANIA, client_io.PLAYTIKA}
                else direction_io.pack_direction(task, new_name) == direction_io.PLAYABLES
            )
            new_parent = live_line_parent_id(
                db, ym, new_line, token, playable=playable, client_id=cid, task=task
            )
            meta = _api(token, "GET", f"files/{fid}", query={"fields": "parents"})
            parents = [str(p) for p in (meta.get("parents") or [])]
            old_parent = live_line_parent_id(
                db, ym, old_line, token, playable=playable, client_id=cid, task=task
            )
            # Always re-home Slotomania / Playtika packs into their own root when renaming.
            if new_parent and (new_line != old_line or new_parent not in parents):
                if new_parent not in parents:
                    query["addParents"] = new_parent
                    drop = old_parent if old_parent in parents else (parents[0] if parents else "")
                    if drop and drop != new_parent:
                        query["removeParents"] = drop
        _api(token, "PATCH", f"files/{fid}", query=query or None, body=body)
    if did and token:
        _api(token, "PATCH", f"files/{did}", body={"name": new_name})
    forget_live_folder(old_name)
    if fid or did:
        pack = remember(new_name, fid, did)
        if fid:
            remember_live_folder(new_name, pack.get("folderUrl") or folder_url(fid))
    try:
        import drive_sync
        import excel_io

        packs = drive_sync.load_brief_packs()
        old_key = excel_io._id_key(old_name)
        new_key = excel_io._id_key(new_name)
        rec = packs.pop(old_key, None) if old_key else None
        if isinstance(rec, dict):
            rec["name"] = new_name
            if fid:
                rec["folderId"] = fid
                rec["folderUrl"] = folder_url(fid)
            if did:
                rec["docId"] = did
                rec["docUrl"] = doc_url(did)
            if new_key:
                packs[new_key] = rec
            drive_sync.save_json(drive_sync.BRIEFS_PATH, packs)
    except Exception:
        pass
    return {"ok": True, "renamed": True, "folderId": fid, "docId": did, "line": new_line}


def move_live_pack_month(db: dict, task: dict, new_ym: str) -> dict:
    """Move the studio folder from one month line (10_October) into another (11_November)."""
    name = str((task or {}).get("name") or "").strip()
    old_ym = str((task or {}).get("month") or (db.get("meta") or {}).get("month") or "")
    new_ym = str(new_ym or "").strip()
    if not re.fullmatch(r"\d{4}-\d{2}", new_ym):
        raise DriveError("month must be YYYY-MM")
    if not name:
        return {"ok": True, "moved": False}
    import client_io

    # Playtika has no month folders — keep the pack in SGH/JPT and only update the card month.
    if client_io.is_playtika(task):
        line = client_io.line_of(task)
        pack = create_live_pack(db, name, new_ym or old_ym or "2026-11", line, task=task)
        return {
            "ok": True,
            "moved": bool(pack.get("moved")),
            "created": bool(pack.get("created")),
            "restored": bool(pack.get("restored")),
            "folderId": str(pack.get("folderId") or "")
            or folder_id_from_url(str(pack.get("folderUrl") or "")),
            "folderUrl": pack.get("folderUrl") or "",
            "docUrl": pack.get("docUrl") or "",
            "month": new_ym,
        }
    if old_ym == new_ym:
        return {"ok": True, "moved": False, "month": new_ym}
    line = str(task.get("line") or line_from_name(name) or "DD")
    pack = create_live_pack(db, name, new_ym, line, task=task)
    return {
        "ok": True,
        "moved": bool(pack.get("moved")),
        "created": bool(pack.get("created")),
        "restored": bool(pack.get("restored")),
        "folderId": str(pack.get("folderId") or "") or folder_id_from_url(str(pack.get("folderUrl") or "")),
        "folderUrl": pack.get("folderUrl") or "",
        "docUrl": pack.get("docUrl") or "",
        "month": new_ym,
    }


def forget_live_folder(name: str) -> None:
    import excel_io
    import mirror_io

    title = str(name or "").strip()
    with _LOCKS_GUARD:
        for key in [k for k in _CREATED_FOLDERS if k[1] == title]:
            _CREATED_FOLDERS.pop(key, None)
    key = excel_io._id_key(name)
    cache = _load_cache()
    (cache.get("byName") or {}).pop(name, None)
    _save_cache(cache)
    packs = _load_packs()
    if name in (packs.get("byName") or {}):
        packs["byName"].pop(name, None)
        PACKS_PATH.write_text(json.dumps(packs, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if not key:
        return
    mapped = mirror_io.folder_map()
    if key in mapped:
        mapped.pop(key, None)
        mirror_io.FOLDERS_PATH.write_text(
            json.dumps(mapped, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )


def _folder_id_from_pack(name: str) -> str:
    for store in (_load_cache(), _load_packs()):
        pack = (store.get("byName") or {}).get(name) or {}
        fid = str(pack.get("folderId") or "") or folder_id_from_url(str(pack.get("folderUrl") or ""))
        if fid:
            return fid
    return ""


def _search_folder(token: str, name: str, parent_id: str = "") -> str:
    safe = name.replace("\\", "\\\\").replace("'", "\\'")
    q = f"name = '{safe}' and mimeType = '{FOLDER_MIME}' and trashed = false"
    if parent_id:
        q += f" and '{parent_id}' in parents"
    query = {
        "q": q,
        "fields": "files(id,name)",
        "pageSize": "10",
        "includeItemsFromAllDrives": "true",
    }
    try:
        out = _api(token, "GET", "files", query={**query, "corpora": "allDrives"})
    except DriveError:
        out = _api(token, "GET", "files", query=query)
    files = out.get("files") or []
    return str((files[0] or {}).get("id") or "") if files else ""


def _trash_file(token: str, fid: str) -> None:
    try:
        _api(token, "PATCH", f"files/{fid}", body={"trashed": True})
    except DriveError:
        _api(token, "DELETE", f"files/{fid}")


def resolve_live_folder_id(task: dict, db: dict | None = None) -> str:
    name = str((task or {}).get("name") or "").strip()
    fid = folder_id_from_url((task or {}).get("folderUrl") or "") or _folder_id_from_pack(name)
    if fid:
        return fid
    token = drive_token()
    if not token:
        return ""
    parents: list[str] = []
    if db is not None:
        import direction_io

        ym = str(task.get("month") or (db.get("meta") or {}).get("month") or "2026-10")
        line = str(task.get("line") or line_from_name(name) or "DD")
        import client_io

        cid = pack_client_id(task)
        playable = (
            False
            if cid in {client_io.SLOTOMANIA, client_io.PLAYTIKA}
            else direction_io.pack_direction(task, name) == direction_io.PLAYABLES
        )
        if cid == client_io.SLOTOMANIA:
            cand_lines = ("SL",)
        elif cid == client_io.PLAYTIKA:
            cand_lines = (client_io.playtika_line(line or "SGH"),)
        else:
            other = "DX" if line == "DD" else "DD"
            cand_lines = (line, other)
        for cand in cand_lines:
            try:
                pid = live_line_parent_id(
                    db, ym, cand, token, playable=playable, client_id=cid, task=task
                )
            except DriveError:
                continue
            if pid and pid not in parents:
                parents.append(pid)
    for parent in parents:
        fid = _search_folder(token, name, parent)
        if fid:
            return fid
    return _search_folder(token, name)


def trash_live_pack(task: dict, db: dict | None = None) -> dict:
    """Move the test folder (and the brief Doc inside it) to Drive trash."""
    name = str((task or {}).get("name") or "").strip()
    if db is not None:
        import excel_io

        gone_id = str((task or {}).get("id") or "")
        key = excel_io._id_key(name)
        for row in db.get("tasks") or []:
            if gone_id and str(row.get("id") or "") == gone_id:
                continue
            other = str(row.get("name") or "").strip()
            if not other:
                continue
            if other == name or (key and excel_io._id_key(other) == key):
                return {"ok": True, "trashed": False, "skipped": "sibling still on the board"}
    token = drive_token()
    fid = resolve_live_folder_id(task, db)
    if not fid:
        forget_live_folder(name)
        return {"ok": True, "trashed": False, "skipped": "no Drive folder"}
    if not token:
        raise DriveError("Drive is not connected on this server")
    _trash_file(token, fid)
    forget_live_folder(name)
    return {"ok": True, "trashed": True, "folderId": fid}


def sync_task_brief(db: dict, task: dict) -> dict:
    """Make sure the live folder + Doc exist, then write the card brief into the Doc.

    Empty card brief only links the pack — it never clears an existing Drive Doc.
    """
    name = str((task or {}).get("name") or "").strip()
    if not name:
        raise DriveError("task has no name")
    ym = str(task.get("month") or (db.get("meta") or {}).get("month") or "2026-10")
    import client_io

    if client_io.is_playtika(task):
        line = client_io.line_of(task)
        task["line"] = line
    else:
        line = task.get("line") or line_from_name(name)
    if not task.get("folderUrl") or not task.get("docUrl"):
        pack = create_live_pack(db, name, ym, line, task=task)
        task["folderUrl"] = pack.get("folderUrl") or ""
        task["docUrl"] = pack.get("docUrl") or ""
    body = str(task.get("brief") or "").strip()
    if body:
        write_brief_doc(task.get("docUrl") or "", body)
    return {
        "ok": True,
        "folderUrl": task.get("folderUrl") or "",
        "docUrl": task.get("docUrl") or "",
        "wroteBrief": bool(body),
    }


# Board packs that landed under SuperPlay Projects/11_November/DD before Playtika SGH routing.
_MISPLACED_PLAYTIKA_SGH = (
    ("13580276486", "1Sojx4lawOm8p5oOldwvNpVb7tlYzvYHa"),
    ("13144335412", "1ZO7J_SIAY8N2gaba4Ov6iwoSES4ipGBT"),
    ("13069852313", "1_WnDEqrgjeF0AtUdrctoFy1E_V4x__h_"),
)


def repair_playtika_sgh_packs(db: dict | None = None) -> dict:
    """Move known Playtika packs into SGH_RD. Same folder ids — share links stay valid."""
    import client_io

    token = drive_token()
    if not token:
        return {"ok": False, "error": "Drive is not connected", "moved": []}
    meta = (db or {}).get("meta") or {}
    sgh = folder_id_from_url(client_io.playtika_line_folder_url("SGH", meta))
    if not sgh:
        return {"ok": False, "error": "SGH Drive folder is not configured", "moved": []}
    moved = []
    skipped = []
    errors = []
    for name, fid in _MISPLACED_PLAYTIKA_SGH:
        try:
            before = _file_state(token, fid)
            if not before.get("id"):
                skipped.append({"name": name, "reason": "missing"})
                continue
            parents = [str(p) for p in (before.get("parents") or [])]
            if sgh in parents:
                skipped.append({"name": name, "reason": "already_in_sgh", "folderId": fid})
                continue
            # If SGH already has a real project folder with this Monday id, keep that one —
            # trash only an empty SuperPlay clone (brief Doc alone).
            existing = _find_child(token, sgh, name, FOLDER_MIME)
            if existing and str(existing.get("id") or "") != fid:
                try:
                    only_brief = _pack_is_empty_brief_clone(token, fid, name)
                except Exception:
                    only_brief = False
                if only_brief:
                    _trash_file(token, fid)
                    skipped.append(
                        {
                            "name": name,
                            "reason": "trashed_superplay_clone",
                            "keptId": str(existing.get("id") or ""),
                            "folderUrl": folder_url(str(existing.get("id") or "")),
                        }
                    )
                    continue
                skipped.append(
                    {
                        "name": name,
                        "reason": "name_exists_in_sgh",
                        "existingId": str(existing.get("id") or ""),
                        "cloneId": fid,
                    }
                )
                continue
            placed = _place_folder(token, fid, sgh)
            if not placed.get("id"):
                errors.append({"name": name, "error": "move failed"})
                continue
            remember_live_folder(name, folder_url(fid))
            hit = cached_pack(name) or {}
            doc_id = str(hit.get("docId") or "") or _doc_id_from_url(str(hit.get("docUrl") or ""))
            if doc_id:
                remember(name, fid, doc_id)
            moved.append({"name": name, "folderId": fid, "folderUrl": folder_url(fid)})
        except DriveError as e:
            errors.append({"name": name, "error": str(e)})
    known = {n for n, _ in _MISPLACED_PLAYTIKA_SGH}
    by_name = {row["name"]: row for row in moved}
    for row in skipped:
        if row.get("reason") == "trashed_superplay_clone" and row.get("keptId"):
            by_name[row["name"]] = {
                "name": row["name"],
                "folderId": row["keptId"],
                "folderUrl": row.get("folderUrl") or folder_url(row["keptId"]),
            }
    if db is not None:
        for task in db.get("tasks") or []:
            name = str(task.get("name") or "").strip()
            if name not in known and not client_io.is_playtika(task):
                continue
            if name in known:
                task["clientId"] = client_io.PLAYTIKA
                task["line"] = "SGH"
            hit = by_name.get(name)
            if hit:
                task["folderUrl"] = hit["folderUrl"]
            elif client_io.is_playtika(task) and str(task.get("line") or "").upper() in {"", "DD", "DX"}:
                task["line"] = "SGH"
    return {"ok": True, "moved": moved, "skipped": skipped, "errors": errors}


def _pack_is_empty_brief_clone(token: str, fid: str, name: str) -> bool:
    """True when the folder only has the auto brief Doc (safe to drop as a SuperPlay clone)."""
    out = _api(
        token,
        "GET",
        "files",
        query={
            "q": f"'{fid}' in parents and trashed = false",
            "fields": "files(id,name,mimeType)",
            "pageSize": "20",
            "includeItemsFromAllDrives": "true",
        },
    )
    files = out.get("files") or []
    if len(files) != 1:
        return False
    one = files[0]
    return str(one.get("mimeType") or "") == DOC_MIME and str(one.get("name") or "") == name


def repair_client_pack_homes(db: dict | None = None) -> dict:
    """Move every Slotomania / Playtika board pack into its own Drive root if it sits under SuperPlay."""
    import client_io

    token = drive_token()
    if not token:
        return {"ok": False, "error": "Drive is not connected", "moved": [], "skipped": [], "errors": []}
    moved = []
    skipped = []
    errors = []
    for task in list((db or {}).get("tasks") or []):
        cid = pack_client_id(task)
        if cid not in {client_io.SLOTOMANIA, client_io.PLAYTIKA}:
            continue
        if not str(task.get("clientId") or "").strip():
            task["clientId"] = cid
        name = str(task.get("name") or "").strip()
        if not name:
            continue
        fid = (
            folder_id_from_url(str(task.get("folderUrl") or ""))
            or studio_pack_folder_id(task)
            or _folder_id_from_pack(name)
        )
        if not fid:
            skipped.append({"name": name, "clientId": cid, "reason": "no_folder"})
            continue
        ym = str(task.get("month") or ((db or {}).get("meta") or {}).get("month") or "2026-10")
        if cid == client_io.SLOTOMANIA:
            line = "SL"
            task["line"] = "SL"
        else:
            line = client_io.playtika_line(task.get("line") or client_io.playtika_line_from_name(name) or "SGH")
            task["line"] = line
        try:
            want = live_line_parent_id(
                db or {}, ym, line, token, playable=False, client_id=cid, task=task
            )
            before = _file_state(token, fid)
            if not before.get("id"):
                skipped.append({"name": name, "clientId": cid, "reason": "missing", "folderId": fid})
                continue
            parents = [str(p) for p in (before.get("parents") or [])]
            if want in parents:
                skipped.append({"name": name, "clientId": cid, "reason": "already_home", "folderId": fid})
                continue
            placed = _place_folder(token, fid, want)
            if not placed.get("id"):
                errors.append({"name": name, "clientId": cid, "error": "move failed"})
                continue
            remember_live_folder(name, folder_url(fid))
            task["folderUrl"] = folder_url(fid)
            moved.append(
                {
                    "name": name,
                    "clientId": cid,
                    "folderId": fid,
                    "folderUrl": folder_url(fid),
                    "parentId": want,
                }
            )
        except DriveError as e:
            errors.append({"name": name, "clientId": cid, "error": str(e)})
    return {"ok": True, "moved": moved, "skipped": skipped, "errors": errors}


def _docs_json(token: str, method: str, path: str, body: dict | None = None) -> dict:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = _headers(token, {"Content-Type": "application/json"} if data is not None else None)
    status, raw = _http(DOCS_HOST, method, path, headers, data)
    if status >= 400:
        raise DriveError(f"Docs API {status}: {raw[:300]}")
    return json.loads(raw) if raw else {}


def _docs_batch(token: str, did: str, requests: list[dict]) -> dict:
    path = "/v1/documents/" + urllib.parse.quote(did) + ":batchUpdate"
    return _docs_json(token, "POST", path, {"requests": requests})


def _rewrite_doc(token: str, did: str, text: str) -> None:
    doc = _docs_json(
        token,
        "GET",
        f"/v1/documents/{urllib.parse.quote(did)}?fields=body(content(endIndex))",
    )
    end = 1
    for block in (doc.get("body") or {}).get("content") or []:
        try:
            end = max(end, int(block.get("endIndex") or 1))
        except (TypeError, ValueError):
            pass
    requests = []
    if end > 2:
        requests.append({"deleteContentRange": {"range": {"startIndex": 1, "endIndex": end - 1}}})
    body = (text or "").strip()
    if body:
        requests.append({"insertText": {"location": {"index": 1}, "text": body}})
    if requests:
        _docs_batch(token, did, requests)


def _read_doc_plain(token: str, did: str) -> str:
    """Plain text from a Google Doc — used to protect existing briefs from clobber."""
    try:
        doc = _docs_json(
            token,
            "GET",
            f"/v1/documents/{urllib.parse.quote(did)}"
            "?fields=body(content(paragraph(elements(textRun(content)))))",
        )
    except DriveError:
        return ""
    bits: list[str] = []
    for block in (doc.get("body") or {}).get("content") or []:
        para = block.get("paragraph") or {}
        for el in para.get("elements") or []:
            bits.append(str(((el.get("textRun") or {}).get("content") or "")))
    return "".join(bits).strip()


def write_brief_doc(doc_url: str, text: str) -> None:
    did = ""
    m = re.search(r"/document/d/([a-zA-Z0-9_-]+)", doc_url or "")
    if m:
        did = m.group(1)
    if not did:
        raise DriveError("task has no Google Doc yet")
    token = drive_token()
    if not token:
        raise DriveError("Drive is not connected on this server")
    body = (text or "").strip()
    prev = _LAST_BRIEF.get(did)
    if prev == body:
        return
    # First board touch: learn what is already on Drive. Never wipe / replace a
    # non-empty project brief just because the card Brief field was empty or new.
    if prev is None:
        existing = _read_doc_plain(token, did)
        if existing:
            _LAST_BRIEF[did] = existing
            if not body or body == existing:
                return
            print(f"[drive] refuse brief clobber for existing Doc {did}", flush=True)
            return
        if not body:
            return
        _rewrite_doc(token, did, body)
        _LAST_BRIEF[did] = body
        return
    if prev == "":
        if body:
            _docs_batch(token, did, [{"insertText": {"location": {"index": 1}, "text": body}}])
    else:
        out = _docs_batch(
            token,
            did,
            [
                {
                    "replaceAllText": {
                        "containsText": {"text": prev, "matchCase": True},
                        "replaceText": body,
                    }
                }
            ],
        )
        n = 0
        try:
            n = int((((out.get("replies") or [{}])[0]).get("replaceAllText") or {}).get("occurrencesChanged") or 0)
        except (TypeError, ValueError, IndexError):
            n = 0
        if n < 1:
            # Still protect non-empty Docs we have not tracked yet.
            existing = _read_doc_plain(token, did)
            if existing and existing != body:
                print(f"[drive] refuse brief rewrite for Doc {did}", flush=True)
                _LAST_BRIEF[did] = existing
                return
            _rewrite_doc(token, did, body)
    _LAST_BRIEF[did] = body
