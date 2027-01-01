# @scry.entry
# id: code.dashboard-core-followups~a84e8132
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:dashboard", "dashboard", "topic:followups", "followups",
#        "topic:react-migration", "react-migration", "topic:read-model",
#        "read-model", "topic:waiting-on", "waiting-on",
#        "scope:reflect-mcp", "reflect-mcp"]
# summary: >
#   The dashboard's followups read model, moved out of app.py for React
#   migration unit P6 (spec.reflect-dashboard-followups~505ee937 FR1 to
#   FR3). entries(track_dirs) lists every followup file of every track
#   and instance folder (open, blocked-on-trigger, .completed) from
#   folder listings cached by mtime, with no file read. light(entry) adds
#   the ordering time and the waiting-on value from the first 4 KB of the
#   file; full(entry) adds the subject and the blocked reason. Both are
#   cached per file by mtime and size, so a page of the list parses only
#   the rows it needs: counts come from listings, the sort from light
#   rows, and the subject from the rows on the page. rows() gives the
#   legacy page its row dicts. find() and read_followup() serve the
#   reader. Also: followups list speed, slow /followups, 7000 followup
#   files, waiting_on heuristic, followup subject, embedded message,
#   blocked reason, per-file cache, CSafeLoader.
# rationale: >
#   The legacy list opened every followup file three times on each load
#   (15 to 21 s with about 7,000 files). One read model with per-file
#   caching serves both UIs and lets the API answer a page in well under
#   2 s.
# applies: >
#   changing which folders the followups list reads, changing how a
#   followup's subject or waiting-on value is found, adding a field to
#   the followups API, debugging a slow or stale followups list
# seeded_questions:
#   - "Where does the dashboard find followups?"
#   - "Why was the followups page slow and what made it fast?"
#   - "How is a followup's subject found?"
#   - "followups read model cache"
#   - "waiting_on heuristic keywords"
# implements: ["design.reflect-dashboard-react-migration~5ce94ef1",
#              "spec.reflect-dashboard-followups~505ee937"]
# @scry.entry.end
# @scry.bind p6 spec.reflect-dashboard-followups~505ee937#FR1,FR2,FR3
"""Followups read model (spec.reflect-dashboard-followups FR1 to FR3)."""
from __future__ import annotations

import datetime as dt
import os
import re
from pathlib import Path

import yaml

from agent.dashboard.core.reports import (
    FM_RE, NAME_RE, SCRY_RE, parse_when, split_frontmatter, _parse_yaml_or_kvlines,
)
from agent.lib.followup_title import wrapped_title

SUBDIRS = (("followup", "open"),
           ("followup/blocked-on-trigger", "blocked"),
           ("followup/.completed", "done"))
STATES = ("open", "blocked", "done")
WAITING = ("originator", "external", "none")
HEAD_BYTES = 4096

TS_PREFIX_RE = re.compile(r"^\d{4}-\d\d-\d\dT\d\d-\d\d-\d\dZ-?")
# The first ---...--- block anywhere in a body: the embedded message header.
EMBEDDED_FM_RE = re.compile(r"(?m)^---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|$)", re.S)
# Leading "# Followup: ..." H1 of an auto-created followup.
FOLLOWUP_H1_RE = re.compile(r"^#\s+[Ff]ollowup:.*\n?", re.M)
# The runtime's quoted notice (> lines after the H1).
AUTOCREATED_BQ_RE = re.compile(r"(?m)(^[ \t]*>.*\n?)+")

ORIGINATOR_WORDS = ("originator", "originator's", "awaiting review",
                    "waiting on originator", "missing key", "missing secret",
                    "missing cred", "pending approval", "needs originator",
                    "originator review", "from-originator")
EXTERNAL_WORDS = ("stripe", "twilio", "third-party", "third party",
                  "external api", "cloudflare worker", "deployed resource",
                  "external service", "sendgrid")


# ── text helpers ──────────────────────────────────────────────────────────

def slug_to_title(s: str) -> str:
    """'build-a-real-test' -> 'Build a real test'."""
    s = re.sub(r"[-_]+", " ", s)
    s = re.sub(r" {2,}", " ", s).strip()
    return (s[0].upper() + s[1:]) if s else s


def extract_embedded_message(body: str) -> tuple[dict, str, str]:
    """(header, text before, text after) of the first ---...--- block in a
    followup body; ({}, body, "") when there is none."""
    m = EMBEDDED_FM_RE.search(body)
    if not m:
        return {}, body, ""
    return _parse_yaml_or_kvlines(m.group(1)), body[:m.start()], body[m.end():]


def strip_leading_subject(text: str, subj: str) -> str:
    """Drop the first non-empty line or heading if it repeats ``subj``."""
    if not subj:
        return text
    lines = text.lstrip("\n").split("\n")
    for i, line in enumerate(lines):
        s = line.strip()
        if not s:
            continue
        heading_text = re.sub(r"^#+\s*", "", s)
        if heading_text.lower() == subj.lower() or s.lower() == subj.lower():
            lines.pop(i)
        break
    return "\n".join(lines)


def state_of(p: Path) -> str:
    s = str(p)
    if "blocked-on-trigger" in s:
        return "blocked"
    if ".completed" in s:
        return "done"
    return "open"


def subject_from(body: str, stem: str) -> str:
    """Subject of a followup, from its body (frontmatter already removed).

    1. ``subject`` of the embedded message (auto-created followups);
    2. in an auto-created followup whose message has none, the message's own
       subject line or first heading, not the "Followup:" wrapper;
    3. the first ``# `` heading, without "Followup:" and leading timestamps;
    4. the file name without timestamps, as a sentence.
    """
    emb, _, _ = extract_embedded_message(body)
    if emb.get("subject"):
        return str(emb["subject"])
    if held := wrapped_title(body, stem):
        return held
    for line in body.splitlines():
        if line.startswith("# "):
            s = line[2:].strip()
            if s.lower().startswith("followup:"):
                s = s[9:].strip()
            s = TS_PREFIX_RE.sub("", s).strip("-_ ")
            s = TS_PREFIX_RE.sub("", s).strip("-_ ")
            if s:
                return slug_to_title(s)
    rest = TS_PREFIX_RE.sub("", stem).strip("-_ ")
    rest = TS_PREFIX_RE.sub("", rest).strip("-_ ")
    return slug_to_title(rest) if rest else stem


def reason_from(hdr: dict, body: str) -> str:
    """Blocked reason: what the originator must do, when the commitment has
    a ``## Human acceptance`` head with unchecked items (``reflect followup
    block --needs``, directive 1e87fb4f; at most 400 characters); else
    ``blocked_on``, else the first body line that is not a heading, a quote
    or a rule (at most 120 characters)."""
    from agent.cli.ops.followup import needs_items
    needs = needs_items(body)
    if needs:
        return ("Needs from you: " + "; ".join(needs))[:400]
    if hdr.get("blocked_on"):
        return str(hdr["blocked_on"])[:120]
    for line in body.splitlines():
        line = line.strip()
        if line and not line.startswith("#") and not line.startswith(">") and not line.startswith("---"):
            return line[:120]
    return ""


def waiting_from(hdr: dict, body: str) -> tuple[list[str], bool]:
    """(waiting-on entries, is_heuristic) (FR3).

    The stored value is read by waiting_on_entries in
    agent/cli/ops/followup.py, the reader the CLI uses. When it is not
    set, keywords in ``blocked_on`` and the first 600 characters of the
    body give a one-entry list.
    """
    from agent.cli.ops.followup import waiting_on_entries
    raw = hdr.get("waiting_on")
    if isinstance(raw, str):
        # The key: value fallback of split_frontmatter hands a stored
        # flow list over as text.
        rs = raw.strip()
        if rs.startswith("[") and rs.endswith("]"):
            try:
                parsed = yaml.safe_load(f"k: {rs}")
                if isinstance(parsed, dict) and isinstance(parsed.get("k"), list):
                    raw = parsed["k"]
            except yaml.YAMLError:
                pass
    explicit = waiting_on_entries(raw)
    if explicit:
        return explicit, False
    corpus = (str(hdr.get("blocked_on", "")) + " " + body[:600]).lower()
    if any(kw in corpus for kw in ORIGINATOR_WORDS):
        return ["originator"], True
    if any(kw in corpus for kw in EXTERNAL_WORDS):
        return ["external"], True
    return ["none"], True


def body_markdown(body: str, subj: str) -> tuple[str, bool]:
    """(Markdown for the reader, is_plain).

    The "Followup:" heading, the runtime's quoted notice and the embedded
    message's header are left out: the header card shows them. A plain
    followup (no embedded block) is returned whole but for the heading.
    """
    cleaned = FOLLOWUP_H1_RE.sub("", body, count=1)
    emb, before, after = extract_embedded_message(cleaned)
    if not emb and not after:
        return cleaned, True
    before = AUTOCREATED_BQ_RE.sub("", before)
    after = strip_leading_subject(after, str(emb.get("subject") or subj))
    return before.rstrip("\n") + "\n\n" + after, False


# ── listing (no file reads) ───────────────────────────────────────────────

_dir_cache: dict[str, tuple[int, list[str]]] = {}


def _names(d: Path) -> list[str] | None:
    """The .md files of one folder, cached until its mtime changes."""
    key = str(d)
    try:
        mtime = os.stat(key).st_mtime_ns
    except OSError:
        _dir_cache.pop(key, None)
        return None
    hit = _dir_cache.get(key)
    if hit and hit[0] == mtime:
        return hit[1]
    names = []
    try:
        with os.scandir(key) as it:
            for e in it:
                if e.name.endswith(".md") and e.is_file():
                    names.append(e.name)
    except OSError:
        return None
    names.sort()
    _dir_cache[key] = (mtime, names)
    return names


def _bases(track_dir: Path) -> list[tuple[Path, int | None]]:
    """The track folder, then each numbered .instances/<n>/, lowest first."""
    out: list[tuple[Path, int | None]] = [(track_dir, None)]
    inst_root = track_dir / ".instances"
    try:
        nums = sorted(int(e.name) for e in os.scandir(inst_root) if e.name.isdigit() and e.is_dir())
    except OSError:
        nums = []
    return out + [(inst_root / str(n), n) for n in nums]


def entries(track_dirs: dict[str, Path]) -> tuple[list[dict], list[str]]:
    """(entries, fingerprint parts). One entry per followup file:
    {track, instance, state, name, path, paused}. No file is opened."""
    out: list[dict] = []
    parts: list[str] = []
    for track, d in track_dirs.items():
        paused = (d / "manual.flag").exists() or (d / "disabled.flag").exists()
        parts.append(f"{track}:{int(paused)}")
        for base, n in _bases(d):
            for sub, state in SUBDIRS:
                folder = base / sub
                names = _names(folder)
                if names is None:
                    continue
                parts.append(f"{folder}:{_dir_cache[str(folder)][0]}")
                prefix = str(folder) + os.sep
                out += [{"track": track, "instance": n, "state": state, "name": name,
                         "path": prefix + name, "paused": paused} for name in names]
    return out, parts


# ── per-file rows (cached by mtime and size) ──────────────────────────────

_row_cache: dict[str, dict] = {}


def _stamp(path: str) -> tuple[int, int] | None:
    try:
        st = os.stat(path)
    except OSError:
        return None
    return st.st_mtime_ns, st.st_size


def _slot(path: str) -> dict | None:
    stamp = _stamp(path)
    if stamp is None:
        _row_cache.pop(path, None)
        return None
    slot = _row_cache.get(path)
    if slot is None or slot["stamp"] != stamp:
        slot = _row_cache[path] = {"stamp": stamp}
    return slot


def _read(path: str, limit: int | None = None) -> str:
    try:
        with open(path, "rb") as f:
            return (f.read(limit) if limit else f.read()).decode("utf-8", "replace")
    except OSError:
        return ""


_STAMP_RE = re.compile(r"^(\d{4})-(\d\d)-(\d\d)T(\d\d)-(\d\d)-(\d\d)Z$")
_CONSUMED_RE = re.compile(r"^consumed_at:[ \t]*(.*?)[ \t]*$", re.M)
_NEEDS_YAML_RE = re.compile(r"^(?:waiting_on|blocked_on)\b", re.M)


def _when(v: object) -> dt.datetime | None:
    """parse_when, with the runtime's own stamp format read directly."""
    if isinstance(v, str):
        m = _STAMP_RE.match(v)
        if m:
            try:
                return dt.datetime(*map(int, m.groups()), tzinfo=dt.timezone.utc)
            except ValueError:
                return None
    return parse_when(v)


def _light_header(text: str) -> tuple[dict, str] | None:
    """(the fields the list needs, body), or None when the head does not
    hold the whole frontmatter.

    Thousands of done followups are sorted by ``consumed_at`` alone, so a
    frontmatter block with no waiting_on or blocked_on line is not parsed
    as YAML: its consumed_at line is read as text, which is what the
    full parse hands parse_when for the runtime's stamps.
    """
    m = FM_RE.match(text)
    if not m:
        return None if text.startswith("---") else ({}, text)
    block = m.group(1)
    if _NEEDS_YAML_RE.search(block):
        return _parse_yaml_or_kvlines(block), text[m.end():]
    c = _CONSUMED_RE.search(block)
    return ({"consumed_at": c.group(1).strip("'\"")} if c else {}), text[m.end():]


def _light(path: str, name: str) -> dict:
    slot = _slot(path)
    if slot is None:
        return {"when": _when(name[:20]), "waiting_on": ["none"], "waiting_on_heuristic": True}
    if "light" not in slot:
        parsed = _light_header(_read(path, HEAD_BYTES))
        # The head is enough when it holds the whole frontmatter and 600
        # characters of body; otherwise read the file.
        if slot["stamp"][1] > HEAD_BYTES and (parsed is None or len(parsed[1]) < 700):
            parsed = _light_header(_read(path))
        hdr, body = parsed if parsed is not None else split_frontmatter(_read(path))
        wo, heuristic = waiting_from(hdr, body)
        slot["light"] = {"when": _when(hdr.get("consumed_at") or name[:20]),
                         "waiting_on": wo, "waiting_on_heuristic": heuristic}
    return slot["light"]


def _full(path: str, name: str, state: str) -> dict:
    slot = _slot(path)
    if slot is None:
        return {"subj": Path(name).stem, "reason": ""}
    if "full" not in slot:
        hdr, body = split_frontmatter(_read(path))
        slot["full"] = {"subj": subject_from(body, Path(name).stem),
                        "reason": reason_from(hdr, body) if state == "blocked" else ""}
    return slot["full"]


def light(entry: dict) -> dict:
    """The entry with ``when``, ``waiting_on`` and ``waiting_on_heuristic``."""
    return {**entry, **_light(entry["path"], entry["name"])}


def full(entry: dict) -> dict:
    """A light entry with ``subj`` and ``reason`` (blocked only)."""
    return {**entry, **_full(entry["path"], entry["name"], entry["state"])}


def sort_key(row: dict):
    """Oldest first; rows with no time first, then by track and name."""
    when = row.get("when")
    return (when.timestamp() if when else 0, row["track"], row["name"])


def prune(live: list[dict]) -> None:
    """Forget cached rows of files that are gone (moved between folders)."""
    if len(_row_cache) > 2 * len(live) + 64:
        keep = {e["path"] for e in live}
        for k in [k for k in _row_cache if k not in keep]:
            del _row_cache[k]


def rows(track_dirs: dict[str, Path]) -> list[dict]:
    """Every followup as the legacy page's row dict, oldest first."""
    found, _ = entries(track_dirs)
    prune(found)
    out = [full(light(e)) for e in found]
    for r in out:
        r["path"] = Path(r["path"])
    out.sort(key=sort_key)
    return out


def warm(track_dirs: dict[str, Path]) -> int:
    """Read every followup's light row into the cache; returns how many.

    The dashboard runs this once in a thread at startup, so the first
    Done or All list after a restart sorts thousands of rows from memory
    and does not pay for reading them while the box is busy.
    """
    found, _ = entries(track_dirs)
    for e in found:
        try:
            _light(e["path"], e["name"])
        except Exception:  # noqa: BLE001  (a bad file must not stop the warm-up)
            pass
    return len(found)


def file_parts(found: list[dict]) -> list[str]:
    """Fingerprint parts for the open and blocked files, which are edited
    in place (a checked box, a new waiting_on) without their folder
    changing."""
    out = []
    for e in found:
        if e["state"] != "done":
            stamp = _stamp(e["path"])
            out.append(f"{e['path']}:{stamp[0]}:{stamp[1]}" if stamp else f"{e['path']}:-")
    return out


# ── one followup (FR2) ────────────────────────────────────────────────────

def find(track_dir: Path, name: str) -> tuple[Path, int | None] | None:
    """(path, instance) of a followup by file name: the track's three
    folders, then the same three under each instance, lowest first."""
    if not NAME_RE.match(name) or not name.endswith(".md"):
        return None
    for base, n in _bases(track_dir):
        for sub, _state in SUBDIRS:
            p = base / sub / name
            if p.is_file():
                return p, n
    return None


def for_message(track: str, track_dir: Path, message_name: str) -> tuple[list[dict], list[str]]:
    """(commitments, fingerprint parts) for one consumed message: the track's
    followups named ``<time>-<message stem>.md``, the name a wake gives the one
    it writes when it reads the message (agent/lib/inbox_followup.py). No file
    is opened."""
    stem = message_name[:-3] if message_name.endswith(".md") else message_name
    made = re.compile(r"\d{4}-\d\d-\d\dT\d\d-\d\d-\d\dZ-" + re.escape(stem) + r"\.md")
    found, parts = entries({track: track_dir})
    return [e for e in found if made.fullmatch(e["name"])], parts


def subject(p: Path) -> str:
    """Subject of a followup file (see subject_from)."""
    text = _read(str(p))
    if not text and not p.is_file():
        return p.stem
    _, body = split_frontmatter(text)
    return subject_from(body, p.stem)


def read_followup(p: Path) -> dict:
    """What the reader shows: state, subject, the embedded message's
    header, the consumed time, and the Markdown left for the body."""
    outer, body = split_frontmatter(SCRY_RE.sub("", p.read_text(errors="replace")))
    body = SCRY_RE.sub("", body)
    subj = subject_from(body, p.stem)
    emb, _, _ = extract_embedded_message(body)
    md, plain = body_markdown(body, subj)
    return {"state": state_of(p), "subj": subj, "outer": outer, "embedded": emb,
            "sent": parse_when(emb.get("at")),
            "consumed": parse_when(outer.get("consumed_at") or p.name[:20]),
            "auto_created": outer.get("provenance") == "auto-created",
            "markdown": md, "plain": plain}


def iso(d: dt.datetime | None) -> str | None:
    return d.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") if d else None
