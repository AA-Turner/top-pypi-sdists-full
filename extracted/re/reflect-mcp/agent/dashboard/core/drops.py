# @scry.entry
# id: code.dashboard-core-drops~6cdd9aa9
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:dashboard", "dashboard", "topic:drops", "drops",
#        "topic:files", "files", "topic:file-upload", "file-upload",
#        "topic:react-migration", "react-migration", "scope:reflect-mcp",
#        "reflect-mcp", "read-model"]
# summary: >
#   The dashboard's file-drop model, moved out of app.py for React
#   migration unit P8 (spec.reflect-dashboard-files~b8005420 FR1 to FR6).
#   A drop is a numbered folder agent/drops/NNNN/ and one line in
#   agent/drops/manifest.jsonl. Any file of any type may be uploaded
#   (originator, 2026-12-19); mime_label only labels a file's type, from
#   its first bytes, then its name's ending, else application/octet-stream,
#   and INLINE_TYPES names the raster images the download route shows
#   inline. Also holds file name cleaning, the locked number
#   reservation (next_drop_num), the manifest reader and appender, the
#   record built from a folder for an unfinished drop (disk_record), the
#   record written when an upload finishes (finish_record), and the read
#   model both UIs use: list_drops (every drop, newest number first,
#   unfinished ones included), drop_record (one drop or None) and
#   fingerprint (cheap stats for the ETag). Every function takes the
#   drops folder and manifest path as arguments, so app.py passes its own
#   globals and /api/v1 passes PATHS. Also: drop manifest, manifest.jsonl,
#   .meta.json sidecar, incomplete drop, unfinished upload, MIME label,
#   magic bytes, any file type, no type restriction, zip mp3 wav upload,
#   octet-stream, sanitize filename, drop number lock.
#   Since 2026-12-19 there is no per-file size limit: large files arrive
#   as chunked, resumable upload sessions (start_upload, commit_chunk,
#   finish_upload, sweep_uploads) kept under NNNN/.uploads/<id>/, and the
#   only guard is free disk space (DISK_FREE_MARGIN_BYTES, 10 GiB). Also:
#   chunked upload, resumable upload, upload session, resume upload,
#   Cloudflare tunnel 100 MB request limit, no file size cap, disk space
#   guard, abandoned upload cleanup 7 days. Since 2026-12-19 (bug 32b2f894)
#   a file is hashed once, as it arrives: chunks feed a running sha256 per
#   session, the sum is kept in NNNN/.sums.json (record_sum), and
#   finish_drop (the /done step) reuses it and is safe to call again. Also:
#   error finalizing drop, hash once, finish_drop idempotent, .sums.json.
#   Since 2026-12-19 a drop can change after it is finished: set_note makes
#   its note the message it was sent with, and finish_drop appends a new
#   record when files were added to a finished drop. read_manifest keeps
#   the last record of each drop. Also: drop note, drop description, set
#   note, message text as drop note, paste to attach, add files to a drop.
# rationale: >
#   The legacy /files pages and the React pages must list the same drops.
#   One model for both keeps an unfinished drop, the type labels and the
#   number reservation from drifting apart.
# applies: >
#   changing what a drop record holds, labelling an upload's type,
#   debugging a drop missing from the list, changing drop numbering,
#   reading drops from another module
# seeded_questions:
#   - "Where is the dashboard drop read model?"
#   - "How is an unfinished drop listed?"
#   - "Which file types can be uploaded to a drop?"
#   - "Can I upload a zip, mp3 or binary file to a drop?"
#   - "mime_label magic bytes octet-stream"
#   - "next_drop_num lock manifest"
# @scry.entry.end
# @scry.bind p8 spec.reflect-dashboard-files~b8005420#FR1,FR2,FR3,FR4,FR5,FR6
"""File drops: numbered upload folders and their manifest."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import mimetypes
import os
import re
import secrets
import shutil
import threading
import time
from pathlib import Path

# There is no per-file size cap (originator answer ka, 2026-12-19). The
# only guard: an upload may not leave less than this much free on the disk
# that holds the drops folder.
DISK_FREE_MARGIN_BYTES = 10 * 1024 ** 3
# Largest body one chunk request may carry. Requests pass the Cloudflare
# tunnel, which refuses bodies over 100 MB on Free and Pro plans; the
# React client sends 8 MiB chunks (CHUNK_BYTES in dashboard-ui/src/lib/drops.ts).
CHUNK_MAX_BYTES = 64 * 1024 * 1024
# An upload session nobody has written to for this long is deleted.
UPLOAD_TTL_SECONDS = 7 * 24 * 3600
UPLOADS_DIRNAME = ".uploads"
_UPLOAD_ID = re.compile(r"^[0-9a-f]{32}$")
LOCK = threading.Lock()
THUMBS = 6  # files shown as thumbnails on a list card (FR1)

# Any file of any type may be uploaded (originator, 2026-12-19: "There
# shouldn't be restrictions to what files I can upload ... we trust the
# people."). The type below is only a label for the manifest and for
# serving; nothing is refused for it.

# Types the download route shows inline. Only raster images found from the
# file's own first bytes: an SVG or HTML file shown inline would run its
# scripts on the dashboard's origin, so those download instead.
INLINE_TYPES = frozenset({
    "image/jpeg", "image/png", "image/gif", "image/webp",
    "image/heic", "image/heif",
})

def _magic_label(b: bytes) -> str | None:
    """The type the first bytes show, or None when they show none we know."""
    if b[:3] == b'\xff\xd8\xff':
        return "image/jpeg"
    if b[:8] == b'\x89PNG\r\n\x1a\n':
        return "image/png"
    if b[:4] in (b'GIF8', b'GIF9'):
        return "image/gif"
    if b[:4] == b'RIFF' and len(b) >= 12:
        return {b'WEBP': "image/webp", b'WAVE': "audio/wav",
                b'AVI ': "video/x-msvideo"}.get(b[8:12])
    if b[:4] == b'%PDF':
        return "application/pdf"
    if b[:4] == b'PK\x03\x04':
        return "application/zip"
    if b[:2] == b'\x1f\x8b':
        return "application/gzip"
    if b[:4] == b'\x1a\x45\xdf\xa3':
        return "video/webm"
    if b[:4] == b'OggS':
        return "audio/ogg"
    if b[:4] == b'fLaC':
        return "audio/flac"
    if b[:3] == b'ID3' or (len(b) >= 2 and b[0] == 0xFF and b[1] & 0xE0 == 0xE0
                           and b[1] & 0x06 != 0):
        return "audio/mpeg"
    if len(b) >= 12 and b[4:8] == b'ftyp':
        brand = b[8:12]
        if brand == b'qt  ':
            return "video/quicktime"
        if brand in (b'heic', b'heix', b'hevc', b'hevx'):
            return "image/heic"
        if brand in (b'mif1', b'msf1'):
            return "image/heif"
        if brand == b'M4A ':
            return "audio/mp4"
        return "video/mp4"  # mp41, isom, avc1 and any other ftyp brand
    return None


def mime_label(first_bytes: bytes, name: str = "") -> str:
    """A MIME type to record for a file. Always a type; never a refusal.

    From the first bytes when they show a known type, else from the name's
    ending, else text/plain when the first 512 bytes hold no NUL, else
    application/octet-stream.
    """
    found = _magic_label(first_bytes)
    if found:
        return found
    if name:
        guessed, _ = mimetypes.guess_type(name, strict=False)
        if guessed:
            return guessed
    if b'\x00' not in first_bytes[:512]:
        return "text/plain"
    return "application/octet-stream"


def sanitize_filename(name: str) -> str:
    """Strip path components and reduce to [a-zA-Z0-9._-], max 200 chars."""
    name = os.path.basename(name)
    name = re.sub(r'[^a-zA-Z0-9._-]', '_', name)
    name = re.sub(r'_+', '_', name).strip('_') or 'file'
    return name[:200]


def next_drop_num(drops: Path, manifest: Path) -> int:
    """Reserve and return the next drop number (1-based, monotone)."""
    with LOCK:
        drops.mkdir(parents=True, exist_ok=True)
        max_n = 0
        try:
            for entry in drops.iterdir():
                if entry.is_dir() and entry.name.isdigit():
                    max_n = max(max_n, int(entry.name))
        except OSError:
            pass
        try:
            for line in manifest.read_text().splitlines():
                line = line.strip()
                if not line:
                    continue
                try:
                    max_n = max(max_n, int(json.loads(line).get('drop', 0)))
                except (ValueError, KeyError):
                    pass
        except OSError:
            pass
        n = max_n + 1
        (drops / f"{n:04d}").mkdir(parents=True, exist_ok=True)
        return n


def read_manifest(manifest: Path) -> list[dict]:
    """Return manifest records, newest drop first, one per drop.

    The manifest is append-only. When a drop changes after it was finished
    (its note is set to the message it was sent with, or files are added
    to it before the message is sent), a whole new record for that drop is
    appended, and the last record of a drop is the one returned.
    """
    try:
        lines = manifest.read_text().splitlines()
    except OSError:
        return []
    latest: dict[object, dict] = {}
    loose: list[dict] = []
    for line in lines:
        line = line.strip()
        if not line:
            continue
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        if isinstance(rec, dict) and 'drop' in rec:
            latest[rec['drop']] = rec
        else:
            loose.append(rec)
    out = list(latest.values()) + loose
    out.sort(key=lambda r: r.get('drop', 0) if isinstance(r, dict) else 0, reverse=True)
    return out


def append_manifest(drops: Path, manifest: Path, rec: dict) -> None:
    """Append one JSON record to the manifest (append-only, locked)."""
    line = json.dumps(rec, ensure_ascii=False) + '\n'
    with LOCK:
        drops.mkdir(parents=True, exist_ok=True)
        with open(manifest, 'a') as f:
            f.write(line)


def incomplete_dirs(drops: Path, manifest: Path) -> dict[int, Path]:
    """Numbered folders in the drops folder that have no manifest entry."""
    manifest_nums = {r.get('drop') for r in read_manifest(manifest)}
    out: dict[int, Path] = {}
    try:
        for entry in drops.iterdir():
            if entry.is_dir() and entry.name.isdigit():
                n = int(entry.name)
                if n not in manifest_nums:
                    out[n] = entry
    except OSError:
        pass
    return out


def write_meta(drop_dir: Path, note: str) -> None:
    """Store the note and the creation time, so an unfinished drop shows them."""
    (drop_dir / '.meta.json').write_text(json.dumps(
        {'note': note, 'created_at': dt.datetime.now(dt.timezone.utc).isoformat()}))


# Longest note set_note keeps. A note set from a sent message is that
# message, so it may be much longer than the 500 characters a note typed
# at upload time is cut to.
NOTE_MAX = 10_000


def set_note(drops: Path, manifest: Path, n: int, note: str) -> dict | None:
    """Change drop ``n``'s note. None when the drop does not exist.

    Used when a message is sent with a drop attached: the drop's note
    becomes the message (originator, 2026-12-19). The folder's .meta.json
    gets the note (its created_at is kept), and a finished drop gets a new
    manifest record with the note and ``note_set_at``; the older record
    stays in the append-only manifest.
    """
    drop_dir = drops / f"{n:04d}"
    if not drop_dir.is_dir():
        return None
    note = note.strip()[:NOTE_MAX]
    now = dt.datetime.now(dt.timezone.utc).isoformat()
    with FINISH_LOCK:
        _, created_at = read_meta(drop_dir)
        tmp = drop_dir / f".meta.json.{secrets.token_hex(4)}"
        tmp.write_text(json.dumps({'note': note, 'created_at': created_at or now,
                                   'note_set_at': now}))
        tmp.replace(drop_dir / '.meta.json')
        rec = next((r for r in read_manifest(manifest) if r.get('drop') == n), None)
        if rec is None:
            return {**disk_record(drop_dir, n), 'incomplete': True}
        rec = {**rec, 'note': note, 'note_set_at': now}
        append_manifest(drops, manifest, rec)
        return {**rec, 'incomplete': False}


def read_meta(drop_dir: Path) -> tuple[str, str]:
    """(note, created_at) from the folder's .meta.json; empty when absent."""
    try:
        m = json.loads((drop_dir / '.meta.json').read_text())
        return m.get('note') or '', m.get('created_at') or ''
    except (OSError, ValueError, AttributeError):
        return '', ''


def _file_entries(drop_dir: Path) -> list[Path]:
    try:
        return [e for e in sorted(drop_dir.iterdir()) if e.is_file() and not e.name.startswith('.')]
    except OSError:
        return []


def _head(p: Path) -> bytes:
    try:
        with open(p, 'rb') as f:
            return f.read(512)
    except OSError:
        return b''


def disk_record(drop_dir: Path, n: int) -> dict:
    """A record for an unfinished drop, built from its folder (FR1, FR5)."""
    note, created_at = read_meta(drop_dir)
    files = []
    for e in _file_entries(drop_dir):
        try:
            size = e.stat().st_size
        except OSError:
            continue
        files.append({'name': e.name, 'mime': mime_label(_head(e), e.name),
                      'size_bytes': size, 'sha256': ''})
    return {'drop': n, 'created_at': created_at, 'note': note, 'files': files}


# Checksums worked out while a file arrived, so finishing the drop does not
# read the file again (a 3.4 GB drop took 17 s to re-hash, 2026-12-19).
# NNNN/.sums.json maps a file name to {size, mtime_ns, sha256}; an entry is
# used only while the file still has that size and modification time.
SUMS_NAME = ".sums.json"


def hash_file(path: Path) -> str:
    """sha256 of a whole file, read in 1 MiB blocks."""
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def _read_sums(drop_dir: Path) -> dict:
    try:
        data = json.loads((drop_dir / SUMS_NAME).read_text())
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def record_sum(drop_dir: Path, name: str, sha256: str) -> None:
    """Remember the sha256 of NNNN/<name> as it is on disk now."""
    try:
        st = (drop_dir / name).stat()
    except OSError:
        return
    with LOCK:
        sums = _read_sums(drop_dir)
        sums[name] = {'size': st.st_size, 'mtime_ns': st.st_mtime_ns, 'sha256': sha256}
        tmp = drop_dir / f"{SUMS_NAME}.{secrets.token_hex(4)}"
        tmp.write_text(json.dumps(sums))
        tmp.replace(drop_dir / SUMS_NAME)


def _known_sum(sums: dict, entry: Path, st: os.stat_result) -> str | None:
    rec = sums.get(entry.name)
    if (isinstance(rec, dict) and rec.get('size') == st.st_size
            and rec.get('mtime_ns') == st.st_mtime_ns and rec.get('sha256')):
        return str(rec['sha256'])
    return None


def finish_record(drop_dir: Path, n: int) -> dict:
    """The manifest record for a drop whose files are all uploaded (FR4).

    A file whose sha256 was recorded on arrival (record_sum) is not read
    again; any other file is hashed here.
    """
    note, created_at = read_meta(drop_dir)
    created_at = created_at or dt.datetime.now(dt.timezone.utc).isoformat()
    sums = _read_sums(drop_dir)
    files = []
    for entry in _file_entries(drop_dir):
        try:
            st = entry.stat()
            sha = _known_sum(sums, entry, st) or hash_file(entry)
            files.append({'name': entry.name,
                          'mime': mime_label(_head(entry), entry.name),
                          'size_bytes': st.st_size, 'sha256': sha})
        except OSError:
            pass
    return {'drop': n, 'created_at': created_at, 'note': note, 'files': files}


# One drop is finished at a time, so a retried /done that arrives while the
# first is still running waits for it and then finds the manifest entry.
FINISH_LOCK = threading.Lock()


def finish_drop(drops: Path, manifest: Path, drop_dir: Path, n: int) -> dict:
    """Finish a drop: write its manifest record once and return it.

    Safe to call again: when the manifest already holds drop ``n`` with
    every file its folder holds (a client that lost the first reply and
    asks again), that record is returned and nothing is written. When files
    were added to the folder after the drop was finished (a message box
    adds a second paste to the drop it already attached), a new record
    listing every file is appended. Slow only for files with no recorded
    sha256, so callers on an event loop run it in a thread.
    """
    with FINISH_LOCK:
        existing = next((r for r in read_manifest(manifest) if r.get('drop') == n), None)
        if existing is not None:
            listed = {f.get('name') for f in existing.get('files') or [] if isinstance(f, dict)}
            if {e.name for e in _file_entries(drop_dir)} <= listed:
                return existing
        clear_uploads(drop_dir)
        rec = finish_record(drop_dir, n)
        append_manifest(drops, manifest, rec)
        return rec


def parse_drop_number(text: str) -> int | None:
    """The drop number a URL segment names ("12", "0012"), else None."""
    if not text.isdigit() or len(text) > 8:
        return None
    return int(text)


def drop_record(drops: Path, manifest: Path, n: int) -> dict | None:
    """One drop: its manifest record, or one built from the folder when
    the upload never finished. None when the folder does not exist."""
    drop_dir = drops / f"{n:04d}"
    if not drop_dir.is_dir():
        return None
    rec = next((r for r in read_manifest(manifest) if r.get('drop') == n), None)
    if rec is not None:
        return {**rec, 'incomplete': False}
    return {**disk_record(drop_dir, n), 'incomplete': True}


def list_drops(drops: Path, manifest: Path) -> list[dict]:
    """Every drop, highest number first; unfinished drops are included."""
    out = [{**r, 'incomplete': False} for r in read_manifest(manifest)
           if isinstance(r.get('drop'), int)]
    for n, d in incomplete_dirs(drops, manifest).items():
        out.append({**disk_record(d, n), 'incomplete': True})
    out.sort(key=lambda r: r['drop'], reverse=True)
    return out


def fingerprint(drops: Path, manifest: Path, n: int | None = None) -> list[str]:
    """Cheap stats the drop list (or drop ``n``) depends on, for the ETag."""
    def st(p: Path) -> str:
        try:
            s = p.stat()
            return f"{s.st_mtime_ns}:{s.st_size}"
        except OSError:
            return "-"
    parts = [st(manifest), st(drops)]
    if n is not None:
        d = drops / f"{n:04d}"
        return parts + [st(d), st(d / '.meta.json')]
    try:
        dirs = sorted(e for e in drops.iterdir() if e.name.isdigit())
    except OSError:
        dirs = []
    return parts + [f"{d.name}={st(d)}" for d in dirs]


# ---------------------------------------------------------------- disk guard

def free_bytes(path: Path) -> int:
    """Free bytes on the disk that holds ``path`` (or its nearest parent)."""
    p = path
    while not p.exists() and p != p.parent:
        p = p.parent
    return shutil.disk_usage(p).free


def has_room(path: Path, incoming: int) -> bool:
    """True when writing ``incoming`` more bytes still leaves the margin free."""
    return free_bytes(path) - max(0, incoming) >= DISK_FREE_MARGIN_BYTES


# ------------------------------------------------------- resumable uploads
#
# A large file arrives as one upload session: NNNN/.uploads/<id>/ holds
# session.json ({name, size, created_at}) and data.part, the bytes received
# so far. Each chunk names the offset it starts at; the server takes a chunk
# only when that offset equals data.part's size, so a client that lost a
# reply asks for the session, reads `received` and sends from there. A chunk
# is streamed to its own temp file first and appended only when it arrived
# whole, so an interrupted chunk leaves data.part as it was. When data.part
# reaches `size`, it is renamed to NNNN/<name>. Dot-folders are never listed
# as drop files, and finish_record never sees a partial file.

class UploadRefused(Exception):
    """A chunk or session request the server will not take."""

    def __init__(self, status: int, error: str, received: int | None = None):
        super().__init__(error)
        self.status = status
        self.error = error
        self.received = received

    def body(self) -> dict:
        out: dict = {"error": self.error}
        if self.received is not None:
            out["received"] = self.received
        return out


# The sha256 of each open session's data.part, fed as chunks are appended,
# so the last chunk does not re-read the whole file: upload_id -> [hasher,
# bytes hashed]. Kept in memory only; after a restart finish_upload hashes
# the file once from disk instead. Chunks run in worker threads, so each
# session has a lock that orders its commits and its finish.
_RUNNING: dict[str, list] = {}
_SESSION_LOCKS: dict[str, threading.Lock] = {}
_SESSION_GUARD = threading.Lock()


def _session_lock(upload_id: str) -> threading.Lock:
    with _SESSION_GUARD:
        return _SESSION_LOCKS.setdefault(upload_id, threading.Lock())


def _forget_session(upload_id: str) -> None:
    with _SESSION_GUARD:
        _RUNNING.pop(upload_id, None)
        _SESSION_LOCKS.pop(upload_id, None)


def uploads_dir(drop_dir: Path) -> Path:
    return drop_dir / UPLOADS_DIRNAME


def session_dir(drop_dir: Path, upload_id: str) -> Path | None:
    """The session's folder, or None when the id is malformed."""
    if not _UPLOAD_ID.match(upload_id or ""):
        return None
    return uploads_dir(drop_dir) / upload_id


def _part(sdir: Path) -> Path:
    return sdir / "data.part"


def session_state(drop_dir: Path, upload_id: str) -> dict | None:
    """{upload_id, name, size, received, chunk_max} or None when gone."""
    sdir = session_dir(drop_dir, upload_id)
    if sdir is None:
        return None
    if not sdir.is_dir():
        # A finished session leaves <id>.done.json, so a client whose last
        # reply was lost can still learn the file landed.
        try:
            rec = json.loads((uploads_dir(drop_dir) / f"{upload_id}.done.json").read_text())
        except (OSError, ValueError):
            return None
        return {"upload_id": upload_id, "name": rec["name"], "size": rec["size"],
                "received": rec["size"], "chunk_max": CHUNK_MAX_BYTES, "file": rec}
    try:
        meta = json.loads((sdir / "session.json").read_text())
        received = _part(sdir).stat().st_size
    except (OSError, ValueError):
        return None
    return {"upload_id": upload_id, "name": meta["name"], "size": int(meta["size"]),
            "received": received, "chunk_max": CHUNK_MAX_BYTES}


def start_upload(drop_dir: Path, name: str, size: int) -> dict:
    """Open a session for one file of ``size`` bytes. Raises UploadRefused."""
    safe = sanitize_filename(name)
    if not safe:
        raise UploadRefused(400, "bad filename")
    if not isinstance(size, int) or isinstance(size, bool) or size <= 0:
        raise UploadRefused(400, "size must be a positive whole number of bytes")
    if not has_room(drop_dir, size):
        raise UploadRefused(507, "not enough free disk space for this file")
    upload_id = secrets.token_hex(16)
    sdir = uploads_dir(drop_dir) / upload_id
    sdir.mkdir(parents=True)
    _part(sdir).write_bytes(b"")
    (sdir / "session.json").write_text(json.dumps({
        "name": safe, "size": size,
        "created_at": dt.datetime.now(dt.timezone.utc).isoformat()}))
    state = session_state(drop_dir, upload_id)
    assert state is not None
    return state


def chunk_temp(drop_dir: Path, upload_id: str) -> Path:
    """A fresh temp path in the session folder for one incoming chunk."""
    sdir = session_dir(drop_dir, upload_id)
    assert sdir is not None
    return sdir / f".chunk.{secrets.token_hex(6)}"


def commit_chunk(drop_dir: Path, upload_id: str, offset: int, tmp: Path,
                 sha256: str | None = None) -> dict:
    """Append the chunk in ``tmp`` at ``offset``. Deletes ``tmp`` either way.

    Refuses (UploadRefused) a gap or overlap (409, with `received`), a chunk
    that runs past the declared size (400), a sha256 that does not match
    (422). A chunk is never refused for its file type. Returns the session
    state after the append.
    """
    try:
        with _session_lock(upload_id):
            return _commit_chunk(drop_dir, upload_id, offset, tmp, sha256)
    finally:
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            pass


def _commit_chunk(drop_dir: Path, upload_id: str, offset: int, tmp: Path,
                  sha256: str | None) -> dict:
    state = session_state(drop_dir, upload_id)
    if state is None:
        raise UploadRefused(404, "upload session not found")
    if state.get("file"):
        raise UploadRefused(409, "upload already complete", state["received"])
    n = tmp.stat().st_size
    if n == 0:
        raise UploadRefused(400, "empty chunk", state["received"])
    if offset != state["received"]:
        raise UploadRefused(409, "offset does not match the bytes received", state["received"])
    if offset + n > state["size"]:
        raise UploadRefused(400, "chunk runs past the declared file size", state["received"])
    if sha256:
        h = hashlib.sha256()
        with open(tmp, "rb") as f:
            for block in iter(lambda: f.read(1 << 20), b""):
                h.update(block)
        if h.hexdigest() != sha256.strip().lower():
            raise UploadRefused(422, "chunk sha256 does not match", state["received"])
    sdir = session_dir(drop_dir, upload_id)
    assert sdir is not None
    if offset == 0:
        _RUNNING[upload_id] = [hashlib.sha256(), 0]
    running = _RUNNING.get(upload_id)
    if running is not None and running[1] != offset:
        running = None  # out of step (e.g. a restart mid-upload): hash at finish
        _RUNNING.pop(upload_id, None)
    try:
        with open(_part(sdir), "ab") as out, open(tmp, "rb") as src:
            for block in iter(lambda: src.read(1 << 20), b""):
                out.write(block)
                if running is not None:
                    running[0].update(block)
                    running[1] += len(block)
    except BaseException:
        _RUNNING.pop(upload_id, None)
        raise
    state["received"] += n
    return state


def finish_upload(drop_dir: Path, upload_id: str) -> dict:
    """Move a complete session's file into the drop: {name, size, mime, sha256}.

    The sha256 comes from the running hash the chunks fed; the file is read
    from disk only when that hash is missing (the server restarted during
    the upload). It is recorded for finish_record (record_sum).
    """
    with _session_lock(upload_id):
        rec = _finish_upload(drop_dir, upload_id)
    _forget_session(upload_id)
    return rec


def _finish_upload(drop_dir: Path, upload_id: str) -> dict:
    state = session_state(drop_dir, upload_id)
    if state is None:
        raise UploadRefused(404, "upload session not found")
    if state.get("file"):
        return state["file"]
    if state["received"] != state["size"]:
        raise UploadRefused(409, "upload is not complete", state["received"])
    sdir = session_dir(drop_dir, upload_id)
    assert sdir is not None
    part = _part(sdir)
    running = _RUNNING.get(upload_id)
    if running is not None and running[1] == state["size"]:
        sha = running[0].hexdigest()
    else:
        sha = hash_file(part)
    mime = mime_label(_head(part), state["name"])
    rec = {"name": state["name"], "size": state["size"], "mime": mime,
           "sha256": sha}
    part.rename(drop_dir / state["name"])
    record_sum(drop_dir, state["name"], sha)
    (uploads_dir(drop_dir) / f"{upload_id}.done.json").write_text(json.dumps(rec))
    shutil.rmtree(sdir, ignore_errors=True)
    return rec


def clear_uploads(drop_dir: Path) -> None:
    """Drop every session record of a finished drop (open ones are abandoned)."""
    shutil.rmtree(uploads_dir(drop_dir), ignore_errors=True)


def cancel_upload(drop_dir: Path, upload_id: str) -> bool:
    """Delete a session and its partial file. True when one existed."""
    sdir = session_dir(drop_dir, upload_id)
    if sdir is None or not sdir.is_dir():
        return False
    shutil.rmtree(sdir, ignore_errors=True)
    _forget_session(upload_id)
    return True


def _last_write(sdir: Path) -> float:
    latest = 0.0
    try:
        for p in [sdir, *(sdir.iterdir() if sdir.is_dir() else [])]:
            latest = max(latest, p.stat().st_mtime)
    except OSError:
        pass
    return latest


def sweep_uploads(drops: Path, now: float | None = None,
                  ttl: int = UPLOAD_TTL_SECONDS) -> list[Path]:
    """Delete upload sessions nobody has written to for ``ttl`` seconds.

    Returns the folders removed. Runs when a session starts and when a drop
    is finished; nothing else needs to schedule it.
    """
    now = time.time() if now is None else now
    removed: list[Path] = []
    try:
        drop_dirs = [d for d in drops.iterdir() if d.is_dir() and d.name.isdigit()]
    except OSError:
        return removed
    for d in drop_dirs:
        ud = uploads_dir(d)
        if not ud.is_dir():
            continue
        for sdir in list(ud.iterdir()):
            if sdir.is_dir() and now - _last_write(sdir) > ttl:
                shutil.rmtree(sdir, ignore_errors=True)
                _forget_session(sdir.name)
                removed.append(sdir)
            elif sdir.is_file() and now - _last_write(sdir) > ttl:
                sdir.unlink(missing_ok=True)
                removed.append(sdir)
        try:
            ud.rmdir()  # only succeeds when empty
        except OSError:
            pass
    return removed
