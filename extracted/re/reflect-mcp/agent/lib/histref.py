# @scry.entry
# id: code.histref~88fe9cf3
# kind: code
# status: active
# weight: 0.7
# tags: ["scope:dashboard", "dashboard", "topic:histref", "histref",
#        "topic:code-split", "code-split", "topic:markdown", "markdown"]
# summary: >
#   Recognises a reference into the history of an instance (a wake,
#   track, question, instance commit, scry id, or a path under
#   agent/runtime/tracks or agent/reports) and says whether this install
#   has the thing. The dashboard's Markdown enrichment (doc_routes.py)
#   draws each as a pill: linked when the install has it, muted with a
#   tooltip when it does not, never a broken link. A qualified
#   wake:<install-id>/<wake id> (wake_ref.py, unit CS16) is linked when
#   the install is this instance's. Unit CS13 of the code and instance
#   split. Also: historical reference, orphaned reference,
#   history pill, dr-hist, wake:, track:, question:, commit:, wake id
#   shaped string, standalone checkout, split design 3.4.5, CS16.
# rationale: >
#   Docs that move to the code repo keep wake ids, track names and report
#   paths that a plain clone cannot resolve; without this they read as
#   broken links.
# applies: >
#   adding a form of historical reference, drawing a wake id qualified
#   with an install id, changing when a reference pill is linked or muted,
#   debugging a "history:" pill in the dashboard
# seeded_questions:
#   - "Why does a reference show as history: in the dashboard?"
#   - "How are wake:, track:, question: and commit: references recognised?"
#   - "historical reference pill muted linked"
# depends_on: ["design.reflect-code-instance-split~f307097c"]
# @scry.entry.end
"""References into an instance's history (split design 3.4.5).

``TOKEN_RE`` finds them in text, ``parse`` reads one that is a whole
string, and ``Resolver.look`` says whether this install has the thing.
No HTML is made here: doc_routes.py draws the pills.

A qualified ``wake:<install-id>/<wake id>`` (agent/lib/wake_ref.py) is
looked up when the install is this instance's and is history otherwise.
"""
from __future__ import annotations

import logging
import os
import re
import subprocess
import time
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from agent.lib import wake_ref

log = logging.getLogger(__name__)

TOOLTIP = ("A reference into the history of the instance that wrote this "
           "doc. That history is not in this install.")

_TS = r"\d{4}-\d\d-\d\dT\d\d-\d\d-\d\dZ"
# The current wake id form, the only one distinctive enough to find bare.
_WAKE = _TS + r"_[A-Za-z0-9_.-]+?_n\d{3}(?![A-Za-z0-9_])"
# A wake: prefix also takes the legacy forms.
_ANY_WAKE = rf"(?:{_WAKE}|{_TS}(?:-n\d+)?(?![A-Za-z0-9_-]))"

# Kinds whose scry id is drawn muted when this install has no such doc.
# An unknown prefix is left as text: it may not be a scry id at all.
DOC_KINDS = frozenset({
    "audit", "code", "deliverable", "design", "goal", "internal", "lesson",
    "milestone", "pattern", "report", "research", "spec", "task", "wake",
})

_PATH_CHAR = r"[^\s<>\"'`()\[\]|,;:#?&]"
# A path into the instance's runtime tracks or its reports.
_PATH = (r"(?:/mnt/ext/reflection/|/)?(?:agent/projects/[\w.-]+/)?"
         r"agent/(?:runtime/tracks|reports)/(?:&amp;|" + _PATH_CHAR + ")+")
_SCRY = r"[a-z]+\.[a-z0-9][a-z0-9-]*~[0-9a-f]{6,12}(?:\.md)?(?![\w~])"

TOKEN_RE = re.compile(
    rf"(?<![\w:/.~-])(?:wake:(?P<wake>(?:{wake_ref.INSTALL_PATTERN}/)?{_ANY_WAKE})"
    r"|track:(?P<track>[a-z0-9][a-z0-9_-]*)(?![\w/-])"
    r"|question:(?P<question>\d{1,7})(?![\w-])"
    r"|commit:(?P<commit>[0-9a-f]{7,40})(?![\w-]))"
    rf"|(?<![\w./~-])(?P<path>{_PATH})"
    rf"|(?<![\w/:.~-])(?P<barewake>{_WAKE})"
    rf"|(?<![\w.~-])(?P<scry>{_SCRY})"
)

# A path written as an example names no file.
_PLACEHOLDER_RE = re.compile(r"[<>*?{}\[\]$\u2026]|(?:^|/)\.\.\.(?:/|$)")


@dataclass(frozen=True)
class Ref:
    kind: str   # wake, track, question, commit, path or scry
    value: str  # wake id, track, number, hash, root-relative path or id


@dataclass(frozen=True)
class Found:
    """What this install has. ``href`` is None when it has no page for it."""
    href: str | None
    note: str = ""      # tooltip of a thing with no page
    path: str = ""      # where a path reference was found, root-relative


def from_match(m: re.Match) -> tuple[Ref, int] | None:
    """The reference a ``TOKEN_RE`` match names and where it ends.

    None for a path that is an example or names only a top folder.
    """
    kind = m.lastgroup
    value = m.group(kind)
    end = m.end()
    if kind == "barewake":
        return Ref("wake", value), end
    if kind == "scry":
        return Ref("scry", value.removesuffix(".md")), end
    if kind != "path":
        return Ref(kind, value), end
    # Sentence punctuation after a path is not part of it.
    trimmed = value.rstrip(".!*")
    end -= len(value) - len(trimmed)
    if m.string.startswith(("&lt;", "["), end):
        return None
    rel = normalize_path(trimmed.replace("&amp;", "&"))
    return (Ref("path", rel), end) if rel else None


def normalize_path(path: str) -> str | None:
    """A history path made root-relative, or None when it is not one."""
    s = path.strip()
    for prefix in ("/mnt/ext/reflection/", "/"):
        if s.startswith(prefix):
            s = s[len(prefix):]
            break
    s = s.rstrip("/")
    if not re.match(r"(?:agent/projects/[\w.-]+/)?agent/(?:runtime/tracks|reports)/.", s):
        return None
    if ".." in s.split("/") or _PLACEHOLDER_RE.search(s):
        return None
    return s


def parse(text: str) -> Ref | None:
    """The reference that is the whole of *text*, or None."""
    s = text.strip()
    m = TOKEN_RE.match(s)
    if not m:
        return None
    got = from_match(m)
    if got is None or s[got[1]:] not in ("", "/"):
        return None
    return got[0]


def label(ref: Ref) -> str:
    """The words of a pill: "wake 2026-12-24T01-29-19Z architect n000"."""
    if ref.kind == "wake":
        install, slash, wake = ref.value.rpartition("/")
        parts = wake[21:].rsplit("_", 1)
        if wake[20:21] == "_" and len(parts) == 2:
            wake = f"{wake[:20]} {parts[0]} {parts[1]}"
        return f"wake {install} {wake}" if slash else f"wake {wake}"
    if ref.kind in ("track", "question", "commit"):
        return f"{ref.kind} {ref.value}"
    return ref.value


@lru_cache(maxsize=512)
def _commit_subject(root: str, sha: str) -> str:
    """The subject of a commit of the repo at *root*; raises when it has none,
    so a commit made later is asked about again."""
    got = subprocess.run(
        ["git", "-C", root, "log", "-1", "--format=%s", f"{sha}^{{commit}}", "--"],
        capture_output=True, text=True, timeout=2, check=False)
    if got.returncode != 0:
        raise LookupError(sha)
    return got.stdout.strip()


# Where a doc written in the last hour is looked for before its id is
# called missing: the scry index runs behind a fresh file.
_FRESH_DIRS = (
    "agent/design", "agent/specs", "agent/lessons", "agent/patterns",
    "agent/docs", "agent/research", "agent/reports",
    "agent/runtime/tracks/*/reports",
    "agent/runtime/tracks/*/.instances/*/reports",
)
_FRESH_S = 3600.0
_FRESH_AGAIN_S = 30.0
_fresh: dict[str, tuple[float, frozenset[str]]] = {}


def fresh_ids(root: Path) -> frozenset[str]:
    """Marker ids of the docs written in the last hour, read at most every
    half minute."""
    from agent.dashboard import scry_search  # noqa: PLC0415
    key, now = str(root), time.monotonic()
    had = _fresh.get(key)
    if had and now - had[0] < _FRESH_AGAIN_S:
        return had[1]
    since = time.time() - _FRESH_S
    ids: set[str] = set()
    for pattern in _FRESH_DIRS:
        for top in Path(root).glob(pattern):
            for folder, _, names in os.walk(top):
                for name in names:
                    path = os.path.join(folder, name)
                    try:
                        if os.stat(path).st_mtime < since:
                            continue
                        with open(path, "rb") as fh:
                            head = fh.read(scry_search.HEAD_BYTES)
                    except OSError:
                        continue
                    found = scry_search.header_id(head.decode("utf-8", "replace"))
                    if found:
                        ids.add(found)
    _fresh[key] = (now, frozenset(ids))
    return _fresh[key][1]


# A wake log renders hundreds of blocks, each with its own Resolver: what
# was looked up is kept this long.
_KEEP_S = 10.0
_KEEP_MAX = 4096
_kept: dict[tuple, tuple[float, object]] = {}


def _keep(key: tuple, make):
    had = _kept.get(key)
    now = time.monotonic()
    if had and now - had[0] < _KEEP_S:
        return had[1]
    value = make()
    if len(_kept) >= _KEEP_MAX:
        _kept.clear()
    _kept[key] = (now, value)
    return value


class Resolver:
    """Looks references up in one install."""

    def __init__(self, root: Path):
        self.root = Path(root)

    def look(self, ref: Ref) -> Found | None:
        """None when this install does not have the thing. Never raises.

        A scry id is not looked up here: the caller owns the scry index.
        """
        return _keep((str(self.root), ref), lambda: self._ask(ref))

    def _ask(self, ref: Ref) -> Found | None:
        try:
            return getattr(self, "_" + ref.kind)(ref.value)
        except LookupError:
            return None
        except Exception:  # noqa: BLE001 - a pill must not break a page
            log.exception("history reference lookup failed: %s", ref)
            return None

    def _track_dirs(self) -> dict[str, Path]:
        from agent.dashboard.core import tracks  # noqa: PLC0415
        return _keep((str(self.root), "tracks"), lambda: tracks.track_dirs(self.root))

    def _track(self, name: str) -> Found | None:
        return Found(f"/t/{name}") if name in self._track_dirs() else None

    def _wake(self, value: str) -> Found | None:
        from agent.dashboard.core import tracks  # noqa: PLC0415
        from agent.lib import wake_id  # noqa: PLC0415
        ref = wake_ref.parse(value)
        if ref is None or not wake_ref.is_mine(ref, self.root):
            return None
        wake = ref.wake
        parsed = wake_id.parse(wake)
        roots = tracks.wake_roots(self.root)
        # A legacy id names no track: try each one that has wake records.
        names = [parsed.track] if parsed.track else sorted(
            {d.name for r in roots for d in r.iterdir() if d.is_dir()})
        for name in names:
            if tracks.wake_path(roots, name, wake):
                return Found(f"/w/{name}/{wake}")
        return None

    def _question(self, number: str) -> Found | None:
        from agent.lib import questions  # noqa: PLC0415
        # An install with no registry is not asked: reading one creates files.
        if not questions.log_path(self.root).is_file():
            return None
        got = questions.show(n=int(number), root=self.root)
        return Found(f"/questions/{int(number)}") if got.get("found") else None

    def _commit(self, sha: str) -> Found:
        subject = _commit_subject(str(self.root), sha)
        # The dashboard has no commit page, so there is nothing to link.
        return Found(None, note=f"A commit of this install: {subject}")

    def _path(self, rel: str) -> Found | None:
        if (self.root / rel).exists():
            return Found(f"/fs/{rel}", path=rel)
        moved = self._moved(rel)
        return Found(f"/fs/{moved}", path=moved) if moved else None

    def _moved(self, rel: str) -> str | None:
        """Where a message, followup or report that has since moved is now."""
        parts = rel.split("/")
        name = parts[-1]
        if not name.endswith(".md"):
            return None
        if "reports" in parts[1:-1]:
            patterns = [f"agent/reports/{name}",
                        f"agent/runtime/tracks/*/reports/{name}",
                        f"agent/runtime/tracks/*/.instances/*/reports/{name}"]
        else:
            box = next((p for p in ("inbox", "followup") if p in parts), None)
            if box is None or "tracks" not in parts:
                return None
            at = parts.index("tracks")
            track = "/".join(parts[:at + 2])
            done = ".consumed" if box == "inbox" else ".completed"
            subs = [box, f"{box}/{done}"]
            if box == "followup":
                subs.append("followup/blocked-on-trigger")
            patterns = [f"{track}/{home}{sub}/{name}"
                        for home in ("", ".instances/*/") for sub in subs]
        for pattern in patterns:
            if "*" in pattern:
                # The name is matched as written, not as a glob.
                head = pattern[:-len(name)]
                for folder in self.root.glob(head.rstrip("/")):
                    if (folder / name).is_file():
                        return str((folder / name).relative_to(self.root))
            elif (self.root / pattern).is_file():
                return pattern
        return None
