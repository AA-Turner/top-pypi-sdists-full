# @scry.entry
# id: code.action-item-ops~2bfb88ab
# kind: code
# status: active
# weight: 0.8
# tags: ["scope:cli", "cli", "topic:action-items", "action-items",
#        "topic:blocked-work", "blocked-work", "unit-2a", "item-n",
#        "originator-track", "need-type"]
# summary: >
#   The action-item operations: create, complete, list and show for what
#   the originator has to act on. An action item is a request in the
#   question registry (action_request_file files it, action_request_close
#   closes it, action_requests reads it). This module holds the commands'
#   shared rules (need types, options, outcomes), the followup writers they
#   use, and a read-only reader of the item files closed before the move.
#   Also: action-item, item:<n>, need_type, pick, reminder, withdrawn,
#   question:<n>, closed item file, not_migrated, list_details.
# rationale: >
#   When a track waits on the originator, the answer used to reach a
#   control session and never the blocked track. A request records who
#   waits, so answering it releases the track's followup.
# applies: >
#   creating or completing an action item, changing how a blocked
#   followup is released by the originator, reading an old item file
# seeded_questions:
#   - "How do I file an action item for the originator?"
#   - "Where are action items stored?"
#   - "Which flag gives free text for an action item with options?"
#   - "What happens to an item file closed before the move?"
# @scry.entry.end
"""Action items: what the originator has to do, one registry request each.

Item files under ``<tracks>/originator/followup/`` are from before the
move into the question registry. They are read, not written:

  followup/.completed/<UTC>-item-<n>-<slug>.md   a closed item
  followup/<same name>                           never moved: run migrate
"""
from __future__ import annotations

import copy

import contextlib
import json
import os
import re
from pathlib import Path
from typing import Optional

from agent.cli.ops import followup as fu
from agent.cli.ops.followup import _parse_yaml_fm

ORIGINATOR = "originator"

# The field and flag names live here only. Question 11 (a rename of
# need_type) is still open: a rename changes these two lines.
NEED_TYPE_KEY = "need_type"
NEED_TYPE_FLAG = "--need-type"
NEED_TYPES = ("pick", "test", "key", "drop", "go-ahead", "info", "reminder")
VIAS = ("email", "voice", "chat", "dash")
FREE_TEXT_FLAG = "--text"
# Whether the filing track's work was done when it filed the item
# (directive 59cfdfeb): a thread shows blocked on its report step for
# finished work and on its commitment step for stopped work.
WORK_KEY, WORK_FLAG = "work", "--work"
WORK_VALUES = ("finished", "stopped")
WORK_HELP = ("finished: you have done everything you can before the originator "
             "answers (what is left is their OK, test or act, and what that sets "
             "off); stopped: you cannot go on with this work until they answer")
# Outcomes the dashboard's buttons record, beside letter, text, withdrawn.
BUTTON_KINDS = {"verified": "verified", "failed": "didn't work", "dropped": "dropped"}
CREATE_DEPRECATED = (
    "action-item create is deprecated and will be removed: action items are "
    "questions now. To wait on the originator run `reflect question mint "
    "'<what they decide or do>' --followup <name> --work <finished|stopped>` "
    "(MCP: question action=mint with followup); --need-type and --kind do for "
    "a test, key, drop or reminder. This call filed a registry question.")

_ITEM_NAME_RE = re.compile(r"-item-(\d+)-")
_ITEM_REF_RE = re.compile(r"^(?:item:)?(\d+)$")
_LETTER_RE = re.compile(r"^[a-z]{1,2}$")
_DUE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class ItemError(Exception):
    def __init__(self, code: str, message: str, **extra):
        super().__init__(message)
        self.code, self.message, self.extra = code, message, extra

    def result(self) -> dict:
        return {"ok": False, "error": self.code, "message": self.message,
                **self.extra}


# ── paths and files ───────────────────────────────────────────────────────────

def _tracks(tracks_dir: Optional[Path]) -> Path:
    return fu._tracks_dir(tracks_dir)


def _open_dir(td: Path) -> Path:
    return td / ORIGINATOR / "followup"


def _done_dir(td: Path) -> Path:
    return _open_dir(td) / ".completed"


def _q(value: str) -> str:
    """One-line JSON string: valid YAML, safe for any text."""
    return json.dumps(" ".join(str(value).split()), ensure_ascii=False)


def item_ref(value) -> int:
    m = _ITEM_REF_RE.match(str(value).strip())
    if not m:
        raise ItemError("argument", f"not an item id: {value!r} (use item:<n>)")
    return int(m.group(1))


def is_item_file(path: Path) -> bool:
    """True when the file's frontmatter carries ``item:``."""
    try:
        hdr, _ = _parse_yaml_fm(Path(path).read_text(errors="replace"))
    except OSError:
        return False
    return "item" in hdr


# path -> ((mtime_ns, size), frontmatter, body). The dashboard reads every
# item several times a request, and parsing them was most of a second.
_fm_cache: dict[str, tuple[tuple[int, int], dict, str]] = {}


def _read_fm(path: Path) -> tuple[dict, str]:
    """(frontmatter, body) of an item file, parsed once per file version.
    The caller gets its own copy. Raises OSError."""
    st = path.stat()
    version = (st.st_mtime_ns, st.st_size)
    hit = _fm_cache.get(str(path))
    if hit is None or hit[0] != version:
        hdr, body = _parse_yaml_fm(path.read_text(errors="replace"))
        hit = _fm_cache[str(path)] = (version, hdr, body)
    return copy.deepcopy(hit[1]), hit[2]


def _scan(td: Path, *, completed: bool) -> list[tuple[Path, dict, bool]]:
    out: list[tuple[Path, dict, bool]] = []
    for folder, done in ((_open_dir(td), False), (_done_dir(td), True)):
        if done and not completed:
            continue
        if not folder.is_dir():
            continue
        for p in sorted(folder.glob("*.md")):
            if not _ITEM_NAME_RE.search(p.name):
                continue
            try:
                hdr, _ = _read_fm(p)
            except OSError:
                continue
            if "item" in hdr:
                out.append((p, hdr, done))
    return out


def find_item(td: Path, n: int) -> tuple[Path, dict, bool]:
    for p, hdr, done in _scan(td, completed=True):
        if str(hdr.get("item")) == str(n):
            return p, hdr, done
    raise ItemError("not_found", f"no action item item:{n}")


# ── option and need parsing ───────────────────────────────────────────────────

def parse_options(raw) -> list[dict]:
    out: list[dict] = []
    for o in raw or []:
        if isinstance(o, dict):
            key, text = str(o.get("key", "")).strip().lower(), str(o.get("text", "")).strip()
        else:
            key, sep, text = str(o).partition("=")
            key, text = key.strip().lower(), text.strip()
            if not sep:
                raise ItemError("argument", f"option must be 'a=text', got {o!r}")
        if not _LETTER_RE.match(key) or not text:
            raise ItemError("argument", f"option must be 'a=text', got {o!r}")
        if any(x["key"] == key for x in out):
            raise ItemError("argument", f"option letter {key} is used twice")
        out.append({"key": key, "text": " ".join(text.split())})
    return out


def _item_fields(hdr: dict) -> dict:
    return {
        "id": f"item:{hdr.get('item')}",
        "need": hdr.get("need"),
        NEED_TYPE_KEY: hdr.get(NEED_TYPE_KEY),
        "track": hdr.get("track") or None,
        "followup": hdr.get("followup") or None,
    }


def _emit(type_: str, td: Path, hdr: dict, **extra) -> None:
    fu._emit_followup_event(
        type_, track=str(hdr.get("track") or ORIGINATOR),
        payload={**_item_fields(hdr), **extra}, tracks_dir=td)


def _parse_fu_ref(ref: str) -> tuple[str, str]:
    m = re.match(r"^fu:([^/]+)/(.+)$", str(ref))
    if not m:
        raise ItemError("argument", f"bad followup reference {ref!r}")
    return m.group(1), m.group(2)


def _request_of(td: Path, n: int):
    """The registry record ``item:<n>`` names, else None: an item file."""
    from agent.cli.ops import action_requests
    return action_requests.resolve(td, n)


def item_view(ref, *, tracks_dir: Optional[Path] = None) -> tuple[dict, bool, Optional[dict]]:
    """(header, closed, registry record or None) of ``item:<n>`` or of
    ``question:<n>``, the registry record itself whatever it asks."""
    from agent.cli.ops import action_requests
    td = _tracks(tracks_dir)
    text = str(ref).strip()
    if text.startswith("question:"):
        doc = action_requests.doc_of(action_requests.root_of(td), item_ref(text[9:]))
        if doc is None:
            raise ItemError("not_found", f"no question {text[9:]}")
    else:
        n = item_ref(text)
        doc = _request_of(td, n)
        if doc is None:
            _p, hdr, done = closed_file(td, n)
            return hdr, done, None
    return action_requests.header(td, doc), doc["state"] != "open", doc


def closed_file(td: Path, n: int) -> tuple[Path, dict, bool]:
    """The closed item file ``item:<n>``. An open one is from before the
    move into the question registry: nothing but ``migrate`` writes it."""
    path, hdr, done = find_item(td, n)
    if not done:
        raise ItemError("not_migrated", f"item:{n} is an item file from before action items "
                        "moved into the question registry: run `reflect action-item migrate`")
    return path, hdr, done


# ── create ────────────────────────────────────────────────────────────────────

def _utc_file_stamp() -> str:
    return fu._utc_now().replace(":", "-")


def _normalise_need(raw: dict, followup: Optional[str]) -> dict:
    need = " ".join(str(raw.get("need") or "").split())
    if not need:
        raise ItemError("argument", "an item needs --need: what the originator has to do")
    ntype = str(raw.get("need_type") or raw.get(NEED_TYPE_KEY) or "").strip().lower()
    if ntype not in NEED_TYPES:
        raise ItemError(
            "argument",
            f"{NEED_TYPE_FLAG} must be one of {', '.join(NEED_TYPES)}, got {ntype!r}")
    options = parse_options(raw.get("options"))
    rec = str(raw.get("recommend") or "").strip().lower() or None
    if rec and rec not in [o["key"] for o in options]:
        raise ItemError("argument", f"--recommend {rec} is not one of the options")
    if ntype == "pick" and len(options) < 2:
        raise ItemError("argument", "a pick item needs at least two --option values")
    work = str(raw.get(WORK_KEY) or "").strip().lower() or None
    if work and work not in WORK_VALUES:
        raise ItemError("argument", f"{WORK_FLAG} must be finished or stopped, got {work!r}. {WORK_HELP}")
    if followup and not work:
        raise ItemError("argument", f"an item that blocks a followup needs {WORK_FLAG} finished "
                                    f"or {WORK_FLAG} stopped (`work:` in a --from file). {WORK_HELP}")
    if work and ntype == "reminder":
        raise ItemError("argument", f"a reminder takes no {WORK_FLAG}")
    due = str(raw.get("due") or "").strip() or None
    if due and not _DUE_RE.match(due):
        raise ItemError("argument", f"--due must be YYYY-MM-DD, got {due!r}")
    if ntype == "reminder":
        if followup:
            raise ItemError("argument", "a reminder waits on no followup: drop --followup")
        if options:
            raise ItemError("argument", "a reminder takes no options")
    elif due:
        raise ItemError("argument", "--due is for reminders only")
    links = [str(x).strip() for x in (raw.get("links") or raw.get("link") or []) if str(x).strip()]
    return {"need": need, "need_type": ntype, "options": options, "recommend": rec,
            "links": links, "due": due, "work": work, "body": str(raw.get("body") or "").strip(),
            "criteria": " ".join(str(raw.get("criteria") or "").split()),
            "act": str(raw.get("act") or "").strip() or None,
            "no_link_needed": str(raw.get("no_link_needed") or "").strip(),
            "no_context_needed": str(raw.get("no_context_needed") or "").strip()}


def _options_block(options: list[dict], rec: Optional[str]) -> list[str]:
    lines = []
    if rec:
        text = next((o["text"] for o in options if o["key"] == rec), "")
        lines.append(f"Recommended: {rec}) {text}")
    if options:
        lines.append("Options:")
        lines += [f"- {o['key']}) {o['text']}" for o in options]
    return lines


def _resolve_followup(track: str, name: str, instance: Optional[int], tracks_dir):
    inst, err = fu._locate_followup(
        track, name, fu._resolve_instance(instance, track), instance is not None,
        ("followup", f"followup/{fu.BLOCKED_SUBDIR_NAME}"), tracks_dir)
    if err:
        raise ItemError(err.get("error", "ambiguous"), err["message"])
    base = fu._resolve_followup_base(track, inst, tracks_dir) / "followup"
    for p in (base / name, base / fu.BLOCKED_SUBDIR_NAME / name):
        if p.is_file():
            return inst, p
    raise ItemError("not_found", f"followup '{name}' not found for track '{track}'")


def create_items(
    needs: list[dict],
    *,
    track: Optional[str] = None,
    followup: Optional[str] = None,
    followup_track: Optional[str] = None,
    instance: Optional[int] = None,
    tracks_dir: Optional[Path] = None,
    questions_root=None,
) -> dict:
    """File one request per entry of ``needs`` in the question registry,
    block the followup and send one message (action_request_file)."""
    try:
        if not needs:
            raise ItemError("argument", "no items to create")
        from agent.cli.ops import action_request_file
        return action_request_file.create(
            needs, track or os.environ.get("REFLECT_TRACK") or None, followup,
            followup_track, instance, tracks_dir, questions_root)
    except ItemError as exc:
        return exc.result()


def _write_whole(path: Path, data: bytes) -> None:
    """Write through a temporary file, so a failed write leaves the old
    file, or no file, and never part of one."""
    tmp = path.with_name(path.name + ".tmp")
    try:
        tmp.write_bytes(data)
        os.replace(tmp, path)
    finally:
        with contextlib.suppress(OSError):
            tmp.unlink(missing_ok=True)


def _restore_followup(held: dict, why: str, tracks_dir, *, unsent: bool) -> None:
    """Put the followup back as it was before this call linked and blocked
    it. Raises when it was changed since, so nothing is overwritten."""
    path, blocked_path = held["path"], held["blocked_path"]
    moved = path != blocked_path and (held["blocked"] or not path.exists())
    now = blocked_path if moved else path
    if held["left"] is not None and now.read_bytes() != held["left"]:
        raise OSError("it was changed after this call wrote it, so it was not overwritten")
    if moved and path.exists():
        raise OSError(f"a file is already at {path}")
    _write_whole(now, held["before"])
    if not moved:
        return                              # this call did not move it
    os.replace(now, path)
    if not held["blocked"]:
        return                              # no followup.blocked was written
    fu._emit_followup_event(
        "followup.released", track=held["track"], tracks_dir=tracks_dir,
        payload={"track": held["track"], "instance": held["instance"], "name": path.name,
                 "path": str(path), "released_at": fu._utc_now(), "by": fu._caller_label(),
                 "condition": "action item " + ("notice not sent" if unsent
                                                else "create not finished"),
                 "evidence": fu._one_line(why)})


def _followup_by_hand(held: dict, *, unsent: bool) -> str:
    path = held["path"]
    if path != held["blocked_path"] and path.exists():
        return (f"remove {', '.join(held['ids'])} from `action_items` in the "
                f"frontmatter of {path}")
    cmd = f"{path.name} --track {held['track']}"
    if held["instance"]:
        cmd += f" --instance {held['instance']}"
    if path != held["blocked_path"]:
        said = "notice not sent" if unsent else "create not finished"
        return f"run `reflect followup unblock {cmd} --reason \"{said}\"`"
    flags = "".join(f" --waiting-on {w}" for w in held["waiting_on"] if w != ORIGINATOR)
    hand = f"delete this call's `- [ ] originator:` lines from {path}"
    return f"run `reflect followup block {cmd}{flags}` and {hand}" if flags else hand


# ── complete ──────────────────────────────────────────────────────────────────

def _option_text(hdr: dict, letter: str) -> str:
    for o in hdr.get("options") or []:
        if isinstance(o, dict) and o.get("key") == letter:
            return str(o.get("text") or "")
    return ""


def _describe(hdr: dict, kind: str, outcome: str) -> str:
    if kind == "letter":
        parts = [f"{k}: {_option_text(hdr, k)}".rstrip(": ") for k in outcome.split(",")]
        return "; ".join(parts)
    if kind in BUTTON_KINDS:
        return BUTTON_KINDS[kind] + (f": {outcome}" if outcome else "")
    return outcome


def _resolve_outcome(hdr: dict, outcome, text, withdrawn) -> tuple[str, str]:
    letters = [o["key"] for o in hdr.get("options") or [] if isinstance(o, dict)]
    if withdrawn:
        return "withdrawn", " ".join(str(outcome or "").split())
    if text and outcome:
        raise ItemError("argument", f"give a letter (--outcome) or free text ({FREE_TEXT_FLAG}), not both")
    if text:
        t = " ".join(str(text).split())
        if t in ("?", ""):
            raise ItemError("argument", f"{FREE_TEXT_FLAG} cannot be '?'")
        return "text", t
    if outcome is None or not str(outcome).strip():
        if hdr.get(NEED_TYPE_KEY) == "reminder":
            return "text", "done"
        raise ItemError("argument", "an item needs --outcome (a letter or text), "
                                    f"or {FREE_TEXT_FLAG} for free text, or --withdrawn")
    o = str(outcome).strip()
    if letters:
        keys = [k.strip().lower() for k in o.split(",") if k.strip()]
        bad = [k for k in keys if k not in letters]
        if o == "?" or bad or not keys:
            raise ItemError("unknown_option",
                            f"{o!r} is not an option of item:{hdr.get('item')} "
                            f"(options: {', '.join(letters)}); use {FREE_TEXT_FLAG} for free text")
        return "letter", ",".join(keys)
    return "text", " ".join(o.split())


def _recorded(hdr: dict) -> tuple[str, str]:
    kind = str(hdr.get("outcome_kind") or ("withdrawn" if hdr.get("outcome") == "withdrawn" else "text"))
    out = hdr.get("outcome")
    out = "" if out is None else str(out)
    return kind, ("" if out == kind and (kind == "withdrawn" or kind in BUTTON_KINDS) else out)


def _followup_line(hdr: dict, kind: str, outcome: str) -> str:
    n = hdr.get("item")
    if kind == "withdrawn":
        return f"- item:{n}: withdrawn" + (f" ({outcome})" if outcome else "")
    note = f" (note: {hdr['outcome_note']})" if hdr.get("outcome_note") else ""
    return f"- item:{n} — {hdr.get('need')} — {_describe(hdr, kind, outcome)}{note}"


def _append_outcome_line(path: Path, n, line: str, name: str = "") -> bool:
    text = path.read_text(encoding="utf-8", errors="replace")
    if re.search(rf"^- {name or f'item:{n}'}\b", text, re.M):
        return False
    m = re.search(r"^## Outcome[ \t]*$", text, re.M)
    if m:
        nxt = re.search(r"^## ", text[m.end():], re.M)
        end = m.end() + nxt.start() if nxt else len(text)
        head, tail = text[:end].rstrip("\n"), text[end:]
        text = head + "\n" + line + "\n" + (("\n" + tail) if tail else "")
    else:
        text = text.rstrip("\n") + "\n\n## Outcome\n" + line + "\n"
    path.write_text(text, encoding="utf-8")
    return True


def _find_followup_file(td: Path, ref: str) -> Optional[tuple[Path, str, Optional[int], str]]:
    """(path, state, instance, track) of the item's followup wherever it is."""
    owner, name = _parse_fu_ref(ref)
    subdirs = ("followup", f"followup/{fu.BLOCKED_SUBDIR_NAME}", "followup/.completed")
    inst, err = fu._locate_followup(owner, name, None, False, subdirs, tracks_dir=td)
    if err:
        return None
    base = fu._resolve_followup_base(owner, inst, td) / "followup"
    for state, p in (("open", base / name), ("blocked", base / fu.BLOCKED_SUBDIR_NAME / name),
                     ("done", base / ".completed" / name)):
        if p.is_file():
            return p, state, inst, owner
    return None


def complete_item(
    ref,
    *,
    outcome: Optional[str] = None,
    text: Optional[str] = None,
    withdrawn: bool = False,
    via: str = "chat",
    tracks_dir: Optional[Path] = None,
    questions_root=None,
    _system: bool = False,
) -> dict:
    """Complete or withdraw ``ref``: one event on its registry request. An
    item closed before the move answers a rerun and is not written."""
    try:
        td = _tracks(tracks_dir)
        if via not in VIAS and not (_system and via == "system"):
            raise ItemError("argument", f"--via must be one of {', '.join(VIAS)}, got {via!r}")
        n = item_ref(ref)
        doc = _request_of(td, n)
        if doc is None:
            return _closed_rerun(td, n, outcome, text, withdrawn)
        from agent.cli.ops import action_request_close
        return action_request_close.complete(
            td, doc, outcome=outcome, text=text, withdrawn=withdrawn, via=via,
            tracks_dir=tracks_dir, questions_root=questions_root)
    except ItemError as exc:
        return exc.result()


def _closed_rerun(td: Path, n: int, outcome, text, withdrawn) -> dict:
    path, hdr, _done = closed_file(td, n)
    kind, out = _resolve_outcome(hdr, outcome, text, withdrawn)
    rk, ro = _recorded(hdr)
    if rk != kind or (kind != "withdrawn" and ro != out):
        shown = "withdrawn" if rk == "withdrawn" else _describe(hdr, rk, ro)
        raise ItemError("already_completed", f"item:{n} is already completed with outcome "
                        f"{shown!r}; the outcome cannot be changed", recorded=shown)
    return {"ok": True, "item": f"item:{n}", "outcome": out or kind, "outcome_kind": kind,
            "already": True, "path": str(path), "followup": hdr.get("followup") or None,
            "released": False, "release": None, "warnings": []}


def withdraw_open_for_followup(track: str, name: str, *, tracks_dir=None,
                               reason: str = "followup closed",
                               instance: Optional[int] = None) -> list[str]:
    """The followup stops waiting; a request left with no waiter is
    withdrawn as moot (used by followup close)."""
    from agent.cli.ops import action_request_file
    return action_request_file.followup_closed(_tracks(tracks_dir), track, name,
                                               instance=instance, reason=reason)


# ── list and show ─────────────────────────────────────────────────────────────

def _utc_text(value) -> str:
    """A timestamp as ``YYYY-MM-DDTHH:MM:SSZ``, whether YAML read it as text
    or as a datetime."""
    import datetime as _dt
    if isinstance(value, _dt.datetime):
        if value.tzinfo is not None:
            value = value.astimezone(_dt.timezone.utc)
        return value.strftime("%Y-%m-%dT%H:%M:%SZ")
    return str(value or "")


def _age(created) -> str:
    import datetime as _dt
    created = _utc_text(created)
    try:
        t = _dt.datetime.strptime(str(created), "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=_dt.timezone.utc)
    except ValueError:
        return "?"
    s = int((_dt.datetime.now(_dt.timezone.utc) - t).total_seconds())
    return f"{s // 86400}d" if s >= 86400 else f"{s // 3600}h" if s >= 3600 else f"{max(s // 60, 0)}m"


def _row(p: Path, h: dict, done: bool) -> dict:
    return {"id": f"item:{h.get('item')}", "age": _age(h.get("created_at")),
            "created_at": _utc_text(h.get("created_at")), "need": h.get("need"),
            NEED_TYPE_KEY: h.get(NEED_TYPE_KEY), "track": h.get("track") or None,
            "followup": h.get("followup") or None, "due": str(h["due"]) if h.get("due") else None,
            "state": "completed" if done else "open",
            "outcome": h.get("outcome") if done else None, "path": str(p),
            WORK_KEY: h.get(WORK_KEY) or None,
            "deferred_until": _utc_text(h.get("deferred_until")) or None}


def list_items(*, all_items: bool = False, track: Optional[str] = None,
               need_type: Optional[str] = None, tracks_dir: Optional[Path] = None) -> dict:
    from agent.cli.ops import action_requests
    td = _tracks(tracks_dir)
    # An open item file that was not moved is listed too, so it is not lost.
    rows = [_row(p, h, d) for p, h, d in _scan(td, completed=all_items)
            if h.get("outcome_kind") != action_requests.MOVED]
    rows += [r for r in action_requests.rows(td) if all_items or r["state"] == "open"]
    rows = [r for r in rows if (not track or r["track"] == track)
            and (not need_type or r[NEED_TYPE_KEY] == need_type)]
    rows.sort(key=_order)
    return {"ok": True, "items": rows, "total": len(rows)}


def _order(r: dict) -> tuple:
    rem = r[NEED_TYPE_KEY] == "reminder"
    return (r["state"] == "completed", rem, (r["due"] or "9999") if rem else "", r["created_at"])


def show_item(ref, *, tracks_dir: Optional[Path] = None) -> dict:
    td = _tracks(tracks_dir)
    try:
        doc = _request_of(td, item_ref(ref))
        if doc is not None:
            from agent.cli.ops import action_requests
            return action_requests.show(td, doc)
        p, h, done = find_item(td, item_ref(ref))
    except ItemError as exc:
        return exc.result()
    return {"ok": True, **_row(p, h, done), "options": h.get("options") or [],
            "recommended": h.get("recommended"), "links": h.get("links") or [],
            "question": h.get("question"), "notified_in": h.get("notified_in") or None,
            "outcome_kind": h.get("outcome_kind"), "completed_at": _utc_text(h.get("completed_at")) or None,
            "completed_via": h.get("completed_via"),
            "followup_state": _followup_where(td, h.get("followup")),
            "text": p.read_text(errors="replace")}


def _followup_where(td: Path, fu_ref) -> Optional[dict]:
    if not fu_ref:
        return None
    found = _find_followup_file(td, str(fu_ref))
    return ({"state": found[1], "path": str(found[0]), "instance": found[2]}
            if found else {"state": "missing", "path": None, "instance": None})


def file_details(*, tracks_dir: Optional[Path] = None) -> list[dict]:
    """The item files with the fields a page shows: the ones closed before
    the move, and any open one that was never moved. Read only."""
    td = _tracks(tracks_dir)
    out = []
    for p, h, done in _scan(td, completed=True):
        if h.get("outcome_kind") == "moved":
            continue
        _hdr, body = _read_fm(p)
        out.append({**_row(p, h, done),
                    "number": int(h["item"]) if str(h.get("item")).isdigit() else None,
                    "options": [o for o in (h.get("options") or []) if isinstance(o, dict)],
                    "recommended": h.get("recommended") or None,
                    "links": [str(x) for x in (h.get("links") or [])],
                    "question": h.get("question") or None,
                    "outcome_kind": h.get("outcome_kind") or None,
                    "outcome_note": h.get("outcome_note") or None,
                    "completed_at": _utc_text(h.get("completed_at")) or None,
                    "completed_via": h.get("completed_via") or None,
                    "followup_state": _followup_where(td, h.get("followup")),
                    "body": body.strip()})
    return out


def list_details(*, tracks_dir: Optional[Path] = None) -> list[dict]:
    """Every action item, open then completed, with the fields a page
    shows: the registry's and the item files'."""
    from agent.cli.ops import action_requests
    out = file_details(tracks_dir=tracks_dir) + action_requests.details(_tracks(tracks_dir))
    out.sort(key=_order)
    return out


# ── what the dashboard reads beside the items ────────────────────────────────

def etag_paths(tracks_dir: Optional[Path] = None) -> list[Path]:
    """Every item file and both folders, and the registry log: a new,
    moved or answered request changes one of them."""
    from agent.cli.ops import action_requests
    from agent.lib import questions as Q
    td = _tracks(tracks_dir)
    od = _open_dir(td)
    return [od, od / ".completed", *(p for p, _h, _d in _scan(td, completed=True)),
            Q.log_path(action_requests.root_of(td))]


def deferred_ids(tracks_dir: Optional[Path] = None) -> list[str]:
    """The open requests hidden right now."""
    from agent.cli.ops import action_requests
    return action_requests.deferred_numbers(_tracks(tracks_dir))


# ── one entry point for the CLI and the MCP tool ─────────────────────────────

def _act_need(args: dict) -> list[dict]:
    """The one need of `create --act`: the act gives the words."""
    from agent.lib import shared_acts
    given = [f for f, v in (("--need", args.get("need")),
                            (NEED_TYPE_FLAG, args.get(NEED_TYPE_KEY) or args.get("need_type")),
                            ("--option", args.get("option") or args.get("options")),
                            ("--recommend", args.get("recommend")), ("--due", args.get("due")),
                            ("--from", args.get("from_file")), ("items", args.get("items"))) if v]
    if given:
        raise ItemError("argument", f"--act takes no {', '.join(given)}: the act gives the request")
    missing = [f for f, k in (("--followup", "followup"), (WORK_FLAG, WORK_KEY),
                              ("--criteria", "criteria")) if not str(args.get(k) or "").strip()]
    if missing:
        raise ItemError("argument", f"--act needs {', '.join(missing)}: who waits, what the wait "
                                    "leaves and what it will check")
    try:
        act = shared_acts.get(str(args["act"]).strip())
    except shared_acts.UnknownAct as exc:
        raise ItemError("unknown_act", str(exc)) from None
    return [{"act": str(args["act"]).strip(), "need": act["request"], "need_type": "go-ahead",
             "links": args.get("link") or args.get("links"), "body": args.get("body"),
             WORK_KEY: args.get(WORK_KEY), "criteria": args.get("criteria")}]


def _needs_from(args: dict) -> list[dict]:
    if args.get("act"):
        return _act_need(args)
    needs: list[dict] = []
    src = args.get("from_file")
    if src:
        import yaml
        try:
            data = yaml.safe_load(Path(src).read_text(encoding="utf-8"))
        except (OSError, yaml.YAMLError) as exc:
            raise ItemError("argument", f"cannot read --from {src}: {exc}")
        if isinstance(data, dict):
            data = data.get("items") or data.get("needs")
        if not isinstance(data, list) or not all(isinstance(x, dict) for x in data):
            raise ItemError("argument", "--from needs a YAML list of items (or items: [...])")
        needs += data
    for x in args.get("items") or []:
        if not isinstance(x, dict):
            raise ItemError("argument", "items must be objects")
        needs.append(x)
    if args.get("need"):
        body = args.get("body")
        if args.get("body_file"):
            try:
                body = Path(args["body_file"]).read_text(encoding="utf-8")
            except OSError as exc:
                raise ItemError("argument", f"cannot read --body-file: {exc}")
        needs.append({"need": args.get("need"), "need_type": args.get(NEED_TYPE_KEY) or args.get("need_type"),
                      "options": args.get("option") or args.get("options"),
                      "recommend": args.get("recommend"),
                      "links": args.get("link") or args.get("links"), "due": args.get("due"),
                      "body": body, WORK_KEY: args.get(WORK_KEY),
                      "criteria": args.get("criteria"),
                      "no_link_needed": args.get("no_link_needed"),
                      "no_context_needed": args.get("no_context_needed")})
    if any(x.get("act") for x in needs):
        raise ItemError("argument", "an item does not name an act: pass --act (MCP: act), "
                                    "one call per act")
    for x in needs:     # one call blocks one followup; do not drop another
        if x.get("followup") and x["followup"] != args.get("followup"):
            raise ItemError(
                "argument", f"an item names followup {x['followup']!r}, which create does "
                "not read from an item: pass --followup (MCP: followup), one call per followup")
    if args.get(WORK_KEY):                     # --work is the default for a --from list
        needs = [{**x, WORK_KEY: x.get(WORK_KEY) or args[WORK_KEY]} for x in needs]
    return needs


def dispatch(action: str, args: dict, *, tracks_dir=None, questions_root=None) -> dict:
    """``create``, ``complete``, ``list``, ``show`` or ``migrate``; the CLI
    and the MCP tool both call this, so they give the same results."""
    try:
        if action == "create":
            res = create_items(
                _needs_from(args), track=args.get("track") or None,
                followup=args.get("followup") or None,
                followup_track=args.get("followup_track") or None,
                instance=args.get("instance"), tracks_dir=tracks_dir,
                questions_root=questions_root)
            return {**res, "deprecated": CREATE_DEPRECATED}
        if action == "complete":
            if not args.get("item"):
                raise ItemError("argument", "item required: item:<n>")
            return complete_item(
                args["item"], outcome=args.get("outcome"), text=args.get("text"),
                withdrawn=bool(args.get("withdrawn")), via=args.get("via") or "chat",
                tracks_dir=tracks_dir, questions_root=questions_root)
        if action == "list":
            return list_items(all_items=bool(args.get("all")), track=args.get("track") or None,
                              need_type=args.get(NEED_TYPE_KEY) or args.get("need_type") or None,
                              tracks_dir=tracks_dir)
        if action == "show":
            if not args.get("item"):
                raise ItemError("argument", "item required: item:<n>")
            return show_item(args["item"], tracks_dir=tracks_dir)
        if action == "migrate":
            from agent.cli.ops import action_migrate
            return action_migrate.migrate(dry_run=bool(args.get("dry_run")),
                                          tracks_dir=tracks_dir, questions_root=questions_root)
        raise ItemError("argument", f"unknown action: {action}")
    except ItemError as exc:
        return exc.result()
