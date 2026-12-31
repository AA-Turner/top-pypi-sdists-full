"""`.probeignore`: paths the researcher does not want Probe to capture.

Gitignore syntax (via ``pathspec``) from three sources, combined: the ONE ``.probeignore`` at the
git toplevel (or the working directory outside a repo; a subfolder's is not read) or the file
``PROBE_IGNORE_FILE`` names; ``PROBE_IGNORE`` (one pattern per line or comma-separated; a pattern
holding a comma belongs in the file); and ``probe.init(ignore=[...])``. ``probe exec`` exports
``PROBE_IGNORE_FILE`` and its ``ignore=`` (``PROBE_IGNORE_EXPORTED``) so its child follows the parent's
rules after a ``cd``. A child's own ``ignore=`` reaches the launcher's read and output captures
(``inputs.hand_to_launcher``, ``outputs.share_ignore``) but not the code snapshot, taken before the
child started: the child warns, and code-capture patterns belong in ``.probeignore``/``PROBE_IGNORE``.

Where a pattern applies: inside the root every pattern is matched as git reads a ``.gitignore``. A
path OUTSIDE it is matched relative to the capture's own root (all ``PROBE_IGNORE``/``ignore=``
patterns and the file's UNANCHORED ones; anchored file patterns cannot apply, output capture says
so once), or, for a read with no capture root, by unanchored patterns against the whole path.
A READ is matched as opened and as resolved (``open()`` follows symlinks), but only for links at the
root's top level or named by a glob-free pattern; code and output capture never follow links. A file
under an excluded folder stays excluded whatever a later ``!`` says, as in git. Matching is
case-sensitive on every OS.

**It only excludes** (code, output and read capture); a ``!pattern`` can undo an earlier
``.probeignore`` line but never a safety stop (credential folder or name, content holding a
credential), decided separately and first. Explicit ``log_artifact`` and ``include=`` are not filtered.

**Bounded**: matching runs in ``probe.init()`` and on every ``open()``, and gitignore wildcards
backtrack (``*a*a*a*a*a*a*a*a*b`` took 51 s on a 60-character name). Patterns over ``MAX_STARS`` ``*``,
``MAX_DOUBLE_STARS`` ``**`` or ``MAX_PATTERN_CHARS``, lines past ``MAX_PATTERNS`` and bytes past
``MAX_FILE_BYTES`` are skipped with a warning. Only a regular file is read (a FIFO would block
``probe.init()``); an unreadable one is named; UTF-16 (PowerShell ``>``) is decoded. A read costs two or three
calls the first time (more under a link to a missing folder) and usually none after: folders and settled
answers are cached (D7, 4963f06c).

**Opt-in, no default patterns (D22)**: with no file, variable or argument :func:`load` returns ``None``
and ``pathspec`` is never imported.

Same text, unabridged: DESIGN.md in this folder.
"""

from __future__ import annotations

import codecs
import errno
import os
import stat
import subprocess
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any

from probe.generated.units import BYTES_PER_KIB

#: The file's name, at the git toplevel (or the working directory).
IGNORE_FILE = ".probeignore"
#: Extra patterns, one per line or comma-separated.
ENV_PATTERNS = "PROBE_IGNORE"
#: Absolute path of the file to read instead of searching; `probe exec` exports it for its child.
ENV_FILE = "PROBE_IGNORE_FILE"
#: The launcher's ``ignore=`` patterns, exported by `probe exec` one per line (`join_lines`) so a comma
#: survives (``PROBE_IGNORE`` would split it). Not for hand use.
ENV_EXPORTED = "PROBE_IGNORE_EXPORTED"
#: The reason recorded for a path a pattern excluded.
REASON = "probeignore"

#: Bounds (see the module docstring, "Bounded").
MAX_FILE_BYTES = 64 * BYTES_PER_KIB
MAX_PATTERNS = 1_000
MAX_PATTERN_CHARS = 1_024
MAX_STARS = 3
MAX_DOUBLE_STARS = 2
#: Verdicts cached per folder (the read hook asks per open); cleared when full.
_CACHE_MAX = 8_192
#: Resolved folders and whole answers cached (`_real_dir`, `IgnoreRules.ignored`); cleared when full.
_ANSWERS_MAX = 65_536
#: Link hops followed by hand before handing the path to ``realpath`` (Linux stops at 40, ELOOP).
_MAX_LINK_HOPS = 40
#: Root top-level entries scanned for excluded symlinks, and link targets kept (`IgnoreRules._link_targets`).
MAX_LINK_SCAN = 10_000
MAX_LINK_TARGETS = 64


def _toplevel(cwd: str) -> str | None:
    """The git toplevel of ``cwd``, or None (no repo, no git, any failure). Read-only (optional locks off)."""
    try:
        proc = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            cwd=cwd,
            env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"},
            capture_output=True,
            text=True,
            timeout=10,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    top = proc.stdout.strip()
    return top if proc.returncode == 0 and top else None


#: Resolved folders (`_real_dir`), keyed by folder as written; cleared when full.
_REAL_DIRS: dict[str, str] = {}


def _real_dir(directory: str) -> str:
    """``realpath`` of a directory, cached (see `_resolve_dir`)."""
    return _resolve_dir(directory)[0]


def _resolve_dir(directory: str) -> tuple[str, bool]:
    """``realpath`` of a directory, and whether every step to it was found (only then is it cached, and only then
    can an answer about a file in it be kept). A miss walks up to the nearest cached folder, then back down with one
    ``lstat`` per new folder and one ``readlink`` per link, whose target is walked the same way from cached folders
    but adds none of its own (NFS: 11,449 shard folders cost ~12 ``lstat`` per open before, 4963f06c). A missing
    step may appear later as a link, so nothing at or below it is cached; a folder under a link to a missing folder
    costs ~3 calls each time."""
    real = _REAL_DIRS.get(directory)
    if real is not None:
        return real, True
    if os.name == "nt" or not os.path.isabs(directory) or os.path.normpath(directory) != directory:
        # Windows (junctions), `..`, relative (depends on the cwd, never cached): plain realpath.
        real, error = _resolve_strictly(directory)
        if error is None and os.path.isabs(directory):
            _remember_dir(directory, real)
        return real, error is None
    head, real, names = _start_walk(directory)
    links: list[tuple[str, list[str]]] = []  # each link being followed (as written), and the names after it
    hops = 0
    while True:
        for depth, name in enumerate(names):
            head, real = os.path.join(head, name), os.path.join(real, name)
            try:
                target = os.readlink(real) if stat.S_ISLNK(os.lstat(real).st_mode) else None
            except OSError as exc:
                if exc.errno not in (errno.ENOENT, errno.ENOTDIR):  # EIO, ESTALE, EACCES: as realpath decides
                    return os.path.realpath(directory), False
                return os.path.join(real, *_get_names_after(names, depth, links)), False  # not there: nor below it
            except ValueError:  # a NUL in the path
                return os.path.join(real, *_get_names_after(names, depth, links)), False
            if target is None:
                if not links:  # a folder on a link's target path is cached only when read itself
                    _remember_dir(head, real)
                continue
            hops += 1
            if hops > _MAX_LINK_HOPS:  # a loop or a long chain: as realpath decides (ELOOP)
                return os.path.realpath(directory), False
            target = _get_target_path(real, target)
            if os.pardir not in target.split(os.sep):
                links.append((head, names[depth + 1 :]))
                head, real, names = _start_walk(os.path.normpath(target))
                break
            # `missing/../x` lands elsewhere once `missing` appears as a link: every step must exist.
            real, error = _resolve_strictly(real)
            if error is not None:
                if error not in (errno.ENOENT, errno.ENOTDIR):
                    return os.path.realpath(directory), False
                return os.path.join(real, *_get_names_after(names, depth, links)), False
            if not links:
                _remember_dir(head, real)
        else:  # every name walked (also after a pop): this target is resolved
            if not links:
                return real, True
            head, names = links.pop()  # the link's target is resolved: so is the link
            if not links:
                _remember_dir(head, real)


def _start_walk(directory: str) -> tuple[str, str, list[str]]:
    """The nearest cached folder at or above ``directory`` (clean, absolute), its real path, and the names below it."""
    names: list[str] = []
    head = directory
    while (real := _REAL_DIRS.get(head)) is None:
        parent, name = os.path.split(head)
        if not name:  # the filesystem root (`//` resolves to `/`)
            real = os.path.realpath(head)
            break
        names.append(name)
        head = parent
    names.reverse()
    return head, real, names


def _get_names_after(names: list[str], depth: int, links: list[tuple[str, list[str]]]) -> list[str]:
    """The names still to walk past ``names[depth]``, the links' own included (innermost first)."""
    return [*names[depth + 1 :], *(name for _, after in reversed(links) for name in after)]


def _resolve_strictly(path: str) -> tuple[str, int | None]:
    """``realpath``, and the error number of the first step that failed (None: every step exists). A final check
    on the end alone misses ``missing/../x``, which resolves elsewhere once ``missing`` appears as a link."""
    try:
        return os.path.realpath(path, strict=True), None
    except OSError as exc:
        return os.path.realpath(path), exc.errno or errno.ENOENT
    except ValueError:  # a NUL in the path: both raise it; never there
        return path, errno.ENOENT


def _remember_dir(directory: str, real: str) -> None:
    if len(_REAL_DIRS) >= _ANSWERS_MAX:
        _REAL_DIRS.clear()
    _REAL_DIRS[directory] = real


def _under(full: str, root: str) -> str | None:
    try:
        rel = os.path.relpath(full, root)
    except ValueError:  # Windows: a path on another drive than the root
        return None
    if rel == os.curdir or rel == os.pardir or rel.startswith(os.pardir + os.sep):
        return None
    return rel.replace(os.sep, "/")


def _within(full: str, root: str) -> str | None:
    """``full`` relative to ``root`` in posix form, or None outside it.

    Tried as written, then with symlinks resolved on both sides (git reports its toplevel resolved, while
    a cwd, ``outputs=`` folder or opened path may reach it via a link, e.g. macOS ``/var`` ->
    ``/private/var``). Only the DIRECTORY is resolved: a pattern matches a link by its own name, as in git.
    """
    rel = _under(full, root)
    if rel is None:
        head, tail = os.path.split(full)
        rel = _under(os.path.join(_real_dir(head), tail), _real_dir(root))
    return rel


def _resolved(full: str) -> tuple[str, bool]:
    """``full`` with symlinks resolved cheaply, and whether it is an existing entry that is not a link, in a folder
    whose every step was found (an answer about it can be kept). The folder comes from the cache; then one
    ``readlink`` per link hop, so a file link (DVC, git-annex) costs ~2 calls a read, not a full ``realpath``."""
    head, tail = os.path.split(full)
    folder, is_found = _resolve_dir(head)
    real = os.path.join(folder, tail)
    if os.name == "nt":  # junctions and `\\?\` targets: as before
        try:
            is_link = stat.S_ISLNK(os.lstat(real).st_mode)
        except (OSError, ValueError):
            return real, False
        return (os.path.realpath(real), False) if is_link else (real, is_found)
    for hop in range(_MAX_LINK_HOPS):
        try:
            target = os.readlink(real)
        except OSError as exc:
            return real, is_found and hop == 0 and exc.errno == errno.EINVAL  # EINVAL: there, and not a link
        except ValueError:
            return real, False
        real = _follow_link(real, target)
    return os.path.realpath(full), False  # a loop or a long chain: as realpath decides


def _follow_link(link: str, target: str) -> str:
    """Where ``link`` (in a resolved folder) points, its folder resolved; any ``..`` past the leading ones goes
    through ``realpath``."""
    target = _get_target_path(link, target)
    head, tail = os.path.split(target)
    if not tail or tail in (os.curdir, os.pardir):
        return os.path.realpath(target)
    return os.path.join(_real_dir(head), tail)


def _get_target_path(link: str, target: str) -> str:
    """``link``'s target (as ``readlink`` gives it) as an absolute path. ``link`` is in a resolved folder, so its
    leading ``..`` only climb that folder and are applied as text."""
    if os.path.isabs(target):
        return target
    base = os.path.dirname(link)
    parts = target.split(os.sep)
    while parts and parts[0] in ("", os.curdir, os.pardir):
        if parts.pop(0) == os.pardir:
            base = os.path.dirname(base)
    return os.path.join(base, *parts) if parts else base


def _trim_trailing_spaces(pattern: str) -> str:
    """A pattern without trailing spaces, as git reads a line (a backslash escapes one: ``a\\ ``)."""
    end = None  # where the current run of unescaped trailing spaces starts
    i = 0
    while i < len(pattern):
        char = pattern[i]
        if char == " ":
            if end is None:
                end = i
        else:
            end = None
            if char == "\\":
                i += 1  # the next character is escaped, a space included
        i += 1
    return pattern if end is None else pattern[:end]


def _anchored(pattern: str) -> bool:
    """Whether a pattern names a place under its root (a non-trailing `/`: `/data`, `runs/*/dump`) rather
    than a name at any depth (`*.jsonl`, `ckpt/`, `**/tmp/x`). Trailing spaces are trimmed first, as git does."""
    pattern = _trim_trailing_spaces(pattern)
    body = pattern[1:] if pattern.startswith("!") else pattern
    body = body.rstrip("/")
    if body.startswith("**/"):
        return False
    return "/" in body


def _too_costly(pattern: str) -> bool:
    """A pattern whose regex could backtrack for seconds on one name."""
    if len(pattern) > MAX_PATTERN_CHARS:
        return True
    plain = pattern.replace("\\*", "")
    doubles = plain.count("**")
    return doubles > MAX_DOUBLE_STARS or plain.replace("**", "").count("*") > MAX_STARS


def split_patterns(raw: str | None) -> list[str]:
    """``PROBE_IGNORE``'s patterns: one per line or comma-separated, stripped. (No commas inside a pattern; use the file.)"""
    if not raw:
        return []
    return [p.strip() for line in raw.splitlines() for p in line.split(",") if p.strip()]


def join_lines(patterns: Iterable[str]) -> str:
    """``ENV_EXPORTED``'s value: one pattern per line (a pattern cannot hold a newline, may hold a comma)."""
    return "\n".join(patterns)


def split_lines(raw: str | None) -> list[str]:
    """The inverse of :func:`join_lines`: patterns exactly as given."""
    return [line for line in (raw or "").split("\n") if line.strip()]


def normalize(patterns: Any) -> tuple[str, ...]:
    """``ignore=`` as a tuple of patterns (a string is one). Raises ``ValueError`` for non-strings, before a run opens."""
    if patterns is None:
        return ()
    if isinstance(patterns, str):
        return (patterns,)
    try:
        items = tuple(patterns)
    except TypeError:
        raise ValueError("ignore= takes gitignore-style patterns as strings") from None
    if not all(isinstance(p, str) for p in items):
        raise ValueError("ignore= takes gitignore-style patterns as strings")
    return items


def read_ignore_argument(patterns: Any) -> tuple[tuple[str, ...], tuple[Any, ...], bool]:
    """``ignore=`` read leniently: its string patterns, the items that are not, and whether it is a list of patterns
    at all (a string is one; a number is none). Read once: an iterator is spent. What the caller's own iterator raises
    passes every SDK guard (`iter_callers`)."""
    if patterns is None:
        return (), (), True
    if isinstance(patterns, str):
        return (patterns,), (), True
    from ..guard import iter_callers

    try:
        iterator = iter(patterns)
    except TypeError:
        return (), (), False
    items = tuple(iter_callers(iterator))
    return tuple(p for p in items if isinstance(p, str)), tuple(p for p in items if not isinstance(p, str)), True


def _file_lines(path: str) -> list[str]:
    """The file's lines, at most ``MAX_FILE_BYTES``. Never blocks, never raises:

    - only a regular file is read (opened non-blocking, checked first): a FIFO named ``.probeignore``
      (would block ``probe.init()`` forever) or a directory is skipped with a warning;
    - an unreadable file (``chmod 000``) is named in a warning, not silently ignored;
    - BOM-tolerant: a UTF-8 BOM would glue to the first pattern; UTF-16 (PowerShell ``>``) is decoded
      as UTF-16. A file still holding NUL bytes is another encoding and is warned about.
    """
    try:
        fd = os.open(path, os.O_RDONLY | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0))
    except FileNotFoundError:
        return []
    except OSError as exc:
        _warn(f"probe: {path} could not be read ({exc.strerror or exc}); its patterns do not apply")
        return []
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            _warn(f"probe: {path} is not a regular file; its patterns do not apply")
            return []
        with os.fdopen(fd, "rb") as fh:
            fd = -1  # the file object owns it now
            raw = fh.read(MAX_FILE_BYTES + 1)
    except OSError as exc:
        _warn(f"probe: {path} could not be read ({exc.strerror or exc}); its patterns do not apply")
        return []
    finally:
        if fd >= 0:
            os.close(fd)
    truncated = len(raw) > MAX_FILE_BYTES
    raw = raw[:MAX_FILE_BYTES]
    if raw.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        text = raw[: len(raw) - len(raw) % 2].decode("utf-16", errors="replace")
    else:
        text = raw.decode("utf-8-sig", errors="replace")
    if "\x00" in text:
        _warn(f"probe: {path} is not UTF-8 or UTF-16 text (it holds NUL bytes); its patterns "
              "do not apply. Save it as UTF-8.")
        return []
    lines = text.splitlines()
    if truncated:
        if lines and not text.endswith(("\n", "\r")):
            lines.pop()  # cut mid-line: never apply half a pattern
        _warn(f"probe: {path} is over {MAX_FILE_BYTES // BYTES_PER_KIB} KB; only its first "
              f"{MAX_FILE_BYTES // BYTES_PER_KIB} KB of patterns are used")
    return lines


def _meaningful(lines: Iterable[str]) -> list[str]:
    """Patterns only: not blank, not a `#` comment (at line start, as in git)."""
    return [line for line in lines if line.strip() and not line.startswith("#")]


def _warn(message: str) -> None:
    from ...foundation.safe_warn import safe_warn

    safe_warn.warn(message, stacklevel=3)


@dataclass(frozen=True)
class IgnoreRules:
    """Compiled patterns. ``root`` is what relative paths are matched against (outside it: module docstring)."""

    root: str
    #: Every pattern kept, the file's first.
    patterns: tuple[str, ...]
    #: The file the patterns came from, if any (exported by `probe exec`).
    source_file: str | None = None
    #: How many of ``patterns`` came from the file.
    n_file: int = 0
    _spec: Any = field(default=None, repr=False, compare=False)
    _elsewhere: Any = field(default=None, repr=False, compare=False)
    _anywhere: Any = field(default=None, repr=False, compare=False)
    _cache: dict = field(default_factory=dict, repr=False, compare=False)
    #: Settled answers of `ignored` (D7): every exclusion; an allow only for an existing entry that is not a link,
    #: in a folder whose every step was found.
    _answers: dict = field(default_factory=dict, repr=False, compare=False)
    #: Computed once, when first needed (`_link_targets`).
    _memo: dict = field(default_factory=dict, repr=False, compare=False)

    def ignored(
        self,
        path: str,
        *,
        base: str | None = None,
        is_dir: bool = False,
        capture_root: str | None = None,
        follow: bool = False,
    ) -> bool:
        """True when a pattern excludes ``path`` (absolute, or relative to ``base``, default ``root``).

        ``is_dir`` lets a walk prune a directory (``data/`` matches the directory itself).
        ``capture_root`` is the asking capture's root (the output folder), for a path outside ``root``.
        ``follow`` is for a READ: matched as opened, then resolved, then against where the root's
        excluded links lead.

        Cached (D7): an exclusion always; an allow only when a read found an existing entry that is not a
        link, in a folder whose every step was found. A file not there yet (an open about to fail), a file in
        a folder not fully found, or a link is decided fresh each time: it may appear, or be swapped, as a
        link into an excluded folder.
        """
        full = os.path.abspath(os.path.join(base or self.root, path))
        if capture_root is not None:
            capture_root = os.path.abspath(capture_root)
        key = (full, is_dir, capture_root, follow)
        answer = self._answers.get(key)
        if answer is not None:
            return answer
        answer, is_settled = self._decide(full, is_dir, capture_root, follow)
        if answer or is_settled:
            if len(self._answers) >= _ANSWERS_MAX:
                self._answers.clear()
            self._answers[key] = answer
        return answer

    def _decide(self, full: str, is_dir: bool, capture_root: str | None, should_follow: bool) -> tuple[bool, bool]:
        """``(excluded, whether an allow may be cached)`` for one absolute path (see `ignored`)."""
        if self._verdict(full, is_dir, capture_root):
            return True, True
        if not should_follow:
            return False, False
        real, is_settled = _resolved(full)
        if real != full and self._verdict(real, is_dir, capture_root):
            return True, True
        targets = self._link_targets()
        return bool(targets) and any(real == t or real.startswith(t + os.sep) for t in targets), is_settled

    def _verdict(self, full: str, is_dir: bool, capture_root: str | None) -> bool:
        """The patterns against one absolute path (where each applies: module docstring)."""
        rel = _within(full, self.root)
        if rel is not None:
            return self._match(self._spec, ("root",), rel, is_dir)
        if capture_root is not None:
            rel = _within(full, capture_root)
            if rel is not None:
                return self._match(self._elsewhere, ("capture", capture_root), rel, is_dir)
        rel = os.path.splitdrive(full)[1].replace(os.sep, "/").lstrip("/")
        return bool(rel) and self._match(self._anywhere, ("anywhere",), rel, is_dir)

    def _link_targets(self) -> tuple[str, ...]:
        """Where the root's EXCLUDED symlinks lead outside the root: with ``bigdata/`` excluded and
        ``bigdata -> /mnt/big``, a loader opening the resolved ``/mnt/big/x`` matches no pattern. Computed
        once: one ``scandir`` of the top level (at most ``MAX_LINK_SCAN``) plus one ``lstat`` per glob-free
        pattern, never a tree walk. A target holding the root (``up -> ..``) is dropped: it would exclude every read."""
        found = self._memo.get("links")
        if found is not None:
            return found
        root = self.root
        candidates: list[str] = []
        try:
            with os.scandir(root) as entries:
                for count, entry in enumerate(entries):
                    if count >= MAX_LINK_SCAN:
                        break
                    try:
                        if entry.is_symlink():
                            candidates.append(entry.path)
                    except OSError:
                        continue
        except OSError:
            pass
        for pattern in self.patterns:
            if pattern.startswith("!") or any(c in pattern for c in "*?[\\"):
                continue
            rel = pattern.strip("/")
            if rel:
                candidates.append(os.path.join(root, rel))
        real_root = _real_dir(root)
        targets: list[str] = []
        for candidate in dict.fromkeys(candidates):
            try:
                if not os.path.lexists(candidate):
                    continue
                real = os.path.realpath(candidate)
                if real == real_root or _under(real, real_root) is not None or _under(real_root, real) is not None:
                    continue  # inside the root (matched as resolved), or holding it
                if self._verdict(candidate, os.path.isdir(candidate), None):
                    targets.append(real.rstrip(os.sep) or real)
            except (OSError, ValueError):
                continue
            if len(targets) >= MAX_LINK_TARGETS:
                break
        found = self._memo["links"] = tuple(targets)
        return found

    def _match(self, spec: Any, key: tuple, rel: str, is_dir: bool) -> bool:
        """``spec`` against ``rel``, parent folders first (a file under an excluded folder stays out whatever a later ``!`` says, as in git)."""
        if spec is None:
            return False
        cache = self._cache
        if len(cache) > _CACHE_MAX:
            cache.clear()
        parts = rel.split("/")
        for depth in range(1, len(parts)):
            folder = "/".join(parts[:depth]) + "/"
            hit = cache.get((key, folder))
            if hit is None:
                hit = cache[(key, folder)] = bool(spec.match_file(folder))
            if hit:
                return True
        return bool(spec.match_file(rel + "/" if is_dir else rel))

    def unreachable(self, capture_root: str) -> tuple[str, ...]:
        """The file's anchored patterns when ``capture_root`` lies outside ``root`` (they name places under ``root``)."""
        if _within(os.path.join(os.path.abspath(capture_root), "x"), self.root) is not None:
            return ()
        return tuple(p for p in self.patterns[: self.n_file] if _anchored(p))


def load(
    cwd: str | None = None,
    extra: Iterable[str] | None = None,
    *,
    environ: dict[str, str] | None = None,
) -> IgnoreRules | None:
    """The rules for a capture rooted at ``cwd``, or None when there are none.

    Never raises or blocks: an unreadable or non-regular file is no patterns plus a warning, and an
    uncompilable or `_too_costly` pattern is dropped with a warning rather than costing the capture.
    """
    env = os.environ if environ is None else environ
    here = os.path.abspath(cwd or os.getcwd())
    named = env.get(ENV_FILE)
    if named:
        source: str | None = os.path.abspath(named)
        root = os.path.dirname(source)
    else:
        root = _toplevel(here) or here
        source = os.path.join(root, IGNORE_FILE)
    from_file = _meaningful(_file_lines(source)) if source else []
    if not from_file:
        source = None
    others = _meaningful(
        [*split_patterns(env.get(ENV_PATTERNS)), *split_lines(env.get(ENV_EXPORTED)), *(extra or [])]
    )
    return _build(root, from_file, others, source, warn=True)


def _build(
    root: str, from_file: list[str], others: list[str], source: str | None, *, warn: bool
) -> IgnoreRules | None:
    """Compile the patterns into the three specs `IgnoreRules` matches with. Trailing spaces are trimmed first, as git does (`ckpt/ ` is `ckpt/`)."""
    from_file = [p for p in map(_trim_trailing_spaces, from_file) if p]
    others = [p for p in map(_trim_trailing_spaces, others) if p]
    patterns = [*from_file, *others]
    if not patterns:
        return None
    skipped: list[str] = []
    if len(patterns) > MAX_PATTERNS:
        skipped.extend(patterns[MAX_PATTERNS:])
    kept_file, kept_other = [], []
    for index, pattern in enumerate(patterns[:MAX_PATTERNS]):
        if _too_costly(pattern) or _compile((pattern,))[0] is None:
            skipped.append(pattern)
        else:
            (kept_file if index < len(from_file) else kept_other).append(pattern)
    if skipped and warn:
        _warn(
            f"probe: {len(skipped)} {IGNORE_FILE} pattern(s) are ignored (unreadable, too "
            f"costly to match, or past the first {MAX_PATTERNS}): "
            f"{', '.join(repr(p[:80]) for p in skipped[:5])}"
        )
    kept = (*kept_file, *kept_other)
    if not kept:
        return None
    elsewhere = [p for p in kept_file if not _anchored(p)] + kept_other
    anywhere = [p for p in kept if not _anchored(p)]
    return IgnoreRules(
        root=root,
        patterns=kept,
        source_file=source,
        n_file=len(kept_file),
        _spec=_compile(kept)[0],
        _elsewhere=_compile(tuple(elsewhere))[0] if elsewhere else None,
        _anywhere=_compile(tuple(anywhere))[0] if anywhere else None,
    )


def _compile(patterns: tuple[str, ...]) -> tuple[Any, list[str]]:
    """``(spec or None, patterns that would not compile)``. Never raises."""
    try:
        import pathspec
    except ImportError:
        return None, list(patterns)
    try:
        return pathspec.GitIgnoreSpec.from_lines(patterns), []
    except Exception:  # noqa: BLE001 -- one bad line may not cost the others
        pass
    good: list[str] = []
    bad: list[str] = []
    for pattern in patterns:
        try:
            pathspec.GitIgnoreSpec.from_lines([pattern])
            good.append(pattern)
        except Exception:  # noqa: BLE001
            bad.append(pattern)
    return (pathspec.GitIgnoreSpec.from_lines(good) if good else None), bad


def unseen_by_launcher(
    patterns: Iterable[str], rules: IgnoreRules | None, environ: dict[str, str] | None = None
) -> list[str]:
    """A child's ``ignore=`` ``patterns`` its launcher never loaded (not in the exported file, ``PROBE_IGNORE`` or its
    exported ``ignore=``): the code snapshot, taken before the child started, could not have applied them."""
    env = os.environ if environ is None else environ
    known = {*split_patterns(env.get(ENV_PATTERNS)), *split_lines(env.get(ENV_EXPORTED))}
    if rules is not None and env.get(ENV_FILE):
        known.update(rules.patterns[: rules.n_file])
    known = {_trim_trailing_spaces(p) for p in known}
    return [p for p in patterns if _trim_trailing_spaces(p) and _trim_trailing_spaces(p) not in known]


@dataclass(frozen=True)
class AnyOf:
    """Several rule sets as one (excluded if any excludes): how a capture applies rules another process handed it (a ``probe exec`` child's ``ignore=``) beside its own."""

    rules: tuple[IgnoreRules, ...]

    def ignored(self, path: str, **kw: Any) -> bool:
        return any(rules.ignored(path, **kw) for rules in self.rules)


def combine(*rules: IgnoreRules | None) -> IgnoreRules | AnyOf | None:
    """``rules`` as one matcher (None dropped, duplicates once), or None."""
    kept = tuple(dict.fromkeys(r for r in rules if r is not None))
    if not kept:
        return None
    return kept[0] if len(kept) == 1 else AnyOf(kept)


def to_record(rules: IgnoreRules | None) -> dict[str, Any] | None:
    """What a recovery record stores, so a capture rebuilt in a fresh interpreter (hard-death recovery) excludes exactly what the run did."""
    if rules is None:
        return None
    return {
        "root": rules.root,
        "patterns": list(rules.patterns),
        "source_file": rules.source_file,
        "n_file": rules.n_file,
    }


def from_record(record: Any) -> IgnoreRules | None:
    """The rules :func:`to_record` stored, or None. Never raises."""
    if not isinstance(record, dict):
        return None
    root = record.get("root")
    patterns = record.get("patterns")
    if not isinstance(root, str) or not isinstance(patterns, list):
        return None
    patterns_l = [p for p in patterns if isinstance(p, str)]
    source = record.get("source_file")
    source = source if isinstance(source, str) else None
    n_file = record.get("n_file")
    if not isinstance(n_file, int) or isinstance(n_file, bool) or not 0 <= n_file <= len(patterns_l):
        n_file = len(patterns_l) if source else 0
    try:
        return _build(root, patterns_l[:n_file], patterns_l[n_file:], source, warn=False)
    except Exception:  # noqa: BLE001 -- a record may never cost the recovery
        return None
