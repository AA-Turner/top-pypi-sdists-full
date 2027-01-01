"""Pure followup operations — no CLI formatting, no sys.exit, no stdout.

Implements the writer side of the blocked-followup escape hatch
(design.blocked-followup-state~2efaa40e). The reader side requires
zero new code: agent/runtime/wake.py's `followup/` glob is
non-recursive, so files in `blocked-on-trigger/` are already excluded
from `pending_followup`.

Also implements followup-close with acceptance-criteria guard: when a
followup carries a `## Acceptance` section with unchecked items
(`- [ ]`), close is refused unless the caller sets waive=True (for
explicit sender waivers).

Also implements list_followups_all — a cross-track list covering every
track, every instance under .instances/<n>/, and both open and blocked
states, with an optional waiting_on filter.

All functions return structured dicts. Callers (CLI, MCP) format as
needed.
"""
from __future__ import annotations

import datetime
import os
import re
from pathlib import Path
from typing import Optional

import yaml

from agent.cli.ops.root import resolve_project_root
from agent.lib import acceptance as _acceptance
from agent.lib.followup_title import wrapped_title
from agent.lib.track_alias import is_alias


BLOCKED_SUBDIR_NAME = "blocked-on-trigger"

# ── frontmatter helpers ───────────────────────────────────────────────────────

_FRONT_RE = re.compile(r"\A---[ \t]*\n(.*?)\n---[ \t]*\n", re.DOTALL)
_TS_PREFIX_RE = re.compile(
    r"\d{4}-\d{2}-\d{2}T\d{2}-\d{2}-\d{2}Z-?"
)
_ORIGINATOR_KWS = (
    "originator", "originator's", "awaiting review", "waiting on originator",
    "missing key", "missing secret", "missing cred", "pending approval",
    "needs originator", "originator review", "from-originator",
)
_EXTERNAL_KWS = (
    "stripe", "twilio", "third-party", "third party", "external api",
    "cloudflare worker", "deployed resource", "deployment", "sendgrid",
    "external service",
)


_YAML_LOADER = getattr(yaml, "CSafeLoader", yaml.SafeLoader)


def _parse_yaml_fm(text: str) -> tuple[dict, str]:
    """Return (frontmatter_dict, body). Lightweight; ignores parse errors."""
    m = _FRONT_RE.match(text)
    if not m:
        return {}, text
    try:
        hdr = yaml.load(m.group(1), Loader=_YAML_LOADER) or {}
    except Exception:
        hdr = {}
    return hdr if isinstance(hdr, dict) else {}, text[m.end():]


def link_header(text: str) -> dict:
    """The frontmatter, for the fields that link a followup to what it waits
    on. When the block is not valid YAML (a hand-written ``subject: a: b``),
    each ``key: value`` line is read on its own, so the followup is still
    found when its question is answered."""
    hdr, _ = _parse_yaml_fm(text)
    m = _FRONT_RE.match(text)
    if hdr or not m:
        return hdr
    for line in m.group(1).split("\n"):
        key, sep, value = line.partition(":")
        if not sep or not key or key[0].isspace():
            continue
        try:
            hdr[key.strip()] = yaml.load(value.strip(), Loader=_YAML_LOADER)
        except Exception:  # noqa: BLE001 - this line stays as its text
            hdr[key.strip()] = value.strip()
    return hdr


def _infer_waiting_on_text(text: str) -> str:
    """Heuristic waiting_on from plain text. Returns 'originator', 'external',
    or 'none'."""
    t = text.lower()
    if any(kw in t for kw in _ORIGINATOR_KWS):
        return "originator"
    if any(kw in t for kw in _EXTERNAL_KWS):
        return "external"
    return "none"


def waiting_on_entries(value: object) -> list[str]:
    """Turn a stored ``waiting_on`` value into a list of strings.

    The one reader of the field, shared by the CLI ops and the dashboard
    (blocked-work unit 1b, design.blocked-work-build-plan~cfc36705):

    - a list gives its entries as strings, trimmed, with empty entries and
      repeats dropped and the order kept;
    - a string gives a one-item list holding the whole trimmed string. It is
      not split on commas: older values are free text;
    - None, an empty string or an empty list gives ``[]`` (not set);
    - any other value (a date, a number, a bool) gives a one-item list of
      its text.
    """
    if value is None:
        return []
    if isinstance(value, (list, tuple)):
        out: list[str] = []
        for item in value:
            if item is None:
                continue
            s = str(item).strip()
            if s and s not in out:
                out.append(s)
        return out
    s = str(value).strip()
    return [s] if s else []


_PLAIN_ENTRY_RE = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_./ \-]*")


def _yaml_flow_entry(entry: str) -> str:
    """Render one entry for a one-line YAML flow list, quoting when needed.

    An entry stays bare only when it uses plain characters (no ``: ``,
    comma, ``#``, bracket or quote) and YAML reads it back as the same
    string (so ``null``, ``true``, ``yes``, ``12``, ``2026-12-17`` are
    quoted). Quoted entries use JSON escaping, which is valid YAML
    double-quoted syntax.
    """
    if _PLAIN_ENTRY_RE.fullmatch(entry):
        try:
            back = yaml.safe_load(f"k: [{entry}]")
        except Exception:
            back = None
        if back == {"k": [entry]}:
            return entry
    import json
    return json.dumps(entry, ensure_ascii=False)


def format_waiting_on(entries: list[str]) -> str:
    """Render entries as a one-line YAML list: ``[a, b]``."""
    return "[" + ", ".join(_yaml_flow_entry(e) for e in entries) + "]"


# ── question links and the needs head ─────────────────────────────────────────
# Originator directives 7075b6bf and 1e87fb4f (2026-12-19). A commitment
# parked on an originator answer records the question numbers it waits on
# (``waiting_on_questions: [319]``), so `reflect followup answered 319` can
# find and close or release it when the answer is sent. A commitment parked
# on the originator starts with what the originator must do, written as the
# ``## Human acceptance`` head of report.blocked-commitment-checklist-head-
# opinion~ebf7bed7: one ``- [ ] originator: <need>`` item per need.

QUESTIONS_KEY = "waiting_on_questions"
ANSWERED_KEY = "answered_questions"
HUMAN_HEAD = "## Human acceptance"
_HUMAN_HEAD_RE = re.compile(r"^##\s+human acceptance\b", re.I)
_UNCHECKED_RE = re.compile(r"^(\s*[-*]\s+)\[ \](\s?)(.*)$")
# What an action item's box carries when the originator said it did not
# work: a release does not tick it, so the track has to fix it first.
FAILED_MARK = "(marked didn't work"


def question_numbers(value: object) -> list[int]:
    """Turn a stored or given question value into a list of positive ints.

    Accepts an int, a numeric string (``"319"``, ``"q319"``, ``"#319"``),
    or a list of those. Anything else is dropped. Order is kept, repeats
    are dropped.
    """
    items = value if isinstance(value, (list, tuple)) else [value]
    out: list[int] = []
    for item in items:
        if item is None or isinstance(item, bool):
            continue
        s = str(item).strip().lstrip("#").lstrip("qQ")
        if s.isdigit() and int(s) > 0 and int(s) not in out:
            out.append(int(s))
    return out


def format_questions(qs: list[int]) -> str:
    return "[" + ", ".join(str(q) for q in qs) + "]"


def _human_items(text: str) -> list[tuple[int, int, bool, str]]:
    """Checkbox items of every ``## Human acceptance`` section.

    Returns (first line index, last line index, checked, text) per item;
    the text joins the item's first line with its indented continuation
    lines.
    """
    lines = text.splitlines()
    out: list[tuple[int, int, bool, str]] = []
    inside = False
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("#"):
            inside = bool(_HUMAN_HEAD_RE.match(line.strip()))
            i += 1
            continue
        m = re.match(r"^\s*[-*]\s+\[( |x|X)\]\s?(.*)$", line) if inside else None
        if not m:
            i += 1
            continue
        start, parts = i, [m.group(2).strip()]
        i += 1
        while i < len(lines) and lines[i][:1].isspace() and lines[i].strip() \
                and not re.match(r"^\s*[-*]\s+\[", lines[i]):
            parts.append(lines[i].strip())
            i += 1
        out.append((start, i - 1, m.group(1) != " ", " ".join(p for p in parts if p)))
    return out


def _marked(line: str) -> bool:
    return FAILED_MARK in line or _acceptance.DROPPED_MARK in line


def mark_item_box(path: Path, n: int, *, tick: bool = False, mark: str = "",
                  stamp: str = "", question: Optional[int] = None) -> bool:
    """Tick, or mark, the unchecked ``## Human acceptance`` box that names
    ``item:<n>``, or ``question <question>``. ``mark`` is FAILED_MARK or
    DROPPED_MARK; a marked box stays unticked. False when no box names it."""
    lines = path.read_text(encoding="utf-8", errors="replace").split("\n")
    names = [rf"item:{n}\b"]
    if question is not None:
        names.append(rf"(?:question|q)\s*#?{question}\b")
    pat = re.compile(r"\b(?:" + "|".join(names) + ")", re.I)
    for start, _end, checked, body in _human_items("\n".join(lines)):
        if checked or not pat.search(body) or _marked(lines[start]):
            continue
        m = _UNCHECKED_RE.match(lines[start])
        if not m:
            continue
        if tick:
            lines[start] = f"{m.group(1)}[x]{m.group(2)}{m.group(3)} ({stamp})"
        else:
            lines[start] = f"{lines[start].rstrip()} {mark} {stamp})"
        path.write_text("\n".join(lines), encoding="utf-8")
        return True
    return False


def needs_items(text: str) -> list[str]:
    """What the originator still has to do: the unchecked items of the
    ``## Human acceptance`` head, with an ``originator:`` owner prefix
    taken off. Items owned by someone else keep their owner."""
    out = []
    lines = text.splitlines()
    for start, _e, checked, body in _human_items(text):
        if checked or _marked(lines[start]):
            continue
        if body.lower().startswith("originator:"):
            body = body[len("originator:"):].strip()
        out.append(body)
    return out


def _need_lines(need: str) -> list[str]:
    rows = [r.rstrip() for r in need.strip().splitlines() if r.strip()]
    first = rows[0].strip() if rows else ""
    if not first.lower().startswith("originator:"):
        first = f"originator: {first}"
    return [f"- [ ] {first}"] + [f"      {r.strip()}" for r in rows[1:]]


def _insert_needs_head(path: Path, needs: list[str]) -> None:
    """Put the needs at the top of the body, directly after the frontmatter.

    A file that already has a ``## Human acceptance`` section gets the new
    items added at the end of that section instead of a second head.
    """
    text = path.read_text(encoding="utf-8", errors="replace")
    new_items: list[str] = []
    for n in needs:
        new_items.extend(_need_lines(n))
    lines = text.split("\n")
    head_at = next((i for i, l in enumerate(lines)
                    if _HUMAN_HEAD_RE.match(l.strip())), None)
    if head_at is not None:
        end = next((j for j in range(head_at + 1, len(lines))
                    if lines[j].startswith("#")), len(lines))
        while end > head_at + 1 and not lines[end - 1].strip():
            end -= 1
        lines[end:end] = new_items
        path.write_text("\n".join(lines), encoding="utf-8")
        return
    m = _FRONT_RE.match(text)
    pre, body = (text[:m.end()], text[m.end():]) if m else ("", text)
    block = HUMAN_HEAD + "\n" + "\n".join(new_items) + "\n\n"
    path.write_text(pre + "\n" + block + body.lstrip("\n"), encoding="utf-8")


def _tick_human_items(text: str, question: Optional[int], stamp: str) -> tuple[str, int]:
    """Tick unchecked human items: those that name ``question N`` (or
    ``QN``), or every one when ``question`` is None. Returns (text, count)."""
    lines = text.split("\n")
    count = 0
    pat = (re.compile(rf"\b(?:question|q)\s*#?{question}\b", re.I)
           if question is not None else None)
    for start, _end, checked, body in _human_items(text):
        if checked or (pat is not None and not pat.search(body)):
            continue
        if _marked(lines[start]):
            continue
        m = _UNCHECKED_RE.match(lines[start])
        if not m:
            continue
        lines[start] = f"{m.group(1)}[x]{m.group(2)}{m.group(3)} ({stamp})"
        count += 1
    return "\n".join(lines), count


def _tick_boxes_of_item(text: str, item: int, stamp: str) -> tuple[str, int]:
    """Tick the unchecked human boxes that name ``item:<item>``: an action
    item moved to the registry keeps that name in its box."""
    lines = text.split("\n")
    pat = re.compile(rf"\bitem:{item}\b")
    count = 0
    for start, _end, checked, body in _human_items(text):
        m = None if checked or _marked(lines[start]) or not pat.search(body) \
            else _UNCHECKED_RE.match(lines[start])
        if m:
            lines[start] = f"{m.group(1)}[x]{m.group(2)}{m.group(3)} ({stamp})"
            count += 1
    return "\n".join(lines), count


def _mark_unmet_items(text: str, question: int, item: Optional[int],
                      outcome: str, stamp: str, *, every: bool) -> str:
    """Mark, and leave unticked, the human boxes that name the question or
    the item. When none names either and ``every``, mark every unchecked
    box, so none is ticked as if it had been done."""
    mark = FAILED_MARK if outcome == "failed" else _acceptance.DROPPED_MARK
    names = [rf"(?:question|q)\s*#?{question}\b"]
    if item is not None:
        names.append(rf"item:{item}\b")
    pat = re.compile(r"\b(?:" + "|".join(names) + ")", re.I)
    lines = text.split("\n")
    open_boxes = [(start, body) for start, _end, checked, body in _human_items(text)
                  if not checked and not _marked(lines[start])
                  and _UNCHECKED_RE.match(lines[start])]
    hits = [start for start, body in open_boxes if pat.search(body)]
    if not hits and every:
        hits = [start for start, _body in open_boxes]
    for start in hits:
        lines[start] = f"{lines[start].rstrip()} {mark} {stamp})"
    return "\n".join(lines)


_RELEASED_HEAD_RE = re.compile(r"^## Released \d", re.M)


def _extract_followup_info(path: Path) -> dict:
    """Return {subject, waiting_on, waiting_on_heuristic, blocked_on,
    age_seconds} for a followup file."""
    try:
        text = path.read_text(errors="replace")
    except OSError:
        return {
            "subject": path.stem, "waiting_on": ["none"],
            "waiting_on_heuristic": False, "blocked_on": "", "age_seconds": 0.0,
            QUESTIONS_KEY: [], "needs": [],
        }

    hdr, body = _parse_yaml_fm(text)

    # Subject: prefer embedded message subject
    em_hdr, _ = _parse_yaml_fm(body.lstrip())
    subject: str = str(em_hdr.get("subject", "")) if em_hdr else ""

    if not subject:
        subject = wrapped_title(body, path.stem) or ""

    if not subject:
        for line in body.splitlines():
            if line.startswith("# "):
                s = line[2:].strip()
                if s.lower().startswith("followup:"):
                    s = s[9:].strip()
                s = _TS_PREFIX_RE.sub("", s).strip("-_ ")
                s = _TS_PREFIX_RE.sub("", s).strip("-_ ")
                if s:
                    subject = s
                    break

    if not subject:
        stem = path.stem
        stem = _TS_PREFIX_RE.sub("", stem).strip("-_ ")
        stem = _TS_PREFIX_RE.sub("", stem).strip("-_ ")
        subject = stem.replace("-", " ").replace("_", " ").capitalize()

    # Blocked-on reason
    blocked_on = str(hdr.get("blocked_on", ""))[:120]
    if not blocked_on:
        for line in body.splitlines():
            line = line.strip()
            if line and not line.startswith("#") and not line.startswith(">") \
                    and not line.startswith("---"):
                blocked_on = line[:120]
                break

    # Age in seconds
    age_s = 0.0
    consumed_at = hdr.get("consumed_at", "")
    if consumed_at:
        try:
            ts_str = str(consumed_at).replace("Z", "+00:00")
            age_s = (
                datetime.datetime.now(tz=datetime.timezone.utc)
                - datetime.datetime.fromisoformat(ts_str)
            ).total_seconds()
        except Exception:
            pass
    if not age_s:
        m = re.match(r"(\d{4}-\d{2}-\d{2})T(\d{2})-(\d{2})-(\d{2})Z", path.name)
        if m:
            try:
                ts_str = (
                    f"{m.group(1)}T{m.group(2)}:{m.group(3)}:{m.group(4)}+00:00"
                )
                age_s = (
                    datetime.datetime.now(tz=datetime.timezone.utc)
                    - datetime.datetime.fromisoformat(ts_str)
                ).total_seconds()
            except Exception:
                pass

    links = {
        QUESTIONS_KEY: question_numbers(hdr.get(QUESTIONS_KEY)),
        "needs": needs_items(body),
    }

    # A released followup (it has a "## Released" section, and no
    # blocked_at since) waits on nothing. The heuristic below must not read
    # it as waiting: the words "originator" or "key" in its body, or in the
    # ticked "## Human acceptance" item the release left, would say so.
    if _RELEASED_HEAD_RE.search(body) and not hdr.get("blocked_at"):
        return {
            "subject": subject,
            "waiting_on": ["none"],
            "waiting_on_heuristic": False,
            "blocked_on": "",
            "age_seconds": max(0.0, age_s),
            QUESTIONS_KEY: [],
            "needs": needs_items(body),
        }

    # Waiting-on: explicit field wins; fall back to heuristic
    explicit_wo = waiting_on_entries(hdr.get("waiting_on"))
    if explicit_wo:
        return {
            "subject": subject,
            "waiting_on": explicit_wo,
            "waiting_on_heuristic": False,
            "blocked_on": blocked_on,
            "age_seconds": max(0.0, age_s),
            **links,
        }

    wo = _infer_waiting_on_text(blocked_on + " " + body[:500])
    return {
        "subject": subject,
        "waiting_on": [wo],
        "waiting_on_heuristic": True,
        "blocked_on": blocked_on,
        "age_seconds": max(0.0, age_s),
        **links,
    }


def _write_frontmatter_field(path: Path, key: str, value: "str | list[str]") -> None:
    """Add or update a top-level YAML frontmatter field in a file, in-place.

    A str is written as-is after ``key: ``. A list is written as a one-line
    YAML flow list with entries quoted where needed (format_waiting_on).
    The whole old value is replaced, including the continuation lines of a
    value written over several lines (``key:`` followed by ``- a`` lines),
    and any repeat of the key further down is removed.
    """
    if isinstance(value, (list, tuple)):
        value = format_waiting_on(list(value))
    try:
        text = path.read_text(errors="replace")
    except OSError:
        return

    if not text.startswith("---"):
        path.write_text(f"---\n{key}: {value}\n---\n{text}", errors="replace")
        return

    # Find the closing ---
    close_pos = text.find("\n---", 3)
    if close_pos == -1:
        return  # Malformed frontmatter; leave unchanged

    fm_content = text[3:close_pos]        # between first and second ---
    rest_after = text[close_pos + 4:]     # everything after closing ---

    # fm_content starts with the newline after the opening ---, so its
    # first split line is empty. Drop leading blank lines (that one, and
    # any an older writer left behind) so no blank line follows ---.
    lines = fm_content.splitlines()
    while lines and not lines[0].strip():
        lines.pop(0)
    def _is_key_line(line: str) -> bool:
        return (not line[:1].isspace()
                and line.split(":", 1)[0].strip() == key
                and ":" in line)

    def _is_continuation(line: str) -> bool:
        # Indented lines and column-0 "- item" lines belong to the
        # previous key's value; a blank line ends it.
        if not line.strip():
            return False
        return line[:1].isspace() or line.startswith("- ") or line == "-"

    out: list[str] = []
    updated = False
    i = 0
    while i < len(lines):
        line = lines[i]
        if _is_key_line(line):
            if not updated:
                out.append(f"{key}: {value}")
                updated = True
            i += 1
            while i < len(lines) and _is_continuation(lines[i]):
                i += 1
            continue
        out.append(line)
        i += 1
    lines = out

    if not updated:
        lines.append(f"{key}: {value}")

    new_text = "---\n" + "\n".join(lines) + "\n---" + rest_after
    path.write_text(new_text, errors="replace")


def _collect_followups(
    rows: list,
    track_name: str,
    instance: Optional[int],
    base_dir: Path,
) -> None:
    """Append followup rows from open + blocked subdirs under base_dir."""
    for sub, state in (("followup", "open"),
                       ("followup/blocked-on-trigger", "blocked")):
        d = base_dir / sub
        if not d.is_dir():
            continue
        for p in sorted(d.glob("*.md")):
            info = _extract_followup_info(p)
            rows.append({
                "track": track_name,
                "instance": instance,
                "state": state,
                "name": p.name,
                **info,
            })


class FollowupArgError(ValueError):
    """Raised on invalid followup argument combinations."""


def _project_root() -> Path:
    return resolve_project_root()


def _tracks_dir(tracks_dir: Optional[Path] = None) -> Path:
    return tracks_dir if tracks_dir is not None else _project_root() / "agent" / "runtime" / "tracks"


def _track_dir(track: str, tracks_dir: Optional[Path] = None) -> Path:
    return _tracks_dir(tracks_dir) / track


def _followup_dir(track: str, tracks_dir: Optional[Path] = None) -> Path:
    return _track_dir(track, tracks_dir) / "followup"


def _blocked_dir(track: str, tracks_dir: Optional[Path] = None) -> Path:
    return _followup_dir(track, tracks_dir) / BLOCKED_SUBDIR_NAME


def _resolve_track(track: Optional[str]) -> str:
    """Resolve target track from explicit arg, then $REFLECT_TRACK env."""
    if track:
        return track
    env_track = os.environ.get("REFLECT_TRACK")
    if env_track:
        return env_track
    raise FollowupArgError(
        "track required (pass --track or set REFLECT_TRACK)"
    )


def _resolve_instance(
    instance: Optional[int], track: Optional[str] = None
) -> Optional[int]:
    """Resolve instance number from explicit arg or $REFLECT_INSTANCE env.

    Returns None when no instance is set (track-level, instance 0) or the
    env var is absent/zero.  Returns the integer instance number (>=1) when
    an instance wake is detected.

    $REFLECT_INSTANCE is the *caller's* instance, so it only applies to
    the caller's own track. When ``track`` is given and differs from
    $REFLECT_TRACK (or $REFLECT_TRACK is unset), the env fallback is
    skipped and the track-level directory is used. Without this, an
    instance wake running ``reflect followup close --track originator``
    looked in ``originator/.instances/<n>/followup/`` and failed.
    ``track=None`` keeps the old behaviour (caller's own track).
    """
    if instance is not None:
        return instance if instance > 0 else None
    if track is not None and os.environ.get("REFLECT_TRACK") != track:
        return None
    env_inst = os.environ.get("REFLECT_INSTANCE")
    if env_inst and env_inst.isdigit():
        val = int(env_inst)
        return val if val > 0 else None
    return None


def _resolve_followup_base(
    track: str,
    instance: Optional[int],
    tracks_dir: Optional[Path] = None,
) -> Path:
    """Return the base directory for followup operations.

    For track-level (instance is None or 0): returns the track root.
    For instance n>=1: returns tracks/<track>/.instances/<n>/.

    ``followup/``, ``followup/blocked-on-trigger/``, and
    ``followup/.completed/`` are subdirectories of whatever this returns.
    """
    base = _track_dir(track, tracks_dir)
    if instance is not None and instance > 0:
        base = base / ".instances" / str(instance)
    return base


def _list_md(d: Path) -> list[Path]:
    if not d.exists():
        return []
    return sorted(p for p in d.glob("*.md") if p.is_file())


# ── instance lookup ───────────────────────────────────────────────────────────

def _locate_followup(
    track: str,
    name: str,
    resolved_instance: Optional[int],
    explicit_instance: bool,
    subdirs: tuple[str, ...],
    tracks_dir: Optional[Path] = None,
) -> tuple[Optional[int], Optional[dict]]:
    """Find which holder (track level or an instance) has followup ``name``.

    The resolved base (explicit ``instance`` arg, else $REFLECT_INSTANCE for
    the caller's own track, else track level) is checked first. When the
    caller did not pass an instance and the file is not there, every other
    holder of the track is searched: the track level and each
    ``.instances/<n>/``. Followup filenames carry a timestamp, so a name
    almost always has one holder. A control session (no $REFLECT_INSTANCE)
    can therefore block, unblock or close an instance's followup by name.

    Returns ``(instance, None)`` on a hit or when nothing matched anywhere
    (the caller reports not_found against the resolved base), or
    ``(None, error_dict)`` when several holders have the name.
    """
    def _has(inst: Optional[int]) -> bool:
        base = _resolve_followup_base(track, inst, tracks_dir)
        return any((base / sub / name).is_file() for sub in subdirs)

    if explicit_instance or _has(resolved_instance):
        return resolved_instance, None

    candidates: list[Optional[int]] = [None]
    inst_root = _track_dir(track, tracks_dir) / ".instances"
    if inst_root.is_dir():
        for d in sorted(inst_root.iterdir(), key=lambda p: p.name):
            if d.is_dir() and d.name.isdigit() and int(d.name) > 0:
                candidates.append(int(d.name))
    hits = [c for c in candidates if c != resolved_instance and _has(c)]
    if len(hits) == 1:
        return hits[0], None
    if len(hits) > 1:
        where = ", ".join("track level" if h is None else f"instance {h}" for h in hits)
        return None, {
            "ok": False,
            "error": "ambiguous",
            "message": (
                f"followup '{name}' exists under several holders of "
                f"{track} ({where}); pass --instance"
            ),
        }
    return resolved_instance, None


# ── release record ────────────────────────────────────────────────────────────
# Unit 1 of the blocked-work plan (design.blocked-work-build-plan~cfc36705,
# agent/design/unblocker.md "The release record"). Every path that moves a
# followup out of blocked-on-trigger/ goes through release(): manual
# `reflect followup unblock` today, the sweep and `action-item complete`
# later. It appends a "## Released" section that travels with the file into
# .completed/, and emits followup.released. block_followup emits the matching
# followup.blocked and stamps blocked_at / blocked_by.

def _utc_now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _caller_wake_id() -> str:
    return (os.environ.get("REFLECT_WAKE_ID") or "").strip()


def _caller_label() -> str:
    """Who is acting: ``wake <wake id>`` inside a wake, else ``control session``."""
    wid = _caller_wake_id()
    return f"wake {wid}" if wid else "control session"


def _one_line(text: Optional[str]) -> str:
    return " ".join((text or "").split())


def _emit_followup_event(
    event_type: str,
    *,
    track: str,
    payload: dict,
    tracks_dir: Optional[Path] = None,
) -> None:
    """Append a followup.* event to agent/runtime/events/<date>.jsonl.

    The runtime root is the parent of the tracks dir, so a test that passes
    a temporary tracks_dir writes its events beside it, never into the live
    checkout. Fire-and-forget: emit_event never raises.
    """
    try:
        from agent.runtime.events import emit_event
    except Exception:  # pragma: no cover - import failure is non-fatal
        return
    emit_event(
        event_type,
        track=track,
        wake_id=_caller_wake_id(),
        payload=payload,
        runtime_root=_tracks_dir(tracks_dir).parent,
    )


def _released_section(
    released_at: str, by: str, condition: str, evidence: str,
    was: Optional[dict] = None,
) -> str:
    out = (
        f"## Released {released_at}\n"
        f"by: {by}\n"
        f"condition: {condition}\n"
        f"evidence: {evidence}\n"
    )
    for key, value in (was or {}).items():
        out += f"was_{key}: {value}\n"
    return out


# Frontmatter fields that say a followup waits. A release removes them, so
# the CLI, MCP and dashboard read the file as active (originator directive
# c2371629, 2026-12-22: a released followup went on showing "waiting on
# originator"). The "## Released" section keeps what they said, as was_<key>.
# Frontmatter fields of a plan unit's followup that code holds (plan design
# 5.6): ``held_reason`` says why (for example ``disagreement``) and
# ``dispute`` names the open dispute. Both say the followup waits, so a
# release removes them with the rest.
PLAN_HOLD_FIELDS = ("held_reason", "dispute")
WAITING_FIELDS = (
    "waiting_on", QUESTIONS_KEY, "blocked_at", "blocked_by", "blocked_on",
) + PLAN_HOLD_FIELDS


def _drop_frontmatter_keys(text: str, keys: tuple) -> "tuple[str, dict]":
    """Remove top-level frontmatter ``keys`` (and their continuation lines)
    from ``text``. Returns (new text, {key: old one-line value}). A text
    without frontmatter comes back unchanged."""
    if not text.startswith("---"):
        return text, {}
    close_pos = text.find("\n---", 3)
    if close_pos == -1:
        return text, {}
    lines = text[3:close_pos].split("\n")
    out: list[str] = []
    removed: dict = {}
    i = 0
    while i < len(lines):
        line = lines[i]
        key = line.split(":", 1)[0].strip() if ":" in line else ""
        if key in keys and not line[:1].isspace():
            removed.setdefault(key, line.split(":", 1)[1].strip())
            i += 1
            while i < len(lines) and lines[i].strip() and (
                lines[i][:1].isspace() or lines[i].startswith("- ")
            ):
                i += 1
            continue
        out.append(line)
        i += 1
    return "---" + "\n".join(out) + text[close_pos:], removed


def release(
    blocked_path: Path,
    *,
    track: str,
    instance: Optional[int] = None,
    by: Optional[str] = None,
    condition: Optional[str] = None,
    evidence: Optional[str] = None,
    tracks_dir: Optional[Path] = None,
) -> dict:
    """Release one blocked followup: record why, then make it active.

    ``blocked_path`` is the file in ``.../followup/blocked-on-trigger/``.
    Steps, in order:

    1. Tick the unchecked ``## Human acceptance`` items, then append::

           ## Released <UTC time>
           by: <sweep | wake <wake id> | control session>
           condition: <what was true, or the manual reason>
           evidence: <what was checked>

    2. Move it to ``.../followup/<name>`` (the owning track then fires).
       If the move fails, the file is restored to its text before step 1,
       so a retry does not write a second section.
    3. Emit ``followup.released`` to agent/runtime/events/<date>.jsonl.

    ``by`` defaults to the caller (``wake <id>`` or ``control session``).
    Field values are folded onto one line so the section stays parseable.

    Returns {ok, released_at, by, condition, evidence, path} or
    {ok: False, error, message}.
    """
    blocked_path = Path(blocked_path)
    dst = blocked_path.parent.parent / blocked_path.name
    released_at = _utc_now()
    by_s = _one_line(by) or _caller_label()
    cond_s = _one_line(condition) or "manual unblock, no reason given"
    evid_s = _one_line(evidence) or "none recorded"

    if dst.exists():
        return {
            "ok": False,
            "error": "ambiguous",
            "message": (
                f"followup '{dst.name}' exists in both followup/ root and "
                f"followup/{BLOCKED_SUBDIR_NAME}/; resolve manually"
            ),
        }
    try:
        original = blocked_path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        return {"ok": False, "error": "io_error", "message": f"read failed: {exc}"}

    # A release means what the originator had to do is done: tick the
    # unchecked items of the ## Human acceptance head (directive 1e87fb4f),
    # so the close gate does not refuse the woken track over them.
    ticked_text, _n = _tick_human_items(original, None, f"released {released_at}")
    # The waiting fields go; the Released section records them.
    ticked_text, was = _drop_frontmatter_keys(ticked_text, WAITING_FIELDS)
    if ticked_text.endswith("\n\n") or not ticked_text:
        sep = ""
    elif ticked_text.endswith("\n"):
        sep = "\n"
    else:
        sep = "\n\n"
    try:
        blocked_path.write_text(
            ticked_text + sep + _released_section(
                released_at, by_s, cond_s, evid_s, was),
            encoding="utf-8",
        )
    except OSError as exc:
        return {"ok": False, "error": "io_error", "message": f"write failed: {exc}"}

    dst.parent.mkdir(parents=True, exist_ok=True)
    try:
        blocked_path.rename(dst)
    except OSError as exc:
        try:
            blocked_path.write_text(original, encoding="utf-8")
        except OSError:
            pass
        return {"ok": False, "error": "io_error", "message": f"mv failed: {exc}"}

    _emit_followup_event(
        "followup.released",
        track=track,
        payload={
            "track": track,
            "instance": instance,
            "name": dst.name,
            "path": str(dst),
            "released_at": released_at,
            "by": by_s,
            "condition": cond_s,
            "evidence": evid_s,
        },
        tracks_dir=tracks_dir,
    )
    return {
        "ok": True,
        "released_at": released_at,
        "by": by_s,
        "condition": cond_s,
        "evidence": evid_s,
        "path": str(dst),
    }


def _item_refusal(followup_dir: Path, name: str, verb: str) -> Optional[dict]:
    """An action item is a file in the originator track's followup folder
    that carries ``item:``. The generic followup verbs do not apply to it:
    ``reflect action-item complete`` does (blocked-work unit 2a)."""
    for p in (followup_dir / name, followup_dir / BLOCKED_SUBDIR_NAME / name,
              followup_dir / ".completed" / name):
        if not p.is_file():
            continue
        try:
            hdr, _ = _parse_yaml_fm(p.read_text(errors="replace"))
        except OSError:
            continue
        if "item" in hdr:
            return {
                "ok": False,
                "error": "action_item",
                "message": (
                    f"'{name}' is an action item (item:{hdr['item']}); "
                    f"followup {verb} does not apply to it. Use "
                    f"`reflect action-item complete item:{hdr['item']}` "
                    f"(add --withdrawn to drop it)."
                ),
            }
    return None


def block_followup(
    name: str,
    *,
    track: Optional[str] = None,
    instance: Optional[int] = None,
    tracks_dir: Optional[Path] = None,
    waiting_on: "Optional[str | list[str]]" = None,
    questions: "Optional[int | str | list]" = None,
    needs: "Optional[str | list[str]]" = None,
    work: Optional[str] = None,
    criteria: Optional[str] = None,
    record_waiter: bool = True,
) -> dict:
    """Move a followup file from followup/ root into blocked-on-trigger/.

    With ``questions``, the followup is recorded as a waiter on each open
    number in the question registry, with ``work`` (finished | stopped; a
    warning asks for it when absent) and ``criteria``. A number that is
    already closed releases the followup again. ``record_waiter`` False is
    for `action-item create`, which records its own.

    ``questions`` (originator directive 7075b6bf): the originator question
    numbers this commitment waits on, written as ``waiting_on_questions:
    [319]`` (replacing any stored value) so `answered` can find it.

    ``needs`` (directive 1e87fb4f): what the originator must do or decide
    to unblock it. Each entry becomes a ``- [ ] originator: <need>`` item of
    the ``## Human acceptance`` head at the top of the body. When
    waiting_on names ``originator`` and neither ``needs`` nor an unchecked
    item already in the head says what is needed, the block is refused
    with error ``needs_required`` and nothing changes.

    Idempotent: if the file is already in blocked-on-trigger/, this is
    a no-op success. Refuses on:
      - track not found
      - followup file not found in either location
      - ambiguous (file exists in both root and blocked-on-trigger/)

    If waiting_on is given, it is written to the followup's outer YAML
    frontmatter as a one-line list, ``waiting_on: [originator]`` or
    ``waiting_on: [crimes-drafter, crimes-worker]``, replacing any stored
    value, on a fresh block and on a re-block. A string means one entry
    (it is not split). When waiting_on is None or has no entries the
    field is left as it is. This enables the --waiting-on filter.

    A fresh block (the file moved) also stamps ``blocked_at: <UTC time>``
    and ``blocked_by: <wake id | control session>`` in the frontmatter and
    emits ``followup.blocked`` to agent/runtime/events/<date>.jsonl. An
    idempotent re-block changes neither.

    When instance is None, $REFLECT_INSTANCE is consulted (only when
    track is the caller's own $REFLECT_TRACK); a value >0
    targets tracks/<track>/.instances/<n>/followup/ rather than the
    track-level directory. Instance 0 and unset both resolve to the
    track-level directory. When instance is not passed and the name is
    not found there, the track level and every ``.instances/<n>/`` are
    searched (see _locate_followup).

    Returns {ok, track, instance, name, state, moved} on success or
    {ok: False, error, message} on failure.
    """
    try:
        track = _resolve_track(track)
    except FollowupArgError as exc:
        return {"ok": False, "error": "argument", "message": str(exc)}

    wo_entries = waiting_on_entries(waiting_on)
    q_given = questions is not None and questions != [] and questions != ""
    q_list = question_numbers(questions) if q_given else []
    if q_given and (not q_list or len(q_list) != len(
            questions if isinstance(questions, (list, tuple)) else [questions])):
        return {"ok": False, "error": "argument",
                "message": f"question numbers must be positive integers, got {questions!r}"}
    need_list = [n for n in (needs if isinstance(needs, (list, tuple)) else [needs])
                 if n is not None and str(n).strip()]
    need_list = [str(n) for n in need_list]
    work = str(work or "").strip().lower() or None
    if work and work not in ("finished", "stopped"):
        return {"ok": False, "error": "argument",
                "message": f"--work must be finished or stopped, got {work!r}"}

    track_dir = _track_dir(track, tracks_dir)
    if not track_dir.exists():
        return {
            "ok": False,
            "error": "track_not_found",
            "message": f"track '{track}' not found",
        }

    resolved_instance, err = _locate_followup(
        track, name, _resolve_instance(instance, track), instance is not None,
        ("followup", f"followup/{BLOCKED_SUBDIR_NAME}"), tracks_dir,
    )
    if err:
        return err
    base = _resolve_followup_base(track, resolved_instance, tracks_dir)
    followup_dir = base / "followup"
    blocked_dir = followup_dir / BLOCKED_SUBDIR_NAME
    src = followup_dir / name
    dst = blocked_dir / name
    refused = _item_refusal(followup_dir, name, "block")
    if refused:
        return refused

    src_exists = src.is_file()
    dst_exists = dst.is_file()

    if "originator" in wo_entries and not need_list:
        target = src if src_exists else dst
        try:
            has_head = bool(needs_items(target.read_text(errors="replace")))
        except OSError:
            has_head = False
        if not has_head:
            return {
                "ok": False,
                "error": "needs_required",
                "message": (
                    "blocking on the originator needs --needs: say exactly what "
                    "the originator must do or decide (the question number, the "
                    "question and its options, or the action), e.g. --needs "
                    "\"Answer question 319: a) ... s) ...\""
                ),
            }

    def _with_waiters(result: dict, path: Path) -> dict:
        if not (q_list and record_waiter):
            return result
        warnings = []
        if not work:
            warnings.append("say what the wait leaves: --work finished (only the answer is "
                            "left) or --work stopped (the work cannot go on without it)")
        from agent.cli.ops import action_request_waiters as _w
        warnings += _w.record_block(
            track, resolved_instance, path, q_list, work=work,
            criteria=" ".join(str(criteria or "").split()),
            tracks_dir=_tracks_dir(tracks_dir))
        return {**result, "warnings": warnings} if warnings else result

    def _write_links(path: Path) -> None:
        if q_list:
            _write_frontmatter_field(path, QUESTIONS_KEY, format_questions(q_list))
        if need_list:
            _insert_needs_head(path, need_list)

    if src_exists and dst_exists:
        return {
            "ok": False,
            "error": "ambiguous",
            "message": (
                f"followup '{name}' exists in both followup/ root and "
                f"followup/{BLOCKED_SUBDIR_NAME}/; resolve manually"
            ),
        }

    if dst_exists and not src_exists:
        # Already blocked. Idempotent no-op; still apply waiting_on if given.
        if wo_entries:
            _write_frontmatter_field(dst, "waiting_on", wo_entries)
        _write_links(dst)
        return _with_waiters({
            "ok": True,
            "track": track,
            "instance": resolved_instance,
            "name": name,
            "state": "blocked",
            "moved": False,
        }, dst)

    if not src_exists:
        inst_note = (
            f" (.instances/{resolved_instance}/followup/)" if resolved_instance else ""
        )
        return {
            "ok": False,
            "error": "not_found",
            "message": (
                f"followup '{name}' not found in {track}/followup/"
                f"{inst_note} (or {BLOCKED_SUBDIR_NAME}/)"
            ),
        }

    blocked_dir.mkdir(parents=True, exist_ok=True)
    try:
        src.rename(dst)
    except OSError as exc:
        return {
            "ok": False,
            "error": "io_error",
            "message": f"mv failed: {exc}",
        }

    if wo_entries:
        _write_frontmatter_field(dst, "waiting_on", wo_entries)
    _write_links(dst)

    blocked_at = _utc_now()
    blocked_by = _caller_wake_id() or "control session"
    _write_frontmatter_field(dst, "blocked_at", blocked_at)
    _write_frontmatter_field(dst, "blocked_by", blocked_by)
    _emit_followup_event(
        "followup.blocked",
        track=track,
        payload={
            "track": track,
            "instance": resolved_instance,
            "name": name,
            "path": str(dst),
            "blocked_at": blocked_at,
            "blocked_by": blocked_by,
            "waiting_on": wo_entries or None,
            "waiting_on_questions": q_list or None,
            "needs": need_list or None,
        },
        tracks_dir=tracks_dir,
    )

    return _with_waiters({
        "ok": True,
        "track": track,
        "instance": resolved_instance,
        "name": name,
        "state": "blocked",
        "moved": True,
        "blocked_at": blocked_at,
        "blocked_by": blocked_by,
        "waiting_on_questions": q_list,
        "needs": need_list,
    }, dst)


def unblock_followup(
    name: str,
    *,
    track: Optional[str] = None,
    instance: Optional[int] = None,
    tracks_dir: Optional[Path] = None,
    reason: Optional[str] = None,
    evidence: Optional[str] = None,
) -> dict:
    """Move a followup file from blocked-on-trigger/ back into followup/.

    The move goes through release(), which appends a ``## Released``
    section (condition = ``reason``, evidence = ``evidence``) and emits
    ``followup.released``. Without a reason the section says so.

    Idempotent: if the file is already in the root, this is a no-op
    success with no section and no event. Same refusal modes as
    block_followup.

    When instance is None, $REFLECT_INSTANCE is consulted (only when
    track is the caller's own $REFLECT_TRACK); a value >0
    targets tracks/<track>/.instances/<n>/followup/ rather than the
    track-level directory. When instance is not passed and the name is
    not found there, the track level and every ``.instances/<n>/`` are
    searched (see _locate_followup).

    Returns {ok, track, instance, name, state, moved, released} on
    success or {ok: False, error, message} on failure.
    """
    try:
        track = _resolve_track(track)
    except FollowupArgError as exc:
        return {"ok": False, "error": "argument", "message": str(exc)}

    track_dir = _track_dir(track, tracks_dir)
    if not track_dir.exists():
        return {
            "ok": False,
            "error": "track_not_found",
            "message": f"track '{track}' not found",
        }

    resolved_instance, err = _locate_followup(
        track, name, _resolve_instance(instance, track), instance is not None,
        ("followup", f"followup/{BLOCKED_SUBDIR_NAME}"), tracks_dir,
    )
    if err:
        return err
    base = _resolve_followup_base(track, resolved_instance, tracks_dir)
    followup_dir = base / "followup"
    blocked_dir = followup_dir / BLOCKED_SUBDIR_NAME
    src = blocked_dir / name
    dst = followup_dir / name
    refused = _item_refusal(followup_dir, name, "unblock")
    if refused:
        return refused

    src_exists = src.is_file()
    dst_exists = dst.is_file()

    if src_exists and dst_exists:
        return {
            "ok": False,
            "error": "ambiguous",
            "message": (
                f"followup '{name}' exists in both followup/ root and "
                f"followup/{BLOCKED_SUBDIR_NAME}/; resolve manually"
            ),
        }

    if dst_exists and not src_exists:
        # Already in root. Idempotent no-op.
        return {
            "ok": True,
            "track": track,
            "instance": resolved_instance,
            "name": name,
            "state": "active",
            "moved": False,
        }

    if not src_exists:
        inst_note = (
            f" (.instances/{resolved_instance}/followup/)" if resolved_instance else ""
        )
        return {
            "ok": False,
            "error": "not_found",
            "message": (
                f"followup '{name}' not found in "
                f"{track}/followup/{BLOCKED_SUBDIR_NAME}/"
                f"{inst_note} (or followup/ root)"
            ),
        }

    rel = release(
        src,
        track=track,
        instance=resolved_instance,
        condition=reason,
        evidence=evidence,
        tracks_dir=tracks_dir,
    )
    if not rel.get("ok"):
        return rel

    return {
        "ok": True,
        "track": track,
        "instance": resolved_instance,
        "name": name,
        "state": "active",
        "moved": True,
        "released": rel,
    }


def _detect_unfilled_progress(path: Path) -> bool:
    """Return True if the ## Progress section still contains placeholder text.

    The auto-generated followup body contains::

        ## Progress

        (empty on creation)

        ## Remaining

        (populated as items ship)

    Either placeholder still present in the file is treated as a signal
    that the agent may not have recorded what was actually done.
    """
    _PLACEHOLDERS = frozenset({"(empty on creation)", "(populated as items ship)"})
    try:
        text = path.read_text(errors="replace")
    except OSError:
        return False
    for line in text.splitlines():
        if line.strip() in _PLACEHOLDERS:
            return True
    return False


def _find_unchecked_acceptance(path: Path) -> list[str]:
    """Unchecked items across every ``## Acceptance`` section of a followup.

    Delegates to the shared parser in ``agent/lib/acceptance.py``, the
    same one the benchmark lifecycle reconciler uses for rule L6
    (code.acceptance-checkbox-parser~c2e181a5). A BOOT followup copies
    the whole directive, whose own Acceptance section (often numbered,
    with no checkboxes) comes before the wake's checklist; every
    section is read. Returns [] when the file cannot be read or has no
    unchecked checkbox item.
    """
    try:
        text = path.read_text(errors="replace")
    except OSError:
        return []
    return _acceptance.unchecked_items(text)


def _stamp_closed_at(path: Path, closed_at: Optional[str] = None) -> bool:
    """Write ``closed_at: <ISO UTC>`` into the followup's first frontmatter.

    The benchmark lifecycle reconciler reads this stamp as the close time
    (design.benchmark-lifecycle-loop~4ff27575 L5). An existing stamp is
    kept. A file with no frontmatter gets one. Returns True when written.
    """
    from datetime import datetime, timezone

    stamp = closed_at or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False
    lines = text.split("\n")
    if lines and lines[0].strip() == "---":
        end = None
        for i in range(1, min(len(lines), 80)):
            if lines[i].strip() == "---":
                end = i
                break
            if lines[i].startswith("closed_at:"):
                return False
        if end is None:
            return False
        lines.insert(end, f"closed_at: {stamp}")
        new_text = "\n".join(lines)
    else:
        new_text = f"---\nclosed_at: {stamp}\n---\n\n{text}"
    try:
        path.write_text(new_text, encoding="utf-8")
    except OSError:
        return False
    return True


def close_followup(
    name: str,
    *,
    track: Optional[str] = None,
    instance: Optional[int] = None,
    tracks_dir: Optional[Path] = None,
    waive: bool = False,
    landed: bool = False,
    failed: Optional[str] = None,
    commit: Optional[str] = None,
) -> dict:
    """Move a followup file from followup/ root into followup/.completed/.

    A followup whose frontmatter has ``plan:`` and ``unit:`` is a plan
    unit's (plan design 4.3). It closes only with ``landed=True`` (appends
    ``landed`` to the plan's ledger and releases the units that waited on
    it) or ``failed="<reason>"`` (appends ``failed`` with the reason and
    leaves the waiters held; the plan sweep tells the originator). A bare
    close is
    refused with ``plan_unit_needs_outcome``, except for an addendum's
    followup and for a unit the ledger already shows landed, failed or
    dropped. ``commit`` is recorded on the ``landed`` event. With
    ``failed`` the unchecked ``## Acceptance`` items do not stop the close.

    If the followup file carries a ``## Acceptance`` section with unchecked
    items (lines starting ``- [ ]``), the close is refused unless
    ``waive=True``.  Pass ``waive=True`` only when the sender has explicitly
    waived a pending item in writing.

    Idempotent: if the file is already in ``.completed/``, returns success
    with ``moved=False``.

    When instance is None, $REFLECT_INSTANCE is consulted (only when
    track is the caller's own $REFLECT_TRACK); a value >0
    targets tracks/<track>/.instances/<n>/followup/ rather than the
    track-level directory.

    Returns {ok, track, instance, name, state, moved, unchecked, warnings}
    on success or {ok: False, error, message, unchecked} on failure.

    ``warnings`` is a list of advisory strings (non-empty only when the
    followup looks like it may not have been fully filled in, e.g. the
    ``## Progress`` section still contains placeholder text from creation).
    The close succeeds regardless; warnings are informational only.

    Error codes:
      - ``argument``             — missing track
      - ``track_not_found``      — track directory absent
      - ``not_found``            — file not in followup/ root
      - ``blocked``              — file is in blocked-on-trigger/; unblock first
      - ``unchecked_acceptance`` — unchecked items in ## Acceptance (waive=False)
      - ``io_error``             — filesystem failure during rename
    """
    try:
        track = _resolve_track(track)
    except FollowupArgError as exc:
        return {"ok": False, "error": "argument", "message": str(exc)}

    track_dir = _track_dir(track, tracks_dir)
    if not track_dir.exists():
        return {
            "ok": False,
            "error": "track_not_found",
            "message": f"track '{track}' not found",
        }

    resolved_instance, err = _locate_followup(
        track, name, _resolve_instance(instance, track), instance is not None,
        ("followup", "followup/.completed", f"followup/{BLOCKED_SUBDIR_NAME}"),
        tracks_dir,
    )
    if err:
        return {**err, "unchecked": []}
    base = _resolve_followup_base(track, resolved_instance, tracks_dir)
    followup_dir = base / "followup"
    completed_dir = followup_dir / ".completed"
    blocked_dir = followup_dir / BLOCKED_SUBDIR_NAME

    src = followup_dir / name
    dst = completed_dir / name
    refused = _item_refusal(followup_dir, name, "close")
    if refused:
        return {**refused, "unchecked": []}

    if not src.is_file():
        # Already completed?
        if dst.is_file():
            return {
                "ok": True,
                "track": track,
                "instance": resolved_instance,
                "name": name,
                "state": "completed",
                "moved": False,
                "unchecked": [],
                "warnings": [],
            }
        # In blocked-on-trigger?
        if (blocked_dir / name).is_file():
            return {
                "ok": False,
                "error": "blocked",
                "message": (
                    f"followup '{name}' is in followup/blocked-on-trigger/; "
                    f"unblock it first before closing"
                ),
                "unchecked": [],
            }
        inst_note = (
            f" (.instances/{resolved_instance}/followup/)" if resolved_instance else ""
        )
        return {
            "ok": False,
            "error": "not_found",
            "message": (
                f"followup '{name}' not found in {track}/followup/{inst_note}"
            ),
            "unchecked": [],
        }

    # Plan units close with an outcome (plan design 4.3).
    from agent.lib import plan_release as _pr
    proot = _tracks_dir(tracks_dir).parents[2]
    meta = _pr.followup_meta(src)
    is_unit = bool(meta["plan"] and meta["unit"])
    gate = None
    if landed and failed is not None:
        gate = ("argument", "give --landed or --failed, not both")
    elif failed is not None and not failed.strip():
        gate = ("argument", "--failed needs a reason")
    elif (landed or failed is not None) and not is_unit:
        gate = ("not_plan_unit", f"followup '{name}' has no plan: and unit: "
                "in its frontmatter; close it with no --landed or --failed")
    elif (landed or failed is not None) and meta["addendum"]:
        gate = ("addendum_followup",
                f"followup '{name}' is an addendum to {meta['unit']}, not the "
                "unit's own followup; close it with no flag, and close the "
                "unit's followup with --landed or --failed")
    elif is_unit and not meta["addendum"] and not landed and failed is None \
            and _pr.terminal_state(meta["plan"], meta["unit"], proot) is None:
        gate = ("plan_unit_needs_outcome",
                f"followup '{name}' is unit {meta['unit']} of plan "
                f"{meta['plan']}. Close it with --landed (it is on main; "
                "units that waited on it are released) or --failed "
                "\"<reason>\" (it cannot be delivered; its waiters stay held "
                "and the plan sweep tells the originator)")
    if gate:
        return {"ok": False, "error": gate[0], "message": gate[1],
                "unchecked": []}

    # Check acceptance section. A failed unit keeps its unchecked items.
    unchecked = _find_unchecked_acceptance(src)
    if unchecked and not waive and failed is None:
        return {
            "ok": False,
            "error": "unchecked_acceptance",
            "message": (
                f"{len(unchecked)} unchecked acceptance item(s) in '{name}'; "
                f"check them or pass waive=True if the sender has explicitly "
                f"waived them in writing"
            ),
            "unchecked": unchecked,
        }

    # Check for unfilled progress (soft warning only — does not block close).
    warnings: list[str] = []
    if _detect_unfilled_progress(src):
        warnings.append(
            "Progress section appears unfilled — verify all directive "
            "steps are complete before closing"
        )

    # The outcome goes into the ledger first: it is the fact, and a
    # second try after a failed move finds it there and writes nothing.
    plan_res = None
    if landed:
        plan_res = _pr.land_unit(meta["plan"], meta["unit"], proot,
                                 commit=commit)
    elif failed is not None:
        plan_res = _pr.fail_unit(meta["plan"], meta["unit"], failed, proot)
    if plan_res is not None and not plan_res.get("ok"):
        return {"ok": False, "error": plan_res.get("error"),
                "message": plan_res.get("message"), "unchecked": unchecked}

    completed_dir.mkdir(parents=True, exist_ok=True)
    # L5: stamp the close time before the move, so a completed followup
    # carries it. A failed stamp does not stop the close; the reconciler
    # then falls back to the file's mtime.
    _stamp_closed_at(src)
    try:
        src.rename(dst)
    except OSError as exc:
        return {
            "ok": False,
            "error": "io_error",
            "message": f"mv failed: {exc}",
            "unchecked": unchecked,
        }

    # An open action item that names this followup has nothing left to
    # release: withdraw it (blocked-work unit 2a). In the registry the
    # followup stops waiting, and a request left with no waiter is moot.
    try:
        from agent.cli.ops import action_item as _ai
        withdrawn = _ai.withdraw_open_for_followup(track, name, tracks_dir=tracks_dir,
                                                   instance=resolved_instance)
    except Exception as exc:  # never fail a close over its items
        withdrawn = []
        warnings.append(f"could not withdraw action items: {exc}")
    if withdrawn:
        warnings.append(f"withdrew open action item(s): {', '.join(withdrawn)}")

    return {
        "ok": True,
        "track": track,
        "instance": resolved_instance,
        "name": name,
        "state": "completed",
        "moved": True,
        "unchecked": unchecked,
        "warnings": warnings,
        "withdrawn_items": withdrawn,
        **({"plan": plan_res} if plan_res is not None else {}),
    }


def list_followups(
    *,
    track: Optional[str] = None,
    tracks_dir: Optional[Path] = None,
) -> dict:
    """List active and blocked followups for a track.

    Returns {ok, track, active: [name, ...], blocked: [name, ...]} on
    success or {ok: False, error, message} on failure.
    """
    try:
        track = _resolve_track(track)
    except FollowupArgError as exc:
        return {"ok": False, "error": "argument", "message": str(exc)}

    track_dir = _track_dir(track, tracks_dir)
    if not track_dir.exists():
        return {
            "ok": False,
            "error": "track_not_found",
            "message": f"track '{track}' not found",
        }

    followup_dir = _followup_dir(track, tracks_dir)
    blocked_dir = _blocked_dir(track, tracks_dir)

    active = [p.name for p in _list_md(followup_dir)]
    blocked = [p.name for p in _list_md(blocked_dir)]

    return {
        "ok": True,
        "track": track,
        "active": active,
        "blocked": blocked,
    }


def list_followups_all(
    *,
    waiting_on: Optional[str] = None,
    state: Optional[str] = None,
    include_paused: bool = False,
    tracks_dir: Optional[Path] = None,
    question: Optional[int] = None,
) -> dict:
    """List followups across every track and every instance.

    ``question`` keeps rows whose ``waiting_on_questions`` holds that
    number. Rows also carry ``waiting_on_questions`` and ``needs`` (the
    unchecked items of the ``## Human acceptance`` head).

    Parameters:
      waiting_on     — keep rows whose waiting_on list holds this entry
                       ('originator', 'external', 'none' or a track
                       name; None = no filter; return all)
      state          — filter to 'open' or 'blocked' (None = both)
      include_paused — include tracks with manual.flag / disabled.flag
                       (default False; excluded count is reported)
      tracks_dir     — override the tracks root (testing)

    Returns {ok, rows, total, paused_excluded, filters}.

    Each row: {track, instance, state, name, subject, waiting_on,
               waiting_on_heuristic, blocked_on, age_seconds}
    where waiting_on is a list of strings (waiting_on_entries).
    """
    td = _tracks_dir(tracks_dir)
    if not td.exists():
        return {
            "ok": False,
            "error": "tracks_dir_not_found",
            "message": f"tracks directory not found: {td}",
        }

    rows: list[dict] = []
    paused_excluded = 0

    for track_path in sorted(td.iterdir()):
        if is_alias(track_path) or not track_path.is_dir():
            continue
        if track_path.name.startswith(".") or track_path.name == "originator":
            continue

        is_paused = (
            (track_path / "manual.flag").exists()
            or (track_path / "disabled.flag").exists()
        )
        if is_paused and not include_paused:
            # Count excluded rows for the report.
            for sub in ("followup", "followup/blocked-on-trigger"):
                d = track_path / sub
                if d.is_dir():
                    paused_excluded += sum(1 for _ in d.glob("*.md"))
            continue

        # Main track
        _collect_followups(rows, track_path.name, None, track_path)

        # Instances: .instances/<n>/
        instances_dir = track_path / ".instances"
        if instances_dir.is_dir():
            for inst in sorted(instances_dir.iterdir()):
                if inst.is_dir() and inst.name.isdigit():
                    _collect_followups(
                        rows, track_path.name, int(inst.name), inst
                    )

    # Apply filters
    filtered = rows
    if state is not None:
        filtered = [r for r in filtered if r["state"] == state]
    if waiting_on is not None:
        filtered = [r for r in filtered if waiting_on in r["waiting_on"]]
    if question is not None:
        filtered = [r for r in filtered if question in r.get(QUESTIONS_KEY, [])]

    return {
        "ok": True,
        "rows": filtered,
        "total": len(filtered),
        "paused_excluded": paused_excluded,
        "filters": {
            "waiting_on": waiting_on,
            "state": state,
            "include_paused": include_paused,
            "question": question,
        },
    }


# ── answered: close or release what waited on a question ──────────────────────
# Originator directive 7075b6bf (2026-12-19). The session that sends the
# originator's answer to question N runs `reflect followup answered N`, in
# the same step, so a commitment parked on that question does not go on
# showing "waiting on originator". Nothing here runs on a timer.

def _blocked_holders(tracks_dir: Optional[Path] = None):
    """(track, instance, blocked dir) for every track and instance,
    paused tracks included."""
    td = _tracks_dir(tracks_dir)
    if not td.is_dir():
        return
    for track_path in sorted(td.iterdir()):
        if (is_alias(track_path) or not track_path.is_dir()
                or track_path.name.startswith(".")):
            continue
        yield track_path.name, None, track_path / "followup" / BLOCKED_SUBDIR_NAME
        inst_root = track_path / ".instances"
        if inst_root.is_dir():
            for inst in sorted(inst_root.iterdir(), key=lambda p: p.name):
                if inst.is_dir() and inst.name.isdigit() and int(inst.name) > 0:
                    yield (track_path.name, int(inst.name),
                           inst / "followup" / BLOCKED_SUBDIR_NAME)


def find_by_question(question: int, tracks_dir: Optional[Path] = None) -> list[dict]:
    """Every blocked commitment whose waiting_on_questions holds question."""
    out = []
    for track, inst, d in _blocked_holders(tracks_dir):
        for p in _list_md(d):
            try:
                hdr = link_header(p.read_text(errors="replace"))
            except OSError:
                continue
            qs = question_numbers(hdr.get(QUESTIONS_KEY))
            if question in qs:
                out.append({"track": track, "instance": inst, "path": p,
                            "name": p.name, "questions": qs,
                            "answered": question_numbers(hdr.get(ANSWERED_KEY))})
    return out


def answered_question(
    question: "int | str",
    *,
    mode: str,
    note: str,
    tracks_dir: Optional[Path] = None,
    dry_run: bool = False,
    outcome: Optional[str] = None,
    item: Optional[int] = None,
) -> dict:
    """Close or release every blocked commitment waiting on ``question``.

    For each match (any track, any instance, paused tracks included):

    - the question moves from ``waiting_on_questions`` to
      ``answered_questions``, and human items that name it are ticked;
    - if it still waits on other questions it stays blocked, with an
      ``## Answered question N`` section (action ``noted``);
    - else every remaining human item is ticked and, with
      ``mode="release"``, release() moves it back to followup/ with
      condition ``question N answered`` and the note as evidence; with
      ``mode="close"`` it gets a ``## Closed`` section that names the
      answer and lists the Acceptance items the answer made moot, a
      ``closed_at`` stamp, and moves to followup/.completed/.

    Emits ``followup.answered`` per commitment touched. A commitment with
    no ``waiting_on_questions`` is never touched.

    ``outcome`` ``failed`` or ``dropped`` (a request that was tried and did
    not work, or that the originator dropped): the human boxes that name the
    question, or ``item:<item>``, are marked and left unticked.

    Returns {ok, question, mode, note, dry_run, touched: [...], total}.
    """
    qs = question_numbers(question)
    if len(qs) != 1:
        return {"ok": False, "error": "argument",
                "message": f"question must be one positive integer, got {question!r}"}
    q = qs[0]
    if mode not in ("close", "release"):
        return {"ok": False, "error": "argument",
                "message": "mode must be close or release (--close or --release)"}
    note_s = _one_line(note)
    if not note_s:
        return {"ok": False, "error": "argument",
                "message": "--note is required: name the answer and the directive that carries it"}

    touched: list[dict] = []
    for hit in find_by_question(q, tracks_dir):
        path: Path = hit["path"]
        remaining = [x for x in hit["questions"] if x != q]
        action = "noted" if remaining else ("released" if mode == "release" else "closed")
        # A plan unit is released only through release_ready, and an answer
        # never closes it (plan design section 6).
        from agent.lib import plan_release as _pr
        unit = _pr.followup_unit(path)
        if unit and not remaining:
            action = "release_ready"
        row = {"track": hit["track"], "instance": hit["instance"], "name": hit["name"],
               "action": action, "remaining_questions": remaining}
        if dry_run:
            touched.append({**row, "path": str(path)})
            continue
        now = _utc_now()
        said = outcome if outcome in ("dropped", "withdrawn") else "answered"
        stamp = f"{said}: question {q}, {now}"
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            touched.append({**row, "action": "error", "message": f"read failed: {exc}"})
            continue
        if outcome in ("failed", "dropped"):
            text = _mark_unmet_items(text, q, item, outcome, now, every=not remaining)
        text, ticked = _tick_human_items(text, q, stamp)
        if item is not None:
            text, more = _tick_boxes_of_item(text, item, stamp)
            ticked += more
        if not remaining:
            text, more = _tick_human_items(text, None, stamp)
            ticked += more
        if remaining or (mode == "close" and not unit):
            sep = "" if text.endswith("\n\n") else ("\n" if text.endswith("\n") else "\n\n")
            if remaining:
                text += sep + (f"## Answered question {q} {now}\n"
                               f"by: {_caller_label()}\n"
                               f"note: {note_s}\n"
                               f"still waiting on questions: {format_questions(remaining)}\n")
            else:
                moot = _acceptance.unchecked_items(text)
                text += sep + (f"## Closed {now}\n"
                               f"by: {_caller_label()}\n"
                               f"condition: question {q} answered; the answer replaces this work\n"
                               f"evidence: {note_s}\n"
                               f"waived: {len(moot)} unchecked acceptance item(s)\n")
        try:
            path.write_text(text, encoding="utf-8")
        except OSError as exc:
            touched.append({**row, "action": "error", "message": f"write failed: {exc}"})
            continue
        _write_frontmatter_field(path, QUESTIONS_KEY, format_questions(remaining))
        answered = hit["answered"] + ([q] if q not in hit["answered"] else [])
        _write_frontmatter_field(path, ANSWERED_KEY, format_questions(answered))

        final = path
        if action == "release_ready":
            if mode == "close":
                row.update(action="held", message=(
                    f"unit {unit[1]} of plan {unit[0]} is not closed by an "
                    "answer; drop it with `reflect plan drop` or close it "
                    "with --landed or --failed"))
            else:
                try:
                    rr = _pr.release_ready(
                        unit[0], unit[1], _tracks_dir(tracks_dir).parents[2],
                        reason=f"question {q} {said}")
                except _pr.ReleaseError as exc:
                    touched.append({**row, "action": "error", "message": str(exc)})
                    continue
                if rr["released"]:
                    row["action"] = "released"
                    final = Path(rr["paths"][0])
                else:
                    row.update(action="held", reasons=rr["reasons"])
        elif action == "released":
            rel = release(path, track=hit["track"], instance=hit["instance"],
                          condition=f"question {q} {said}", evidence=note_s,
                          tracks_dir=tracks_dir)
            if not rel.get("ok"):
                touched.append({**row, "action": "error", "message": rel.get("message")})
                continue
            final = Path(rel["path"])
        elif action == "closed":
            dst = path.parent.parent / ".completed" / path.name
            if dst.exists():
                touched.append({**row, "action": "error",
                                "message": f"{dst} already exists; resolve manually"})
                continue
            _stamp_closed_at(path, now)
            dst.parent.mkdir(parents=True, exist_ok=True)
            try:
                path.rename(dst)
            except OSError as exc:
                touched.append({**row, "action": "error", "message": f"mv failed: {exc}"})
                continue
            final = dst
        _emit_followup_event(
            "followup.answered",
            track=hit["track"],
            payload={**row, "question": q, "note": note_s, "path": str(final),
                     "ticked": ticked, "at": now},
            tracks_dir=tracks_dir,
        )
        touched.append({**row, "path": str(final), "ticked": ticked})

    errors = [r for r in touched if r["action"] == "error"]
    return {
        "ok": not errors,
        **({"error": "partial", "message": f"{len(errors)} commitment(s) failed"} if errors else {}),
        "question": q,
        "mode": mode,
        "note": note_s,
        "dry_run": dry_run,
        "touched": touched,
        "total": len(touched),
    }
