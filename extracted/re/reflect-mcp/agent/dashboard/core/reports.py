# @scry.entry
# id: code.dashboard-core-reports~97cd359f
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:dashboard", "dashboard", "topic:reports", "reports",
#        "topic:react-migration", "react-migration", "topic:read-model",
#        "read-model", "scope:reflect-mcp", "reflect-mcp"]
# summary: >
#   The dashboard's reports read model, moved out of app.py for React
#   migration unit P1 (spec.reflect-dashboard-reports~8d1163e3 FR1, FR2).
#   all_reports(root) lists every .md file in agent/reports/ and each
#   track's reports/ folder (reflection and linked projects), deduplicated
#   by resolved path, newest file name first, each folder cached by mtime.
#   report_title / display_title build the title from the file name;
#   report_time parses the name's timestamp; find_report resolves /r/{name}
#   (first match, must stay inside the root); split_report strips the scry
#   marker and splits YAML frontmatter; wake_href finds the wake folder
#   named like the report's timestamp; track_names lists the filter's
#   tracks; fingerprint is the cheap ETag input; scry_id reads a file's
#   @scry.entry id (cached by mtime and size) and message_id a message's
#   id: field, for the copy-ID buttons. Used by the legacy /reports
#   and /r pages in app.py and by GET /api/v1/reports. Also: reports list,
#   report scanning, report title from file name, report directory cache,
#   all_reports, find_report, split_frontmatter, report reader data,
#   report scry id, message uuid.
# rationale: >
#   One reports read model serves both UIs while they coexist, so the
#   React page and the legacy page list the same files with the same titles.
# applies: >
#   changing which folders the reports list reads, changing report titles,
#   adding a field to the reports API, debugging a report missing from /reports
# seeded_questions:
#   - "Where does the dashboard find reports?"
#   - "How is a report's title made from its file name?"
#   - "all_reports core read model"
#   - "Why does /r/{name} open the wrong report?"
# @scry.entry.end
# @scry.bind p1 spec.reflect-dashboard-reports~8d1163e3#FR1,FR2
"""Reports read model (spec.reflect-dashboard-reports FR1, FR2)."""
from __future__ import annotations

import datetime as dt
import re
from pathlib import Path

import yaml

from agent.lib import wake_id as _wid

NAME_RE = re.compile(r"^[\w.~-]+$")
TS_RE = re.compile(r"^(\d{4}-\d\d-\d\dT\d\d-\d\d-\d\dZ)")
FM_RE = re.compile(r"^---[ \t]*\n(.*?)\n---[ \t]*(?:\n|$)", re.S)
SCRY_RE = re.compile(r"<!-- @scry\.entry.*?@scry\.entry\.end -->\s*", re.S)
HEADER_SKIP = {"subject", "from", "to", "at", "kind"}

# directory -> (mtime, entries); entries are dicts {path, track, is_wake, name}
_dir_cache: dict[Path, tuple[float, list]] = {}


def scan_report_dir(d: Path, track: str) -> list:
    """Report entries of one reports/ folder, cached until its mtime changes."""
    try:
        mtime = d.stat().st_mtime
    except OSError:
        return []
    hit = _dir_cache.get(d)
    if hit and hit[0] == mtime:
        return hit[1]
    entries = []
    try:
        for p in d.iterdir():
            if p.is_file() and p.suffix == ".md" and not p.name.startswith("."):
                entries.append({"path": p, "track": track,
                                "is_wake": "-wake-" in p.name, "name": p.name})
    except OSError:
        pass
    entries.sort(key=lambda x: x["name"], reverse=True)
    _dir_cache[d] = (mtime, entries)
    return entries


def _tracks_roots(root: Path) -> list[Path]:
    roots = [root / "agent" / "runtime" / "tracks"]
    projects = root / "agent" / "projects"
    if projects.is_dir():
        roots += [p / "agent" / "runtime" / "tracks" for p in sorted(projects.iterdir())]
    return [r for r in roots if r.is_dir()]


def report_dirs(root: Path) -> list[tuple[Path, str]]:
    """(folder, track) for agent/reports/ and every track's reports/ folder."""
    out = [(root / "agent" / "reports", "")]
    for tracks_root in _tracks_roots(root):
        for d in sorted(tracks_root.iterdir()):
            if (d.is_dir() and not d.is_symlink() and not d.name.startswith(".")
                    and (d / "reports").is_dir()):
                out.append((d / "reports", d.name))
    return out


_all_cache: dict[Path, tuple[tuple, list]] = {}


def all_reports(root: Path) -> list:
    """Every report entry, newest file name first, each file once.

    A file reached through two folders (a linked project) counts once.
    Folders are resolved once each, not every file, and the merged list
    is reused until a folder's mtime changes: with ~20k reports the
    per-file resolve() made every call take over a second.
    """
    dirs = report_dirs(root)
    key = tuple(fingerprint_of(dirs))
    hit = _all_cache.get(root)
    if hit and hit[0] == key:
        return hit[1]
    seen: set[Path] = set()
    result: list = []
    for d, track in dirs:
        try:
            real = d.resolve()
        except OSError:
            continue
        for entry in scan_report_dir(d, track):
            rp = real / entry["name"]
            if rp not in seen:
                seen.add(rp)
                result.append(entry)
    result.sort(key=lambda x: x["name"], reverse=True)
    _all_cache[root] = (key, result)
    return result


def fingerprint_of(dirs: list[tuple[Path, str]]) -> list[str]:
    out = []
    for d, track in dirs:
        try:
            out.append(f"{track}:{d}:{d.stat().st_mtime_ns}")
        except OSError:
            out.append(f"{track}:{d}:-")
    return out


def fingerprint(root: Path) -> list[str]:
    """Cheap ETag input: the mtime of every reports folder."""
    return fingerprint_of(report_dirs(root))


def track_names(root: Path) -> list[str]:
    """Track names for the filter (every track folder but originator)."""
    names: set[str] = set()
    for r in _tracks_roots(root):
        for d in r.iterdir():
            if d.is_dir() and not d.is_symlink() and d.name != "originator":
                names.add(d.name)
    return sorted(names)


_INSTANCE_RE = re.compile(r"^n\d{1,2}-")
_VERSION_RE = re.compile(r"-(\d{1,3})-(\d{1,3})-(\d{1,4})$")


def report_title(p: Path, track: str = "") -> str:
    """Filename slug after -wake-, minus the track name and an instance tag
    such as "n3", with a trailing version "0-10-496" shown as "v0.10.496".
    Report H1s are too inconsistent ("Heartbeat — <date>", "<track> —
    no-signal wake") to use."""
    slug = p.stem.split("-wake-", 1)[-1]
    if track and slug.startswith(track + "-") and len(slug) > len(track) + 1:
        slug = slug[len(track) + 1:]
    # An instance tag ("n3-") names which instance wrote it, not the work.
    m = _INSTANCE_RE.match(slug)
    if m and len(slug) > m.end():
        slug = slug[m.end():]
    # A released version at the end ("-0-10-496") reads as "v0.10.496".
    version = ""
    m = _VERSION_RE.search(slug)
    if m and m.start() > 0:
        version = "v" + ".".join(m.groups())
        slug = slug[:m.start()]
    t = " ".join([slug.replace("-", " ").strip(), version]).strip()
    return t[:1].upper() + t[1:]


def display_title(p: Path, track: str = "") -> str:
    """Display title for a report file (wake or non-wake)."""
    stem = p.stem
    if "-wake-" in stem:
        return report_title(p, track)
    if len(stem) > 21 and stem[10:11] == "T" and stem[20:21] == "-":
        slug = stem[21:]
    elif len(stem) > 11 and stem[4:5] == "-" and stem[7:8] == "-":
        slug = re.sub(r"^\d{4}-\d\d-\d\d-", "", stem)
    else:
        slug = stem
    t = slug.replace("-", " ").strip()
    return (t[:1].upper() + t[1:]) if t else stem


def report_time(name: str) -> dt.datetime | None:
    """The UTC time in a file name's timestamp prefix, if it has one."""
    m = TS_RE.match(name)
    if not m:
        return None
    try:
        return dt.datetime.strptime(m.group(1), "%Y-%m-%dT%H-%M-%SZ").replace(tzinfo=dt.timezone.utc)
    except ValueError:
        return None


def wake_href(root: Path, entry: dict) -> str | None:
    """/w/<track>/<wake> when a wake folder is named like the report's timestamp."""
    track = entry.get("track") or ""
    m = TS_RE.match(entry["name"])
    if not track or not m or not NAME_RE.match(track) or not _wid.is_wake_id(m.group(1)):
        return None
    roots = [root / "agent" / "runtime" / "wakes"]
    projects = root / "agent" / "projects"
    if projects.is_dir():
        roots += [p / "agent" / "runtime" / "wakes" for p in sorted(projects.iterdir())]
    for r in roots:
        if (r / track / m.group(1) / "transcript.jsonl").is_file():
            return f"/w/{track}/{m.group(1)}"
    return None


def find_report(root: Path, name: str, entries: list | None = None) -> Path | None:
    """The first listed report with this file name, inside the root (FR2)."""
    if not NAME_RE.match(name) or not name.endswith(".md"):
        return None
    resolved_root = root.resolve()
    for entry in entries if entries is not None else all_reports(root):
        if entry["name"] != name:
            continue
        try:
            rp = entry["path"].resolve()
            if rp.is_file() and rp.is_relative_to(resolved_root) and rp.suffix == ".md":
                return rp
        except (OSError, ValueError):
            pass
    return None


# libyaml's loader when the wheel has it: the same result, about seven
# times faster, which matters when a list parses thousands of headers.
_YAML_LOADER = getattr(yaml, "CSafeLoader", yaml.SafeLoader)


def _parse_yaml_or_kvlines(raw: str) -> dict:
    try:
        hdr = yaml.load(raw, Loader=_YAML_LOADER)  # noqa: S506 (a safe loader)
        if isinstance(hdr, dict):
            return hdr
    except yaml.YAMLError:
        pass
    hdr = {}
    for line in raw.splitlines():
        if ":" in line and not line.startswith((" ", "\t", "-")):
            k, v = line.split(":", 1)
            hdr[k.strip()] = v.strip().strip("'\"")
    return hdr


def split_frontmatter(text: str) -> tuple[dict, str]:
    """(header, body). Falls back to key: value lines when YAML is strict."""
    m = FM_RE.match(text)
    if not m:
        return {}, text
    return _parse_yaml_or_kvlines(m.group(1)), text[m.end():]


def split_report(text: str) -> tuple[dict, str]:
    """(header, body) with the scry marker removed from both places it sits."""
    hdr, body = split_frontmatter(SCRY_RE.sub("", text))
    return hdr, SCRY_RE.sub("", body)


_MARKER_ID_RE = re.compile(r"(?m)^[ \t#*/]*id:[ \t]*['\"]?([\w.\-]+~[0-9a-f]{8})\b")
# path -> ((mtime_ns, size), scry id or None)
_id_cache: dict[str, tuple[tuple[int, int], str | None]] = {}


def scry_id(p: Path) -> str | None:
    """The `id:` of the file's first @scry.entry marker (for example
    ``report.x~2a752fd9``), read from its first 8 KB and kept until the
    file changes. None when the file is gone or carries no marker."""
    key = str(p)
    try:
        st = p.stat()
    except OSError:
        _id_cache.pop(key, None)
        return None
    stamp = (st.st_mtime_ns, st.st_size)
    hit = _id_cache.get(key)
    if hit and hit[0] == stamp:
        return hit[1]
    try:
        with p.open("r", errors="replace") as fh:
            head = fh.read(8192)
    except OSError:
        return None
    found = None
    start = head.find("@scry.entry")
    if start >= 0:
        end = head.find("@scry.entry.end", start + 11)
        m = _MARKER_ID_RE.search(head, start, end if end >= 0 else len(head))
        found = m.group(1) if m else None
    _id_cache[key] = (stamp, found)
    return found


def message_id(hdr: dict) -> str | None:
    """A message's `id:` front-matter field (a UUID), or None."""
    v = hdr.get("id")
    s = str(v).strip() if v not in (None, "") else ""
    return s or None


def parse_when(v: object) -> dt.datetime | None:
    if isinstance(v, dt.datetime):
        return v if v.tzinfo else v.replace(tzinfo=dt.timezone.utc)
    s = str(v or "").strip()
    for fmt in ("%Y-%m-%dT%H-%M-%SZ", "%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%dT%H:%M:%S%z"):
        try:
            d = dt.datetime.strptime(s, fmt)
            return d if d.tzinfo else d.replace(tzinfo=dt.timezone.utc)
        except ValueError:
            continue
    return None
