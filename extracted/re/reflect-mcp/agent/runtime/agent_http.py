# @scry.entry
# id: design.agent-http-service~7c4a1e62
# kind: design
# status: active
# weight: 0.9
# tags: ["scope:runtime", "runtime", "topic:reflect-agent", "reflect-agent", "topic:droplet", "droplet", "topic:fr2-10", "fr2-10", "topic:fr2-11", "fr2-11", "topic:http-service", "http-service"]
# summary: >
#   Droplet-side reflect-agent HTTP service. Serves FR2.10 (documents.list) and FR2.11 (documents.get)
#   from live filesystem state at agent/runtime/tracks/ (including per-track reports/), agent/reports/, etc. Bound to 0.0.0.0:8443,
#   self-signed TLS (openssl), bearer-secret auth via REFLECT_AGENT_SECRET env. customer-instance-worker
#   proxies in front; this is the FS-truth backend. Also: reflect-agent, droplet HTTP, FR2.10, FR2.11,
#   documents.list, documents.get, INV-MIRROR-IS-CACHE, customer-instance-worker backend
# rationale: >
#   Cloudflare Workers have no filesystem access, but INV-MIRROR-IS-CACHE forbids the worker from
#   reading the dashboard-worker mirror for FR2.10/FR2.11. Live customer instance state must be served
#   from the droplet itself. This module is that service.
# applies: serving FR2.10/FR2.11, building droplet-side endpoints, customer-instance-worker proxy targets, reading documents from live instance state
# seeded_questions:
#   - "Where does the droplet serve FR2.10 from?"
#   - "How does the reflect-agent authenticate requests?"
#   - "What kinds does reflect-agent enumerate?"
#   - "How is the opaque cursor implemented?"
#   - "Where is REFLECT_AGENT_SECRET read?"
# @scry.entry.end

"""
reflect-agent — droplet-side HTTP service for FR2.10/FR2.11.

Run with: `reflect-agent` (or `python -m agent.runtime.agent_http`)

Environment:
    REFLECT_AGENT_SECRET    Required. Bearer secret for incoming requests.
    REFLECT_AGENT_ROOT      Optional. Filesystem root for the agent/ directory
                            being served. Defaults to detection of the running
                            reflect project under ~/.acp/projects/reflection/agent
                            or $PWD/agent.
    REFLECT_AGENT_HOST      Default 0.0.0.0
    REFLECT_AGENT_PORT      Default 8443
    REFLECT_AGENT_CERT      Default {agent}/runtime/tls/reflect-agent.crt
    REFLECT_AGENT_KEY       Default {agent}/runtime/tls/reflect-agent.key
    REFLECT_AGENT_PLAINTEXT If set ("1"), skip TLS (HTTP). For local testing.
"""

from __future__ import annotations

import base64
import glob
import json
import os
import secrets as _secrets
import ssl
import subprocess
import sys
import time
from datetime import date, datetime
from pathlib import Path
from typing import Any

import yaml
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

from agent.lib.inbox_protocol import read_kind


# ---- Configuration --------------------------------------------------------


def _resolve_agent_root() -> Path:
    env = os.environ.get("REFLECT_AGENT_ROOT")
    if env:
        return Path(env).resolve()
    # canonical droplet layout
    candidate = Path.home() / ".acp" / "projects" / "reflection" / "agent"
    if candidate.exists():
        return candidate.resolve()
    # local dev fallback
    cwd_candidate = Path.cwd() / "agent"
    if cwd_candidate.exists():
        return cwd_candidate.resolve()
    raise RuntimeError(
        "Cannot resolve REFLECT_AGENT_ROOT — set the env var to the live "
        "agent/ directory path."
    )


AGENT_ROOT: Path | None = None  # set in main()
BEARER_SECRET: str | None = None
MAX_LIMIT = 500
DEFAULT_LIMIT = 100
KINDS = (
    "track",
    "deliverable",
    "inbox_message",
    "decision",
    "wake_event",
    "report",
    "followup",
)


# ---- FR6 error envelopes --------------------------------------------------


def _err(code: int, kind: str, message: str, detail: dict | None = None) -> JSONResponse:
    body: dict[str, Any] = {
        "schema_version": 1,
        "error": {"kind": kind, "message": message},
    }
    if detail is not None:
        body["error"]["detail"] = detail
    return JSONResponse(status_code=code, content=body)


# ---- Markdown frontmatter parsing -----------------------------------------


def _split_frontmatter(text: str) -> tuple[dict, str]:
    """Return (frontmatter_dict, body_str). Tolerant of absent frontmatter."""
    if not text.startswith("---\n") and not text.startswith("---\r\n"):
        return {}, text
    lines = text.split("\n")
    if lines[0].strip() != "---":
        return {}, text
    end = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end = i
            break
    if end is None:
        return {}, text
    fm_raw = "\n".join(lines[1:end])
    body = "\n".join(lines[end + 1 :])
    try:
        fm = yaml.safe_load(fm_raw) or {}
        if not isinstance(fm, dict):
            fm = {"_raw": fm}
    except yaml.YAMLError:
        fm = {"_raw_error": "yaml parse failed", "_raw": fm_raw}
    return fm, body


def _mtime_ms(p: Path) -> int:
    try:
        return int(p.stat().st_mtime * 1000)
    except OSError:
        return 0


# ---- Source readers (one per kind) ----------------------------------------


def _tracks_dir() -> Path:
    return AGENT_ROOT / "runtime" / "tracks"


def _list_track_names() -> list[str]:
    td = _tracks_dir()
    if not td.exists():
        return []
    return sorted(
        d.name for d in td.iterdir()
        if d.is_dir() and not d.is_symlink() and not d.name.startswith(".")
    )


def _read_yaml(p: Path) -> dict:
    try:
        with p.open() as f:
            data = yaml.safe_load(f) or {}
        return data if isinstance(data, dict) else {"_value": data}
    except (OSError, yaml.YAMLError) as e:
        return {"_read_error": str(e)}


def _read_md(p: Path) -> tuple[dict, str]:
    try:
        return _split_frontmatter(p.read_text(encoding="utf-8", errors="replace"))
    except OSError:
        return {}, ""


def _jsonable(obj: Any) -> Any:
    """Coerce YAML-loaded values into JSON-serializable shapes.

    YAML's safe_load returns native datetime/date for ISO-shaped scalars,
    which json.dumps refuses. Stringify them to ISO 8601; recurse through
    dicts/lists/tuples.
    """
    if isinstance(obj, (datetime, date)):
        return obj.isoformat()
    if isinstance(obj, dict):
        return {str(k): _jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_jsonable(v) for v in obj]
    return obj


def _doc_struct(id_: str, fields: dict, mtime_ms: int) -> dict:
    return {"id": id_, "fields": _jsonable(fields), "mtime_unix_ms": mtime_ms}


def _doc_md(id_: str, path_rel: str, fm: dict, body: str, mtime_ms: int) -> dict:
    return {
        "id": id_,
        "path": path_rel,
        "frontmatter": fm,
        "body": body,
        "mtime_unix_ms": mtime_ms,
    }


def _filter_track(filt: dict | None, name: str) -> bool:
    if not filt:
        return True
    want = filt.get("name")
    return (want is None) or (want == name)


def _filter_string(filt: dict | None, key: str, value: Any) -> bool:
    if not filt or key not in filt or filt[key] is None:
        return True
    return filt[key] == value


def _enumerate_documents(kind: str, filt: dict | None) -> list[dict]:
    """Return a list of document payloads for the given kind, filtered."""
    if kind == "track":
        out = []
        for name in _list_track_names():
            if not _filter_track(filt, name):
                continue
            sp = _tracks_dir() / name / "status.yaml"
            if not sp.exists():
                continue
            fields = _read_yaml(sp)
            fields.setdefault("name", name)
            out.append(_doc_struct(name, fields, _mtime_ms(sp)))
        return out

    if kind == "deliverable":
        out = []
        for tname in _list_track_names():
            if not _filter_string(filt, "track", tname):
                continue
            ddir = _tracks_dir() / tname / "deliverables"
            if not ddir.exists():
                continue
            for f in sorted(ddir.glob("*.yaml")):
                fields = _read_yaml(f)
                if not _filter_string(filt, "status", fields.get("status")):
                    continue
                did = str(fields.get("id") or f.stem)
                fields.setdefault("track", tname)
                out.append(_doc_struct(did, fields, _mtime_ms(f)))
        return out

    if kind == "inbox_message":
        out = []
        for tname in _list_track_names():
            if not _filter_string(filt, "track", tname):
                continue
            inbox = _tracks_dir() / tname / "inbox"
            want_consumed = (filt or {}).get("consumed")
            scope_dirs = []
            if want_consumed is None:
                scope_dirs.append((inbox, False))
                scope_dirs.append((inbox / ".consumed", True))
            elif want_consumed:
                scope_dirs.append((inbox / ".consumed", True))
            else:
                scope_dirs.append((inbox, False))
            for d, _is_consumed in scope_dirs:
                if not d.exists():
                    continue
                for f in sorted(d.glob("*.md")):
                    fm, body = _read_md(f)
                    rel = str(f.relative_to(_tracks_dir() / tname))
                    out.append(_doc_md(
                        f"{tname}/{f.name}", rel, fm, body, _mtime_ms(f)
                    ))
        return out

    if kind == "decision":
        out = []
        for tname in _list_track_names():
            if not _filter_string(filt, "track", tname):
                continue
            df = _tracks_dir() / tname / "state" / "decisions.yaml"
            if not df.exists():
                continue
            try:
                raw = yaml.safe_load(df.read_text()) or []
            except (OSError, yaml.YAMLError):
                raw = []
            if not isinstance(raw, list):
                raw = []
            mt = _mtime_ms(df)
            for rec in raw:
                if not isinstance(rec, dict):
                    continue
                did = str(rec.get("id") or "")
                rec.setdefault("track", tname)
                out.append(_doc_struct(f"{tname}/{did}", rec, mt))
        return out

    if kind == "wake_event":
        out = []
        since = (filt or {}).get("since")
        for tname in _list_track_names():
            if not _filter_string(filt, "track", tname):
                continue
            wf = _tracks_dir() / tname / "state" / "wake.jsonl"
            if not wf.exists():
                continue
            mt = _mtime_ms(wf)
            try:
                lines = wf.read_text(encoding="utf-8", errors="replace").splitlines()
            except OSError:
                continue
            for idx, line in enumerate(lines):
                line = line.strip()
                if not line:
                    continue
                try:
                    rec = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if not isinstance(rec, dict):
                    continue
                if since is not None:
                    ts = rec.get("at") or rec.get("ts")
                    if isinstance(ts, (int, float)) and ts < since:
                        continue
                rec.setdefault("track", tname)
                rid = str(rec.get("id") or rec.get("wake_id") or f"{tname}/{idx}")
                out.append(_doc_struct(f"{tname}/{rid}", rec, mt))
        return out

    if kind == "report":
        out = []
        rdir = AGENT_ROOT / "reports"
        if not rdir.exists():
            return out
        since = (filt or {}).get("since")
        want_track = (filt or {}).get("track")
        for f in sorted(rdir.glob("*.md")):
            mt = _mtime_ms(f)
            if since is not None and (mt // 1000) < since:
                continue
            fm, body = _read_md(f)
            if want_track:
                # heuristic: filename slug contains track name
                if want_track not in f.name and fm.get("track") != want_track:
                    continue
            out.append(_doc_md(f.name, f"reports/{f.name}", fm, body, mt))
        return out

    if kind == "followup":
        out = []
        want_status = (filt or {}).get("status")
        for tname in _list_track_names():
            if not _filter_string(filt, "track", tname):
                continue
            fdir = _tracks_dir() / tname / "followup"
            if not fdir.exists():
                continue
            buckets = []
            if want_status is None:
                buckets.append((fdir, "open"))
                buckets.append((fdir / ".completed", "completed"))
                buckets.append((fdir / "blocked-on-trigger", "blocked"))
            elif want_status == "open":
                buckets.append((fdir, "open"))
            elif want_status == "completed":
                buckets.append((fdir / ".completed", "completed"))
            elif want_status == "blocked":
                buckets.append((fdir / "blocked-on-trigger", "blocked"))
            for d, status in buckets:
                if not d.exists():
                    continue
                for f in sorted(d.glob("*.md")):
                    fm, body = _read_md(f)
                    fm.setdefault("status", status)
                    rel = str(f.relative_to(_tracks_dir() / tname))
                    out.append(_doc_md(
                        f"{tname}/{f.name}", rel, fm, body, _mtime_ms(f)
                    ))
        return out

    raise ValueError(f"unknown kind: {kind}")


def _get_document(kind: str, doc_id: str) -> dict | None:
    """Single-item fetch. Returns payload or None."""
    # Brute-force: enumerate and match id. The instance is small enough that
    # this is acceptable for Phase 1; optimize later if needed.
    for item in _enumerate_documents(kind, None):
        if item.get("id") == doc_id:
            return item
    return None


# ---- Cursor (opaque base64-encoded offset) --------------------------------


def _encode_cursor(offset: int) -> str:
    return base64.urlsafe_b64encode(f"o:{offset}".encode()).decode().rstrip("=")


def _decode_cursor(cursor: str | None) -> int:
    if not cursor:
        return 0
    try:
        pad = "=" * (-len(cursor) % 4)
        raw = base64.urlsafe_b64decode(cursor + pad).decode()
        if not raw.startswith("o:"):
            return 0
        return max(0, int(raw[2:]))
    except (ValueError, UnicodeDecodeError):
        return 0


# ---- FastAPI app ----------------------------------------------------------


app = FastAPI(title="reflect-agent", version="1")


def _check_auth(request: Request) -> JSONResponse | None:
    auth = request.headers.get("authorization", "")
    if not auth.startswith("Bearer "):
        return _err(401, "auth", "missing or malformed Authorization header")
    presented = auth[len("Bearer ") :].strip()
    if not BEARER_SECRET or not _secrets.compare_digest(presented, BEARER_SECRET):
        return _err(401, "auth", "invalid bearer secret")
    return None


@app.get("/healthz")
def healthz() -> dict:
    return {"ok": True, "service": "reflect-agent", "agent_root": str(AGENT_ROOT)}


@app.post("/documents.list")
async def documents_list(request: Request) -> JSONResponse:
    auth_err = _check_auth(request)
    if auth_err is not None:
        return auth_err
    try:
        body = await request.json()
    except Exception:
        return _err(400, "schema_mismatch", "invalid JSON body")
    if not isinstance(body, dict):
        return _err(400, "schema_mismatch", "body must be object")
    kind = body.get("kind")
    if kind not in KINDS:
        return _err(
            400,
            "schema_mismatch",
            f"unknown kind: {kind!r}",
            detail={"reason": "unknown_kind"},
        )
    filt = body.get("filter") or {}
    if filt is not None and not isinstance(filt, dict):
        filt = {}
    limit = body.get("limit", DEFAULT_LIMIT)
    try:
        limit = int(limit)
    except (TypeError, ValueError):
        limit = DEFAULT_LIMIT
    if limit < 1:
        limit = DEFAULT_LIMIT
    if limit > MAX_LIMIT:
        limit = MAX_LIMIT
    cursor = body.get("cursor")
    offset = _decode_cursor(cursor)
    try:
        all_items = _enumerate_documents(kind, filt)
    except Exception as e:  # noqa: BLE001
        return _err(500, "internal", f"enumeration failed: {e}")
    page = all_items[offset : offset + limit]
    next_cursor = (
        _encode_cursor(offset + limit) if (offset + limit) < len(all_items) else None
    )
    return JSONResponse(
        {
            "schema_version": 1,
            "kind": kind,
            "items": page,
            "next_cursor": next_cursor,
        }
    )


@app.post("/documents.get")
async def documents_get(request: Request) -> JSONResponse:
    auth_err = _check_auth(request)
    if auth_err is not None:
        return auth_err
    try:
        body = await request.json()
    except Exception:
        return _err(400, "schema_mismatch", "invalid JSON body")
    if not isinstance(body, dict):
        return _err(400, "schema_mismatch", "body must be object")
    kind = body.get("kind")
    if kind not in KINDS:
        return _err(
            400,
            "schema_mismatch",
            f"unknown kind: {kind!r}",
            detail={"reason": "unknown_kind"},
        )
    doc_id = body.get("id")
    if not isinstance(doc_id, str) or not doc_id:
        return _err(400, "schema_mismatch", "id must be non-empty string")
    try:
        item = _get_document(kind, doc_id)
    except Exception as e:  # noqa: BLE001
        return _err(500, "internal", f"fetch failed: {e}")
    if item is None:
        return _err(404, "not_found", f"no {kind} with id {doc_id!r}")
    return JSONResponse({"schema_version": 1, "item": item})


# ---- v0.5.30: tracks/inbox/wakes/wake-log endpoints -----------------------
#
# These mirror the documents.* pattern but expose dedicated routes that
# the Chat agent's MCP tools (list_tracks, list_inbox, list_recent_wakes)
# and the dashboard wake-tail panel call. They are GET-shaped because the
# dashboard proxy chain forwards GETs through to these routes verbatim.
#
# Bound to FR2.10/FR2.11 family of spec.dashboard-customer-instance-api.
# @scry.bind impl-tracks-list~v0530a01 spec.dashboard-customer-instance-api~d2e02707#FR2.10
# @scry.bind impl-inbox-list~v0530a02 spec.dashboard-customer-instance-api~d2e02707#FR2.10
# @scry.bind impl-recent-wakes~v0530a03 spec.dashboard-customer-instance-api~d2e02707#FR2.10
# @scry.bind impl-wakes-tail~v0530a04 spec.dashboard-customer-instance-api~d2e02707#FR2.13


def _read_text_safe(p: Path) -> str:
    try:
        return p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def _count_md(d: Path) -> int:
    if not d.exists():
        return 0
    try:
        return sum(1 for f in d.iterdir() if f.is_file() and f.suffix == ".md")
    except OSError:
        return 0


def _read_yaml_or_empty(p: Path) -> dict:
    if not p.exists():
        return {}
    data = _read_yaml(p)
    return data if isinstance(data, dict) else {}


@app.get("/tracks.list")
async def tracks_list(request: Request) -> JSONResponse:
    """Enumerate live tracks with status + backlog counts.

    Skips the originator track (has human.flag). Backlog counts follow the
    inbox+followup protocol: pending_inbox excludes .consumed/; pending_followup
    excludes .completed/ and blocked-on-trigger/.
    """
    auth_err = _check_auth(request)
    if auth_err is not None:
        return auth_err
    try:
        items: list[dict] = []
        for name in _list_track_names():
            tdir = _tracks_dir() / name
            if (tdir / "human.flag").exists():
                continue
            status = _read_yaml_or_empty(tdir / "status.yaml")
            last_wake_p = tdir / "last-wake.timestamp"
            next_wake_p = tdir / "next-wake-by.timestamp"
            last_wake_at = _read_text_safe(last_wake_p).strip() if last_wake_p.exists() else None
            next_wake_by = _read_text_safe(next_wake_p).strip() if next_wake_p.exists() else None
            item = {
                "name": name,
                "enabled": status.get("enabled"),
                "focus": status.get("focus"),
                "plan": status.get("plan"),
                "blocked_on": status.get("blocked_on"),
                "last_wake_at": last_wake_at,
                "next_wake_by": next_wake_by,
                "pending_inbox_count": _count_md(tdir / "inbox"),
                "pending_followup_count": _count_md(tdir / "followup"),
            }
            items.append(_jsonable(item))
        return JSONResponse({"schema_version": 1, "items": items})
    except Exception as e:  # noqa: BLE001
        return _err(500, "internal", f"tracks.list failed: {e}")


@app.get("/inbox.list")
async def inbox_list(request: Request) -> JSONResponse:
    """Return up to 100 most recent inbox messages for a track.

    Query: track=NAME (required). Excludes .consumed/. Sorted by frontmatter
    `at` ascending; caps to 100 most recent.
    """
    auth_err = _check_auth(request)
    if auth_err is not None:
        return auth_err
    track = request.query_params.get("track")
    if not track:
        return _err(400, "schema_mismatch", "track query param is required")
    try:
        inbox = _tracks_dir() / track / "inbox"
        if not inbox.exists():
            return JSONResponse({"schema_version": 1, "track": track, "items": []})
        rows: list[tuple[str, dict]] = []
        for f in inbox.iterdir():
            if not (f.is_file() and f.suffix == ".md"):
                continue
            fm, _body = _read_md(f)
            at = fm.get("at")
            try:
                stat = f.stat()
                size_bytes = stat.st_size
                mtime_ms = int(stat.st_mtime * 1000)
            except OSError:
                size_bytes = 0
                mtime_ms = 0
            row = {
                "filename": f.name,
                "from": fm.get("from"),
                "to": fm.get("to"),
                "at": at,
                "kind": read_kind(fm.get("kind")) or None,
                "subject": fm.get("subject"),
                "size_bytes": size_bytes,
                "mtime_unix_ms": mtime_ms,
            }
            rows.append((str(at) if at is not None else "", row))
        rows.sort(key=lambda r: r[0])
        items = [_jsonable(r[1]) for r in rows][-100:]
        return JSONResponse({"schema_version": 1, "track": track, "items": items})
    except Exception as e:  # noqa: BLE001
        return _err(500, "internal", f"inbox.list failed: {e}")


@app.get("/recent_wakes")
async def recent_wakes(request: Request) -> JSONResponse:
    """Return the latest N entries from agent/runtime/heartbeat.log.

    Query: limit (default 20, max 500), track (optional filter).
    Heartbeat format: `{ISO_timestamp}\\t{slug}\\t{n}\\t{report_path}`.
    Returns newest-first.
    """
    auth_err = _check_auth(request)
    if auth_err is not None:
        return auth_err
    try:
        limit = int(request.query_params.get("limit", "20"))
    except (TypeError, ValueError):
        limit = 20
    limit = max(1, min(limit, MAX_LIMIT))
    track = request.query_params.get("track")
    try:
        # Canonical heartbeat path is the scry driver runtime; older docs
        # cite agent/runtime/heartbeat.log — check both.
        hb_candidates = [
            AGENT_ROOT / "drivers" / "@local" / "scry" / "runtime" / "heartbeat.log",
            AGENT_ROOT / "runtime" / "heartbeat.log",
        ]
        hb = next((p for p in hb_candidates if p.exists()), None)
        if hb is None:
            return JSONResponse({"schema_version": 1, "items": []})
        lines = _read_text_safe(hb).splitlines()
        items: list[dict] = []
        for line in reversed(lines):
            if len(items) >= limit:
                break
            parts = line.split("\t")
            if len(parts) < 4:
                continue
            ts, slug, _n, report_path = parts[0], parts[1], parts[2], parts[3]
            if track and slug != track:
                continue
            entry: dict[str, Any] = {
                "timestamp": ts,
                "track": slug,
                "report_path": report_path,
            }
            # Optional summary from report frontmatter if present.
            rp = AGENT_ROOT / report_path if not report_path.startswith("/") else Path(report_path)
            if rp.exists():
                try:
                    fm, _body = _read_md(rp)
                    if isinstance(fm, dict):
                        s = fm.get("summary")
                        if s:
                            entry["summary"] = s
                except Exception:  # noqa: BLE001
                    pass
            items.append(_jsonable(entry))
        return JSONResponse({"schema_version": 1, "items": items})
    except Exception as e:  # noqa: BLE001
        return _err(500, "internal", f"recent_wakes failed: {e}")


def _do_wakes_tail(track: str, since_byte: int, max_bytes: int) -> JSONResponse:
    """Shared core for GET/POST /wakes.tail."""
    since_byte = max(0, since_byte)
    max_bytes = max(1, min(max_bytes, 1_000_000))
    log_path = Path(f"/tmp/reflect-tick-{track}.log")
    if not log_path.exists():
        return _err(404, "not_found", f"no session log at {log_path}")
    try:
        size = log_path.stat().st_size
        if since_byte > size:
            return JSONResponse({
                "schema_version": 1,
                "track": track,
                "lines": [],
                "next_byte": size,
                "eof": True,
                "rewound": True,
            })
        with log_path.open("rb") as f:
            f.seek(since_byte)
            chunk = f.read(max_bytes)
        next_byte = since_byte + len(chunk)
        eof = next_byte >= size
        text = chunk.decode("utf-8", errors="replace")
        if not eof and not text.endswith("\n"):
            cut = text.rfind("\n")
            if cut >= 0:
                kept = text[: cut + 1]
                next_byte = since_byte + len(kept.encode("utf-8", errors="replace"))
                text = kept
        lines = text.split("\n")
        if lines and lines[-1] == "":
            lines.pop()
        return JSONResponse({
            "schema_version": 1,
            "track": track,
            "lines": lines,
            "next_byte": next_byte,
            "eof": eof,
        })
    except Exception as e:  # noqa: BLE001
        return _err(500, "internal", f"wakes.tail failed: {e}")


@app.get("/wakes.tail")
async def wakes_tail(request: Request) -> JSONResponse:
    """Tail the session log for a track (GET — query params)."""
    auth_err = _check_auth(request)
    if auth_err is not None:
        return auth_err
    track = request.query_params.get("track")
    if not track:
        return _err(400, "schema_mismatch", "track query param is required")
    try:
        since_byte = int(request.query_params.get("since_byte", "0"))
    except (TypeError, ValueError):
        since_byte = 0
    try:
        max_bytes = int(request.query_params.get("max_bytes", "65536"))
    except (TypeError, ValueError):
        max_bytes = 65536
    return _do_wakes_tail(track, since_byte, max_bytes)


# ---- v0.5.31: POST variants for tracks/inbox/wakes list -------------------
#
# The reflecttech.ai Cloudflare Worker boundary proxies forward POSTs
# with JSON body {schema_version, filters} to /tracks.list, /inbox.list,
# and /wakes.list. The earlier GET routes stay (used by direct curl /
# internal callers); these POST routes wrap the same logic for the
# proxy-chain caller path.
#
# @scry.bind impl-tracks-list-post~v0531a01 spec.dashboard-customer-instance-api~d2e02707#FR2.14
# @scry.bind impl-inbox-list-post~v0531a02 spec.dashboard-customer-instance-api~d2e02707#FR2.15
# @scry.bind impl-wakes-list-post~v0531a03 spec.dashboard-customer-instance-api~d2e02707#FR2.16


async def _parse_post_filters(request: Request) -> tuple[dict, JSONResponse | None]:
    try:
        body = await request.json()
    except Exception:
        return {}, _err(400, "schema_mismatch", "invalid JSON body")
    if not isinstance(body, dict):
        return {}, _err(400, "schema_mismatch", "body must be object")
    filt = body.get("filters") or {}
    if not isinstance(filt, dict):
        filt = {}
    return filt, None


def _build_tracks_list() -> list[dict]:
    items: list[dict] = []
    for name in _list_track_names():
        tdir = _tracks_dir() / name
        if (tdir / "human.flag").exists():
            continue
        status = _read_yaml_or_empty(tdir / "status.yaml")
        last_wake_p = tdir / "last-wake.timestamp"
        next_wake_p = tdir / "next-wake-by.timestamp"
        last_wake_at = _read_text_safe(last_wake_p).strip() if last_wake_p.exists() else None
        next_wake_by = _read_text_safe(next_wake_p).strip() if next_wake_p.exists() else None
        items.append(_jsonable({
            "name": name,
            "enabled": status.get("enabled"),
            "focus": status.get("focus"),
            "plan": status.get("plan"),
            "blocked_on": status.get("blocked_on"),
            "last_wake_at": last_wake_at,
            "next_wake_by": next_wake_by,
            "pending_inbox_count": _count_md(tdir / "inbox"),
            "pending_followup_count": _count_md(tdir / "followup"),
        }))
    return items


def _build_inbox_list(track: str) -> list[dict]:
    inbox = _tracks_dir() / track / "inbox"
    if not inbox.exists():
        return []
    rows: list[tuple[str, dict]] = []
    for f in inbox.iterdir():
        if not (f.is_file() and f.suffix == ".md"):
            continue
        fm, _body = _read_md(f)
        at = fm.get("at")
        try:
            stat = f.stat()
            size_bytes = stat.st_size
            mtime_ms = int(stat.st_mtime * 1000)
        except OSError:
            size_bytes = 0
            mtime_ms = 0
        row = {
            "filename": f.name,
            "from": fm.get("from"),
            "to": fm.get("to"),
            "at": at,
            "kind": read_kind(fm.get("kind")) or None,
            "subject": fm.get("subject"),
            "size_bytes": size_bytes,
            "mtime_unix_ms": mtime_ms,
        }
        rows.append((str(at) if at is not None else "", row))
    rows.sort(key=lambda r: r[0])
    return [_jsonable(r[1]) for r in rows][-100:]


def _build_recent_wakes(limit: int, track: str | None) -> list[dict]:
    hb_candidates = [
        AGENT_ROOT / "drivers" / "@local" / "scry" / "runtime" / "heartbeat.log",
        AGENT_ROOT / "runtime" / "heartbeat.log",
    ]
    hb = next((p for p in hb_candidates if p.exists()), None)
    if hb is None:
        return []
    lines = _read_text_safe(hb).splitlines()
    items: list[dict] = []
    for line in reversed(lines):
        if len(items) >= limit:
            break
        parts = line.split("\t")
        if len(parts) < 4:
            continue
        ts, slug, _n, report_path = parts[0], parts[1], parts[2], parts[3]
        if track and slug != track:
            continue
        entry: dict[str, Any] = {
            "timestamp": ts,
            "track": slug,
            "report_path": report_path,
        }
        rp = AGENT_ROOT / report_path if not report_path.startswith("/") else Path(report_path)
        if rp.exists():
            try:
                fm, _body = _read_md(rp)
                if isinstance(fm, dict):
                    s = fm.get("summary")
                    if s:
                        entry["summary"] = s
            except Exception:  # noqa: BLE001
                pass
        items.append(_jsonable(entry))
    return items


@app.post("/tracks.list")
async def tracks_list_post(request: Request) -> JSONResponse:
    auth_err = _check_auth(request)
    if auth_err is not None:
        return auth_err
    _filt, err = await _parse_post_filters(request)
    if err is not None:
        return err
    try:
        return JSONResponse({"schema_version": 1, "items": _build_tracks_list()})
    except Exception as e:  # noqa: BLE001
        return _err(500, "internal", f"tracks.list failed: {e}")


@app.post("/inbox.list")
async def inbox_list_post(request: Request) -> JSONResponse:
    auth_err = _check_auth(request)
    if auth_err is not None:
        return auth_err
    filt, err = await _parse_post_filters(request)
    if err is not None:
        return err
    track = filt.get("track")
    if not isinstance(track, str) or not track:
        return _err(400, "schema_mismatch", "filters.track must be non-empty string")
    try:
        return JSONResponse({
            "schema_version": 1,
            "track": track,
            "items": _build_inbox_list(track),
        })
    except Exception as e:  # noqa: BLE001
        return _err(500, "internal", f"inbox.list failed: {e}")


@app.post("/wakes.list")
async def wakes_list_post(request: Request) -> JSONResponse:
    auth_err = _check_auth(request)
    if auth_err is not None:
        return auth_err
    filt, err = await _parse_post_filters(request)
    if err is not None:
        return err
    track = filt.get("track")
    if track is not None and not isinstance(track, str):
        track = None
    try:
        limit = int(filt.get("limit", 20))
    except (TypeError, ValueError):
        limit = 20
    limit = max(1, min(limit, MAX_LIMIT))
    try:
        return JSONResponse({
            "schema_version": 1,
            "items": _build_recent_wakes(limit, track),
        })
    except Exception as e:  # noqa: BLE001
        return _err(500, "internal", f"wakes.list failed: {e}")


# @scry.bind impl-wakes-tail-post~v0532a01 spec.dashboard-customer-instance-api~d2e02707#FR2.13
@app.post("/wakes.tail")
async def wakes_tail_post(request: Request) -> JSONResponse:
    """POST variant of /wakes.tail for the proxy chain.

    Body: {schema_version, filters: {track, since_byte?, max_bytes?}}
    """
    auth_err = _check_auth(request)
    if auth_err is not None:
        return auth_err
    filt, err = await _parse_post_filters(request)
    if err is not None:
        return err
    track = filt.get("track")
    if not isinstance(track, str) or not track:
        return _err(400, "schema_mismatch", "filters.track must be non-empty string")
    try:
        since_byte = int(filt.get("since_byte", 0))
    except (TypeError, ValueError):
        since_byte = 0
    try:
        max_bytes = int(filt.get("max_bytes", 65536))
    except (TypeError, ValueError):
        max_bytes = 65536
    return _do_wakes_tail(track, since_byte, max_bytes)


# ---- TLS bootstrap --------------------------------------------------------


def _ensure_cert(cert: Path, key: Path) -> None:
    if cert.exists() and key.exists():
        return
    cert.parent.mkdir(parents=True, exist_ok=True)
    # Self-signed via openssl. 10-year validity.
    cmd = [
        "openssl",
        "req",
        "-x509",
        "-newkey",
        "rsa:2048",
        "-nodes",
        "-keyout",
        str(key),
        "-out",
        str(cert),
        "-days",
        "3650",
        "-subj",
        "/CN=reflect-agent",
    ]
    subprocess.run(cmd, check=True, capture_output=True)


# ---- Entry point ----------------------------------------------------------


def main() -> int:
    global AGENT_ROOT, BEARER_SECRET
    secret = os.environ.get("REFLECT_AGENT_SECRET")
    if not secret:
        print(
            "reflect-agent: REFLECT_AGENT_SECRET env var is required",
            file=sys.stderr,
        )
        return 2
    BEARER_SECRET = secret
    AGENT_ROOT = _resolve_agent_root()
    host = os.environ.get("REFLECT_AGENT_HOST", "0.0.0.0")
    port = int(os.environ.get("REFLECT_AGENT_PORT", "8443"))
    plaintext = os.environ.get("REFLECT_AGENT_PLAINTEXT") == "1"

    import uvicorn

    print(f"reflect-agent: serving from {AGENT_ROOT} on {host}:{port}", flush=True)
    if plaintext:
        uvicorn.run(app, host=host, port=port, log_level="info")
    else:
        cert = Path(
            os.environ.get(
                "REFLECT_AGENT_CERT",
                str(AGENT_ROOT / "runtime" / "tls" / "reflect-agent.crt"),
            )
        )
        key = Path(
            os.environ.get(
                "REFLECT_AGENT_KEY",
                str(AGENT_ROOT / "runtime" / "tls" / "reflect-agent.key"),
            )
        )
        _ensure_cert(cert, key)
        uvicorn.run(
            app,
            host=host,
            port=port,
            log_level="info",
            ssl_certfile=str(cert),
            ssl_keyfile=str(key),
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
