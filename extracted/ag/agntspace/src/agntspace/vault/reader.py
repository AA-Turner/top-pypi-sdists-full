"""Read markdown files from the vault with YAML frontmatter parsing."""

from __future__ import annotations

import glob as _globmod
import logging
import os
import re as _re
import threading
import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import frontmatter
import yaml

from agntspace.infra.path_security import confine
from agntspace.vault.paths import VaultPaths

log = logging.getLogger(__name__)


@dataclass
class VaultDocument:
    """A parsed markdown file from the vault."""

    path: Path
    metadata: dict = field(default_factory=dict)
    content: str = ""
    raw: str = ""


def dump_frontmatter(metadata: dict, body: str) -> str:
    """Serialize ``metadata`` + ``body`` into a frontmatter document with every
    value escaped by the YAML emitter.

    This is the ONLY sanctioned way to write user- or LLM-supplied text into a
    frontmatter block. String-interpolating a value into the YAML text (e.g.
    ``f"rejection_reason: {reason}"``) produces an unparseable file the moment
    the value contains quotes, a ``: `` or a leading ``- `` — the 2026-07-14
    pending-memory corruption. Internal reader annotations (``_``-prefixed
    keys such as the degraded-read ``_frontmatter_error`` marker) are dropped:
    they describe a past parse, not the file.
    """
    post = frontmatter.Post(body or "")
    post.metadata.update(
        {k: v for k, v in (metadata or {}).items() if not str(k).startswith("_")}
    )
    # sort_keys=False keeps the caller's / the file's existing key order and
    # appends new keys at the end. Sorting would silently reshuffle the
    # frontmatter of every task, goal and article the moment one field was
    # updated — these are files the user reads and edits by hand.
    return frontmatter.dumps(post, sort_keys=False)


# Top-level frontmatter keys are flat ASCII identifiers by project convention;
# continuation lines (indented) and block-sequence lines (``- ``) never match.
_FM_KEY_RE = _re.compile(r"^[\w-]+\s*:")


def _salvage_malformed_frontmatter(raw: str) -> tuple[dict, str]:
    """Best-effort split of a document whose YAML frontmatter fails to parse.

    Structural, deterministic recovery: locate the closing ``---`` fence,
    keep the flat ``key: value`` lines that individually parse as YAML, and
    return the body untouched. The malformed lines (and any multi-line
    values) are dropped from metadata — the full original text is always
    preserved in ``VaultDocument.raw``.
    """
    lines = raw.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        return {}, raw.strip()
    close = None
    for i in range(1, len(lines)):
        if lines[i].strip() in ("---", "..."):
            close = i
            break
    if close is None:
        return {}, raw.strip()
    metadata: dict = {}
    for line in lines[1:close]:
        if not _FM_KEY_RE.match(line):
            continue
        try:
            parsed = yaml.safe_load(line)
        except yaml.YAMLError:
            continue
        if isinstance(parsed, dict):
            metadata.update(parsed)
    # Match python-frontmatter's healthy-path semantics: content is stripped.
    return metadata, "".join(lines[close + 1:]).strip()


def load_frontmatter(content: str) -> tuple[dict, str]:
    """Split ``content`` into (metadata, body), degrading on malformed YAML.

    The in-memory twin of ``VaultReader.read``'s degraded path, for callers
    holding text rather than a path. Malformed lines are dropped rather than
    raising — one bad line never costs the caller the whole document.
    """
    try:
        post = frontmatter.loads(content or "")
        return dict(post.metadata), post.content
    except Exception:  # noqa: BLE001 — any parser error degrades to salvage
        return _salvage_malformed_frontmatter(content or "")


def set_frontmatter_fields(content: str, updates: dict) -> str:
    """Return ``content`` with ``updates`` merged into its frontmatter, escaped
    by the YAML emitter.

    The single-key companion to :func:`dump_frontmatter`, and the ONLY
    sanctioned way to change one frontmatter field of an existing document.
    Its absence is a root cause, not a gap: every caller that needed it
    hand-rolled a regex upsert (``re.sub(rf'^{key}:.*$', f'{key}: "{value}"')``)
    and each reimplementation shipped a different escaping bug — unescaped
    inner quotes, ``\\`` left unescaped before ``"``, truncation stranding a
    trailing backslash, or no quoting at all. Route them all here.

    A document with no frontmatter gains a block; malformed frontmatter is
    salvaged (unparseable lines are dropped — the same degraded-read
    semantics the reader established on 2026-07-14), so this doubles as the
    repair path for an already-corrupted file.
    """
    metadata, body = load_frontmatter(content)
    metadata.update(updates or {})
    return dump_frontmatter(metadata, body)


def set_frontmatter_field(content: str, key: str, value) -> str:
    """Set a single frontmatter key. See :func:`set_frontmatter_fields`."""
    return set_frontmatter_fields(content, {key: value})


def dump_frontmatter_block(metadata: dict) -> str:
    """Emit just the ``---`` fenced frontmatter block, no trailing newline.

    For the writers that build a block and concatenate a body onto it
    (imported pages, briefings, reflections) rather than holding both at once.
    Values are escaped by the YAML emitter, same as :func:`dump_frontmatter`.
    """
    doc = dump_frontmatter(metadata, "")
    close = doc.index("\n---", 3) + len("\n---")
    return doc[:close]


# Token used to lift template placeholders out of YAML before parsing. Chosen
# to be inert in every YAML context (plain scalar, quoted scalar, flow seq).
_TPL_TOKEN = "__AGNT_FM_SLOT_{}__"
_TPL_TOKEN_RE = _re.compile(r"__AGNT_FM_SLOT_([\w-]+)__")


def render_frontmatter_template(
    template: str,
    values: dict,
    extra_frontmatter: dict | None = None,
) -> str:
    """Render a markdown template whose frontmatter contains ``{placeholder}``
    slots, emitting the frontmatter through the YAML emitter.

    Escaping a value to survive the template's *own* quoting (``title:
    "{title}"``) is a losing game — it depends on how the template author
    quoted the slot, and the templates are user-editable strategy files
    (Rule 12). An LLM-supplied ``Yu-Ting "Alyssa" Peng`` broke exactly this.

    So the template's quoting is made irrelevant instead. Each frontmatter
    slot is replaced by an inert token, the tokenised YAML (which always
    parses, being the template's own constant text) is loaded, the tokens are
    swapped for the real Python objects, and the result is re-emitted by the
    YAML emitter. Values keep their type: pass a ``list`` for ``sources:`` and
    it emits as a YAML sequence — no ``json.dumps`` needed, so no
    ``ensure_ascii`` surrogate escapes either. The body is rendered
    separately with the raw values, where markdown wants them unescaped.

    ``extra_frontmatter`` adds keys the template has no slot for, replacing
    the "split on ``---`` and append a line" idiom that corrupted
    ``created_reason``.
    """
    if not template.lstrip().startswith("---"):
        # No frontmatter to protect — plain body render.
        body = template.format(**values)
        return dump_frontmatter(extra_frontmatter or {}, body) if extra_frontmatter else body

    lines = template.splitlines(keepends=True)
    close = None
    for i in range(1, len(lines)):
        if lines[i].strip() in ("---", "..."):
            close = i
            break
    if close is None:
        body = template.format(**values)
        return dump_frontmatter(extra_frontmatter or {}, body) if extra_frontmatter else body

    fm_text = "".join(lines[1:close])
    body_text = "".join(lines[close + 1:]).lstrip("\n")

    # Tokenise: "{title}" -> "__AGNT_FM_SLOT_title__". Slot names are the
    # template's own identifiers, so the token is always a clean scalar.
    tokens = {k: _TPL_TOKEN.format(k) for k in values}
    try:
        tokenised = fm_text.format(**tokens)
    except (KeyError, IndexError, ValueError):
        # Template slot with no supplied value — fall back to the literal
        # template text rather than raising mid-write.
        tokenised = fm_text
    try:
        metadata = yaml.safe_load(tokenised) or {}
    except yaml.YAMLError:
        metadata = _salvage_malformed_frontmatter("---\n" + tokenised + "---\n")[0]
    if not isinstance(metadata, dict):
        metadata = {}

    def _detokenise(node):
        if isinstance(node, str):
            m = _TPL_TOKEN_RE.fullmatch(node.strip())
            if m and m.group(1) in values:
                return values[m.group(1)]  # whole-slot: keep the real type
            return _TPL_TOKEN_RE.sub(
                lambda mm: str(values.get(mm.group(1), "")), node
            )
        if isinstance(node, dict):
            return {k: _detokenise(v) for k, v in node.items()}
        if isinstance(node, list):
            return [_detokenise(v) for v in node]
        return node

    metadata = _detokenise(metadata)
    if extra_frontmatter:
        metadata.update(extra_frontmatter)

    try:
        body = body_text.format(**values)
    except (KeyError, IndexError, ValueError):
        body = body_text
    return dump_frontmatter(metadata, body)


_IDENTITY_FILES = ("SOUL.md", "USER.md", "PROFILE.md", "CONTRACT.md", "TRUST.md", "RELATIONSHIP.md")  # arch:deterministic — structural list of the six identity files the reader hot-watches; vault layout invariant

# 2026-05-12 perf — short-lived glob cache.
# ``list_files(pattern="**/*.md")`` on Wolf's 1700-article Windows
# vault takes 40+ seconds (antivirus scan + ACL checks per file). Both
# ``knowledge_graph.build()`` AND ``vault_search.index_vault()`` glob
# at boot — costing 80+ seconds total of duplicate work. Cache the
# result with a short TTL so all consumers share a single walk; cache
# auto-invalidates after the TTL so structural changes are picked up
# on the next request. ``invalidate_list_cache()`` exists for explicit
# busts after known mass-mutations.
_DEFAULT_LIST_CACHE_TTL_SECONDS: float = 5.0  # arch:deterministic — share-the-glob window; covers boot-time consumer fan-out, expires fast enough that structural changes propagate within a tick

# Directory segments that mark a drop zone — a folder that receives files
# at arbitrary times (news watcher, root-inbox copier, manual drops) and
# whose listing drives ingest decisions. Listings under these are never
# served from the TTL cache; a stale view here quarantines healthy files
# (2026-07-12 incident). Structural path vocabulary, not strategy.
_DROP_ZONE_SEGMENTS: frozenset[str] = frozenset({"inbox", "agntspace-inbox"})  # arch:deterministic — structural dir names from the vault layout (VaultPaths), not content policy

# Roots whose walks are expensive enough to earn TTL-stale listings.
# The cache exists for exactly two measured pain points (2026-05-12/13):
# the whole-vault walk (directory == "", 40+ seconds on a 1700-article
# Windows vault) and the knowledge tree that dominates it. Every other
# root (projects, goals, finance, journal, memory, system) is a small
# live-CRUD tree whose listing answers "what exists right now?" — task
# GET/DELETE resolution, goal lists, finance-draft approval. Serving
# those stale is the 2026-07-12 drop-zone lesson wearing a different
# folder name: a freshly-created task was invisible to GET/DELETE
# /api/tasks/{slug} for up to 300 s (2026-07-13 incident). ALLOWLIST,
# not denylist, so the next root added to the vault is fresh-by-default
# instead of silently inheriting the staleness bug.
_CACHED_LIST_ROOTS: frozenset[str] = frozenset({"knowledge", "agntspace-knowledge"})  # arch:deterministic — structural dir names from the vault layout (VaultPaths), not content policy


def _is_drop_zone_dir(directory: str) -> bool:
    """True when *directory* points at or under an inbox drop zone.

    Matches on path segments so both logical (``knowledge/main/inbox``,
    ``inbox/sub``, ``finance/inbox``) and physical (``agntspace-inbox``)
    forms are caught, on both slash conventions. The empty directory
    (whole-vault scan) is NOT a drop zone — that walk is exactly what
    the TTL cache exists for.
    """
    if not directory:
        return False
    segments = directory.replace("\\", "/").strip("/").split("/")
    return any(seg in _DROP_ZONE_SEGMENTS for seg in segments)


def _is_cacheable_list_dir(directory: str) -> bool:
    """True when a *directory* listing may be served from the TTL cache.

    Cacheable = the whole-vault walk (empty directory) or a walk rooted
    in the knowledge tree — the two expensive walks the cache was built
    for — EXCEPT drop zones (``inbox`` segments anywhere), which stay
    uncached (2026-07-12). Everything else is a small live-CRUD tree
    that must always be walked fresh: an uncached walk there costs
    microseconds-to-milliseconds, while a stale listing corrupts
    decisions (2026-07-13: fresh task invisible to GET/DELETE for the
    full 300 s TTL).
    """
    if _is_drop_zone_dir(directory):
        return False
    if not directory:
        return True
    first = directory.replace("\\", "/").strip("/").split("/", 1)[0]
    return first in _CACHED_LIST_ROOTS


def _parse_simple_glob_pattern(pattern: str) -> tuple[bool, str | None]:
    """Parse a simple glob into ``(recursive, ext)`` or ``(False, None)``.

    Supports:
      - ``"**/*.md"`` → ``(True, ".md")``
      - ``"*.md"`` → ``(False, ".md")``
      - ``"**/*.txt"`` → ``(True, ".txt")``

    Returns ``(False, None)`` for anything more complex — callers should
    fall back to the legacy ``Path.glob`` path. Deliberately narrow:
    these are the patterns the hot graph/search/embeddings callers use;
    anything else is rare and not worth fast-pathing.
    """
    if not pattern:
        return (False, None)
    if pattern.startswith("**/*.") and "/" not in pattern[4:] and "*" not in pattern[5:]:
        return (True, pattern[len("**/*"):])  # ".md"
    if pattern.startswith("*.") and "/" not in pattern and "*" not in pattern[2:]:
        return (False, pattern[1:])  # ".md"
    return (False, None)


def _iter_files_with_stat(
    root: Path,
    recursive: bool,
    ext: str,
    skip_dirs: frozenset[str],
) -> Iterator[tuple[Path, int, int]]:
    """Walk ``root`` via ``os.scandir()`` yielding ``(path, mtime_ns, size)``.

    Honors ``skip_dirs`` (prunes traversal — never descends into them).
    Suffix match is case-sensitive to mirror the rglob convention on the
    Linux/macOS side; Windows is case-insensitive at the filesystem layer
    so callers see consistent behavior across platforms.

    Stat failures (file vanished between scandir and yield) are silently
    dropped — same contract as the existing ``_filter_archived`` +
    ``Path.stat()`` flow in graph.py.
    """
    try:
        scanner = os.scandir(root)
    except OSError:
        return
    with scanner:
        for entry in scanner:
            try:
                name = entry.name
                if entry.is_dir(follow_symlinks=False):
                    if name in skip_dirs:
                        continue
                    if recursive:
                        yield from _iter_files_with_stat(
                            Path(entry.path), recursive, ext, skip_dirs,
                        )
                elif entry.is_file(follow_symlinks=False):
                    if not name.endswith(ext):
                        continue
                    try:
                        st = entry.stat()
                    except OSError:
                        continue
                    yield (Path(entry.path), st.st_mtime_ns, st.st_size)
            except OSError:
                # Race: entry's type changed between scandir + check.
                # Silent drop matches prior behavior.
                continue


@lru_cache(maxsize=256)
def _compile_glob_regex(pattern: str) -> _re.Pattern[str] | None:
    """Compile a glob ``pattern`` to a regex matching paths RELATIVE to a
    base directory — or ``None`` when this Python lacks ``glob.translate``
    (<3.13) or the pattern can't be translated.

    ``recursive=True`` + ``include_hidden=True`` mirror ``pathlib.Path.glob``'s
    behavior exactly: on 3.13+ ``Path.glob`` includes dot-files AND files
    inside non-skip dot-directories (verified empirically — ``.obsidian/x.md``
    and ``a/.hidden.md`` are both returned). Matching that here keeps the
    pruned-walk fast path byte-identical to the legacy
    ``_filter_archived(base.glob(pattern))`` result.

    ``glob.translate`` emits ``[\\/]`` for separators, so the regex matches
    both Windows ``\\`` and POSIX ``/`` relative paths. Result is anchored
    (``\\z``) — use ``.match()`` (a full match). Cached because the same
    handful of patterns are globbed thousands of times at boot.
    """
    translate = getattr(_globmod, "translate", None)
    if translate is None:  # Python < 3.13 — caller falls back to Path.glob
        return None
    try:
        return _re.compile(translate(pattern, recursive=True, include_hidden=True))
    except Exception:
        return None


def _iter_files_pruned(
    root: Path,
    regex: _re.Pattern[str],
    skip_dirs: frozenset[str],
) -> Iterator[Path]:
    """Walk ``root`` via ``os.walk`` yielding entries (files AND directories)
    whose path RELATIVE to ``root`` matches ``regex``, pruning ``skip_dirs``
    in place so traversal NEVER descends into them.

    This is the load-bearing perf fix: the legacy
    ``_filter_archived(base.glob(pattern))`` globbed the ENTIRE tree —
    including ``.history``/``.archives`` (millions of version snapshots on a
    heavily-edited vault) — then discarded those after the fact. On Wolf's
    vault that walked 4.4M files to keep 758, freezing the event loop for
    120 s at boot. Pruning ``skip_dirs`` during ``os.walk`` removes EXACTLY
    the same set ``_filter_archived`` would (skip-dirs only — NOT all
    dot-dirs) while paying O(live entries) instead of O(all entries).

    Directories ARE yielded when they match — ``Path.glob("**/*")`` returns
    both files and directories, and several callers (``library``/``inbox``
    listings) rely on that. Each non-skip directory is yielded exactly once
    (from its parent's ``os.walk`` step); ``root`` itself is never yielded,
    matching ``**/*``'s "at least one segment" semantics.

    ``os.walk`` does not follow directory symlinks by default, matching
    ``Path.glob``'s ``**`` (which also doesn't follow symlinks).
    """
    root_str = str(root)
    for dirpath, dirnames, filenames in os.walk(root):
        # Prune in place — stops os.walk from recursing into skip-dirs AND
        # excludes them from the yielded dir set. Mirrors _filter_archived
        # exactly (it drops any path with a skip-dir in its .parts).
        dirnames[:] = [d for d in dirnames if d not in skip_dirs]
        for name in (*dirnames, *filenames):
            full = os.path.join(dirpath, name)
            rel = os.path.relpath(full, root_str)
            if regex.match(rel):
                yield Path(full)


def private_trash_entry(root: Path, target: Path) -> bool:
    """Direct trash reads use the original path, just like the filtered trash API.

    The bin is flat. A trashed directory, all its children and the adjacent
    manifest share the same originating path. Never inspect ordinary files.
    """
    if ".trash" not in str(target).casefold():
        return False
    import json

    from agntspace.security.vault_privacy import reserved_private
    from agntspace.vault.file_ops import _MANIFEST_SUFFIX

    try:
        parts = target.relative_to(root).parts
        if parts and parts[0].casefold() == "agntspace":
            root, parts = root / parts[0], parts[1:]
        if len(parts) < 2 or parts[0].casefold() != ".trash":
            return False
        trash_id = parts[1].removesuffix(_MANIFEST_SUFFIX)
        manifest = confine(root / parts[0] / (trash_id + _MANIFEST_SUFFIX), root)
        data = json.loads(manifest.read_text(encoding="utf-8"))
        original = data["original_path"]
        return (data["trash_id"] != trash_id or not isinstance(original, str)
                or not original.strip() or reserved_private(original))
    except (OSError, ValueError, KeyError, TypeError):
        return True


class VaultReader:
    """Reads markdown files from the vault directory."""

    def __init__(self, vault_dir: Path, *, paths: VaultPaths | None = None) -> None:
        self._vault_dir = vault_dir
        self._paths = paths
        self._privacy_contract = None
        # 2026-05-12 perf: per-(directory, pattern) TTL cache for the
        # whole-vault glob. Threading.Lock ensures concurrent boot-time
        # consumers don't all kick off the same 40-second walk. Lock is
        # held only for the cache lookup / save — the actual glob runs
        # outside the lock so a slow walk doesn't block other reads.
        # Key: (directory, pattern). Value: (cached_at_monotonic, dir_mtime, paths).
        # dir_mtime makes new-file creates / deletes / renames invalidate
        # automatically (parent dir mtime changes on those — verified on
        # Windows, macOS, Linux). Content edits to existing files don't
        # invalidate, which is correct: list_files returns paths only.
        self._list_cache: dict[tuple[str, str], tuple[float, float, list[Path]]] = {}
        self._list_cache_lock = threading.Lock()
        # Default TTL=0 = cache DISABLED. Production calls
        # ``enable_list_cache(ttl_seconds=5.0)`` at boot before the
        # boot-time consumer fan-out (knowledge_graph.build,
        # vault_search.index_vault). Tests get the default (no cache)
        # so rapid write→build→write→build cycles aren't poisoned by
        # stale cache hits in deep subdirs (where the root vault_dir
        # mtime doesn't move).
        self._list_cache_ttl: float = 0.0

    def _resolve(self, relative_path: str) -> Path:
        """Resolve a logical vault path to a physical path.

        BOTH branches confine to the vault. ``VaultPaths.resolve`` already
        does it (§9.9, the arbitrary-write primitive fixed 2026-07-15); the
        no-``paths`` fallback below was left as a bare join and is the SAME
        primitive wearing a different costume — reachable wherever a caller
        constructs a reader/writer without a resolver. Confining here rather
        than at each route is the Rule-15 layer: one chokepoint, ~172 call
        sites, no per-site check to forget.
        """
        if self.private_source(relative_path):
            from agntspace.security.vault_privacy import PrivateSourceUnavailable
            raise PrivateSourceUnavailable("Unavailable in the ordinary Vault reader")
        target = (self._paths.resolve(relative_path) if self._paths
                  else confine(self._vault_dir / relative_path, self._vault_dir))
        if private_trash_entry(self._paths.root_dir if self._paths else self._vault_dir, target):
            from agntspace.security.vault_privacy import PrivateSourceUnavailable
            raise PrivateSourceUnavailable("Unavailable in the ordinary Vault reader")
        return target

    @property
    def vault_dir(self) -> Path:
        return self._vault_dir

    @property
    def paths(self) -> VaultPaths | None:
        return self._paths

    def resolve_identity_path(self, filename: str) -> str:
        """Resolve an identity file path."""
        return f"system/identity/{filename}"

    def file_mtime(self, relative_path: str) -> float | None:
        """POSIX mtime (seconds) of a logical vault path, or ``None``.

        Fail-open bookkeeping for retrieval recency (tightening C5): virtual
        doc ids (``messages:...``), missing files, and unresolvable paths all
        return ``None`` — never raises.
        """
        try:
            return self._resolve(relative_path).stat().st_mtime
        except (OSError, ValueError, KeyError):
            return None

    def bind_privacy(self, contract) -> None:
        """All ordinary consumers use this reader. The private agent has a separate read."""
        self._privacy_contract = contract

    def private_source(self, relative_path: str) -> bool:
        from agntspace.security.vault_privacy import reserved_private
        if reserved_private(relative_path):
            return True
        contract = self._privacy_contract
        return contract is not None and contract.is_strictly_private(relative_path)

    def _listing_hidden(self) -> Callable[[Path], bool]:
        """Snapshot policy once per listing, including when a reader is not yet bound."""
        from agntspace.security.vault_privacy import (
            PRIVATE_ROOT,
            match,
            reserved_private,
            strict_enabled,
        )

        contract = self._privacy_contract
        rules = contract.rules if contract is not None else None
        if not strict_enabled(rules):
            # Keep ordinary paths lexical. Only direct trash entries need a
            # manifest check because their names don't carry the original path.
            root = self._paths.root_dir if self._paths else self._vault_dir
            marker = PRIVATE_ROOT.casefold()

            def reserved(p: Path) -> bool:
                folded = str(p).casefold()
                if marker in folded and reserved_private(p.relative_to(root).as_posix()):
                    return True
                return ".trash" in folded and private_trash_entry(root, p)

            return reserved
        if rules.privacy_invalid:
            return lambda _p: True
        strict = rules.strictly_private_dirs
        if getattr(rules, "private_root_present", False) is True:
            strict = [PRIVATE_ROOT, *strict]

        def hidden(p: Path) -> bool:
            logical = self._paths.to_logical(p) if self._paths else p.relative_to(self._vault_dir).as_posix()
            return reserved_private(logical) or bool(match(logical, strict))

        return hidden

    def read(self, relative_path: str) -> VaultDocument:
        """Read a single vault file. Raises FileNotFoundError if missing.

        Malformed YAML frontmatter never crashes a read: the document
        degrades to salvaged line-wise metadata plus a ``_frontmatter_error``
        marker, with the body (and ``raw``) fully preserved. A vault file is
        arbitrary input — one bad line must not 500 every surface that
        touches the file (2026-07-14: corrupted pending-memory frontmatter
        blocked the user from even viewing what they were rejecting).
        """
        path = self._resolve(relative_path)
        if not path.is_file():
            raise FileNotFoundError(f"Vault file not found: {path}")
        raw = path.read_text(encoding="utf-8")
        try:
            post = frontmatter.loads(raw)
            metadata, content = dict(post.metadata), post.content
        except yaml.YAMLError as exc:
            metadata, content = _salvage_malformed_frontmatter(raw)
            metadata["_frontmatter_error"] = f"{type(exc).__name__}: {exc}"
            log.warning(
                "Malformed frontmatter in %s — degraded read (%s)",
                path, type(exc).__name__,
            )
        return VaultDocument(
            path=path,
            metadata=metadata,
            content=content,
            raw=raw,
        )

    def read_identity_files(self) -> dict[str, VaultDocument]:
        """Read the core identity files + MEMORY.

        Identity files (SOUL, USER, PROFILE, CONTRACT, TRUST) live in system/identity/.
        MEMORY.md lives in memory/.
        Returns a dict keyed by filename stem (e.g., 'SOUL', 'USER', 'MEMORY').
        """
        result: dict[str, VaultDocument] = {}
        for filename in _IDENTITY_FILES:
            path = self._resolve(f"system/identity/{filename}")
            if path.is_file():
                result[path.stem] = self.read(f"system/identity/{filename}")

        # MEMORY.md lives in memory/
        if self.exists("memory/MEMORY.md"):
            result["MEMORY"] = self.read("memory/MEMORY.md")

        return result

    # Directories that contain archived/versioned content — never included in listings.
    # Individual callers no longer need to filter these out.
    _SKIP_DIRS = frozenset((".history", ".archives", "_archives"))  # arch:deterministic — version-history and archive directories, never included in listings regardless of caller or user preference

    def list_files(self, directory: str = "", pattern: str = "*.md") -> list[Path]:
        from agntspace.security.vault_privacy import reserved_private
        if reserved_private(directory):
            return []
        # Filter after the listing cache so a saved policy takes effect immediately.
        paths = self._listed_files(directory, pattern)
        hidden = self._listing_hidden()
        return [p for p in paths if not hidden(p)]

    def _listed_files(self, directory: str, pattern: str) -> list[Path]:
        """List markdown files in a vault subdirectory.

        Automatically excludes .history/, .archives/, and _archives/ directories
        so archived/versioned files never leak into knowledge pipelines.

        When VaultPaths is available, resolves the directory through the
        path resolver. When directory is empty, scans all content roots.

        2026-05-12 perf: per-(directory, pattern) TTL cache. On Wolf's
        1700-article Windows vault, the recursive glob takes 40+
        seconds. Multiple boot-time consumers (knowledge_graph.build,
        vault_search.index_vault, etc.) used to each pay the full
        glob cost. With the cache, the second consumer within
        ``_list_cache_ttl`` seconds reuses the first one's result.
        Single-flight: a concurrent second caller blocks on the lock
        long enough to see the freshly-saved cache entry (no parallel
        duplicate glob).
        """
        # Fast bail when caching is disabled (default). Hot path for
        # tests + minimal installs that never enabled the cache.
        if self._list_cache_ttl <= 0.0:
            return self._list_files_uncached(directory, pattern)

        # Only the expensive walks are cached (allowlist, 2026-07-13):
        # the whole-vault scan and the knowledge tree. Two incidents
        # defined the boundary. (1) Drop zones, 2026-07-12: inbox dirs
        # receive files at arbitrary times (news watcher, root-inbox
        # copier, manual drops) and the ingest pipeline lists them to
        # decide what work exists — a TTL-stale listing made the worker
        # blind for up to 5 minutes, colliding with the raw_watcher's
        # 5×60s give-up window and quarantining healthy files. (2) Live
        # CRUD trees, 2026-07-13: TaskService resolves GET/DELETE
        # /api/tasks/{slug} by scanning projects/*/tasks/*.md — a fresh
        # task was invisible (404) for the full 300 s TTL. Goals and
        # finance listings rode the same cache. These dirs are small, so
        # an uncached walk costs microseconds — the cache exists for the
        # 40-second whole-vault walks, nothing else.
        if not _is_cacheable_list_dir(directory):
            return self._list_files_uncached(directory, pattern)

        # 2026-05-13 — mtime probe DROPPED. Original design (commit f982510
        # bumping TTL to 300s) checked ``vault_dir.stat().st_mtime`` to
        # invalidate the cache when ANY file changed. Sounds correct, but
        # in production it's defeating itself: the inbox watcher / finance
        # reconciler / journal writer all create files under vault_dir
        # during the seconds BETWEEN vault_search.index_vault() (which
        # warmed the cache) and knowledge_graph.build() (which expected
        # the cache hit). Every such write ticks vault_dir mtime → cache
        # miss → full glob walks again (101s on the user's 1700-file
        # vault, measured 2026-05-13 21:56).
        #
        # The mtime probe traded ~50µs of "always correct" for ~101s of
        # "actually slow". TTL-only is the right invalidation strategy:
        # the 300s window is short enough that no operator is hand-
        # editing the vault during the boot window, and ANY operation
        # that needs guaranteed fresh data (live "did the user just
        # create a file?" queries) can call ``invalidate_list_cache()``
        # explicitly. Within the TTL window the cache is intentionally
        # treated as eventually-consistent — that's the architectural
        # commitment.
        #
        # Tests get the same TTL=0 default they always got, so this
        # change doesn't affect them.
        cache_key = (directory, pattern)
        now = time.monotonic()
        # Fast path: cache hit + within TTL
        with self._list_cache_lock:
            entry = self._list_cache.get(cache_key)
            if entry is not None:
                cached_at, _cached_mtime, cached_value = entry
                if now - cached_at < self._list_cache_ttl:
                    return list(cached_value)  # defensive copy

        # Compute outside the lock so a slow walk doesn't block other
        # readers / writers on unrelated keys.
        result = self._list_files_uncached(directory, pattern)

        with self._list_cache_lock:
            # mtime field kept in the cache shape for backward compat
            # with anything that introspects it (none does today, but
            # the dict shape is part of the published contract).
            self._list_cache[cache_key] = (time.monotonic(), 0.0, list(result))
        return result

    def _list_files_uncached(self, directory: str, pattern: str) -> list[Path]:
        """Pure file-walk implementation. Always re-globs.

        Extracted so the cached path can call it without recursion. Same
        RESULT as the pre-cache ``list_files`` — but ``_collect_matching``
        prunes ``_SKIP_DIRS`` during the walk so a heavily-versioned vault's
        ``.history``/``.archives`` trees are never traversed.
        """
        if self._paths:
            if directory:
                base = self._paths.resolve(directory)
                if not base.is_dir():
                    return []
                return sorted(self._collect_matching(base, pattern))
            # Empty directory = scan all content roots
            results: list[Path] = []
            for root in self._paths.all_content_roots():
                results.extend(self._collect_matching(root, pattern))
            return sorted(results)

        base = self._vault_dir / directory if directory else self._vault_dir
        if not base.is_dir():
            return []
        return sorted(self._collect_matching(base, pattern))

    def _collect_matching(self, base: Path, pattern: str) -> list[Path]:
        """Files under ``base`` matching ``pattern``, with ``_SKIP_DIRS``
        pruned DURING the walk (never descends into ``.history`` /
        ``.archives`` / ``_archives``).

        Result is identical to the legacy
        ``self._filter_archived(base.glob(pattern))`` — locked by
        ``tests/unit/vault/test_reader_pruned_walk.py``, which asserts
        fast-path == legacy-path across every glob pattern the codebase
        uses. Falls back to the legacy glob+filter when the pattern can't
        be compiled to a regex (Python < 3.13, or a pattern
        ``glob.translate`` rejects) — no correctness regression, only the
        loss of the speedup on those paths.
        """
        regex = _compile_glob_regex(pattern)
        if regex is None:
            return self._filter_archived(base.glob(pattern))
        return list(_iter_files_pruned(base, regex, self._SKIP_DIRS))

    def list_files_with_stat(
        self, directory: str = "", pattern: str = "**/*.md",
    ) -> list[tuple[Path, int, int]]:
        """Like ``list_files`` but returns ``(path, mtime_ns, size)`` per file.

        Walks via ``os.scandir()`` so file stat metadata comes from the
        DirEntry the OS already produced during directory iteration — on
        Windows this is ZERO extra syscalls vs. ``Path.stat()`` on each
        file (~25ms each on antivirus-protected systems). On Wolf's
        1700-file vault this drops the boot stat sweep from ~28s to
        ~few-hundred-ms.

        Correctness: the mtime/size returned are CURRENT (from this
        walk's DirEntry, not any prior session's cache). So callers
        comparing against a persisted index correctly detect modified
        files — no regression vs. the previous ``Path.stat()`` path.

        Supported patterns:
          - ``"**/*.<ext>"`` — recursive walk, match files with ``<ext>``.
          - ``"*.<ext>"`` — flat walk in the given directory.
          - Other patterns: returns ``[]`` (caller should fall back to
            ``list_files`` + manual stat).

        ``_SKIP_DIRS`` is honored (``.history`` / ``.archives`` /
        ``_archives`` are pruned during the walk).

        Results sorted by path for deterministic output, matching
        ``list_files``'s contract.
        """
        from agntspace.security.vault_privacy import reserved_private
        if reserved_private(directory):
            return []
        recursive, ext = _parse_simple_glob_pattern(pattern)
        if ext is None:
            return []

        if self._paths and not directory:
            roots = list(self._paths.all_content_roots())
        elif self._paths:
            base = self._paths.resolve(directory)
            if not base.is_dir():
                return []
            roots = [base]
        else:
            base = self._vault_dir / directory if directory else self._vault_dir
            if not base.is_dir():
                return []
            roots = [base]

        results: list[tuple[Path, int, int]] = []
        for root in roots:
            results.extend(_iter_files_with_stat(root, recursive, ext, self._SKIP_DIRS))
        hidden = self._listing_hidden()
        results = [row for row in results if not hidden(row[0])]
        results.sort(key=lambda triple: triple[0])
        return results

    def invalidate_list_cache(self) -> None:
        """Drop the cached file lists. Useful after a known mass-mutation
        (KB rename, vault restructure, etc.) that should be reflected in
        the next ``list_files`` call without waiting for TTL expiry."""
        with self._list_cache_lock:
            self._list_cache.clear()

    def enable_list_cache(self, ttl_seconds: float = _DEFAULT_LIST_CACHE_TTL_SECONDS) -> None:
        """Turn on the ``list_files`` TTL cache.

        Production calls this at boot so consumer fan-out (graph build,
        FTS5 index, embeddings index) shares a single vault walk. Default
        is OFF — tests do rapid write→build→write→build cycles in deep
        subdirs where the root vault_dir's mtime doesn't move, so any
        non-zero TTL produces stale hits. Production has a well-defined
        boot window where the cache is safe.

        Pass ``ttl_seconds <= 0`` to disable.
        """
        with self._list_cache_lock:
            self._list_cache_ttl = max(0.0, float(ttl_seconds))
            if self._list_cache_ttl <= 0.0:
                self._list_cache.clear()

    @classmethod
    def _filter_archived(cls, paths) -> list[Path]:
        """Remove files inside archive/history directories."""
        return [
            p for p in paths
            if not cls._SKIP_DIRS.intersection(p.parts)
        ]

    def exists(self, relative_path: str) -> bool:
        """Check whether a vault file exists."""
        from agntspace.security.vault_privacy import PrivateSourceUnavailable
        try:
            return self._resolve(relative_path).is_file()
        except PrivateSourceUnavailable:
            return False

    def dir_exists(self, relative_path: str) -> bool:
        """Check whether a vault directory exists."""
        from agntspace.security.vault_privacy import PrivateSourceUnavailable
        try:
            return self._resolve(relative_path).is_dir()
        except PrivateSourceUnavailable:
            return False
