"""Vault path resolution — maps logical paths to physical locations.

Physical layout:
    root_dir/
    ├── agntspace-inbox/          ← drop zone
    ├── agntspace-journal/        ← user journal + agent observations
    ├── agntspace-knowledge/      ← knowledge bases
    ├── agntspace-projects/       ← projects + tasks + goals
    ├── agntspace/                ← agent internals
    │   ├── system/               ← identity, skills, agents, security
    │   └── memory/               ← MEMORY.md, graph, summaries
    └── user's files/             ← untouched

Logical paths used in code:
    "knowledge/..."               → root_dir/agntspace-knowledge/...
    "journal/..."                 → root_dir/agntspace-journal/...
    "inbox/..."                   → root_dir/agntspace-inbox/...
    "projects/..."                → root_dir/agntspace-projects/...
    "system/..."                  → root_dir/agntspace/system/...
    "memory/..."                  → root_dir/agntspace/memory/...
    anything else                 → root_dir/agntspace/...
"""

from __future__ import annotations

import os
from pathlib import Path

from agntspace.infra.path_security import PathEscape, confine

__all__ = [
    "PathEscape",
    "VaultPaths",
    "norm_path",
    "resolve_internals_dir",
]


def norm_path(p: str | Path) -> str:
    """Normalize a path to forward-slash form for stable cross-platform comparisons.

    Use this wherever the code needs to do substring / startswith / equality
    checks on paths produced by pathlib on Windows (which uses backslashes).
    Do NOT use it for filesystem operations — pass ``Path`` objects to those.
    """
    return str(p).replace("\\", "/")


def resolve_internals_dir(vault_or_root: str | Path) -> Path:
    """Return the agent-internals dir (``<root>/agntspace``) for a path that
    may be EITHER the vault root OR the internals dir itself.

    The codebase carries two "vault dir" conventions side by side:
    ``settings.root_dir`` (the user's chosen folder) and ``settings.vault_dir``
    (``root_dir/agntspace`` — agent internals). A module that receives "a
    vault dir" and joins ``"agntspace"`` onto it unconditionally doubles the
    segment when handed ``settings.vault_dir`` — the 2026-07-02 vault audit
    found live litter at ``<root>/agntspace/agntspace/{research,system/_cache}``
    from exactly this. Normalize through this helper instead of joining the
    segment by hand.

    Mirror of the inverse idiom in api/routes/proposals.py (``p.parent if
    p.name == "agntspace" else p``): both accept the ambiguity of a vault
    root literally named "agntspace" and resolve it consistently.
    """
    p = Path(vault_or_root)
    return p if p.name == "agntspace" else p / "agntspace"


class VaultPaths:
    """Maps logical vault-relative paths to physical filesystem paths."""

    def __init__(self, root_dir: Path) -> None:
        from agntspace.security.vault_privacy import PRIVATE_ROOT

        self.root_dir = root_dir
        self.internals_dir = root_dir / "agntspace"

        # Pairs: (logical_prefix, physical_base).
        self._prefix_map: list[tuple[str, Path]] = [
            # Resolve for the dedicated reader only. Deliberately absent from
            # all_content_roots and all_init_dirs: never create or auto-index it.
            (PRIVATE_ROOT + "/", root_dir / PRIVATE_ROOT),
            ("knowledge/",  root_dir / "agntspace-knowledge"),
            ("journal/",    root_dir / "agntspace-journal"),
            ("inbox/",      root_dir / "agntspace-inbox"),
            ("projects/",   root_dir / "agntspace-projects"),
            ("goals/",      root_dir / "agntspace-goals"),
            ("finance/",    root_dir / "agntspace-finance"),
            ("career/",     root_dir / "agntspace-career"),
            ("collections/", root_dir / "agntspace-collections"),
            ("system/",     root_dir / "agntspace" / "system"),
            ("memory/",     root_dir / "agntspace" / "memory"),
        ]
        self._resolved: tuple[Path, Path, list[tuple[Path, str]]] | None = None
        self._match_table: list[tuple[str, str, int, str]] | None = None

    def _resolved_layout(self) -> tuple[Path, Path, list[tuple[Path, str]]]:
        """The root, the internals dir and every prefix base, each resolved
        ONCE per instance (none of them changes while it lives).

        On Windows ``Path.resolve()`` opens a file handle, about 0.5 ms. The
        old ``to_logical`` re-resolved up to ten fixed bases on EVERY call
        (2.5 ms each, measured over the owner's 30,615 files: 76 s of every
        startup's search-index pass), and ``resolve`` re-resolved the root
        inside ``confine``. Caching changes no result: the bases are fixed
        paths, and a path that does not exist yet resolves the same either way.
        """
        if self._resolved is None:
            def _r(p: Path) -> Path:
                try:
                    return p.resolve()
                except (OSError, ValueError):
                    return p

            self._resolved = (
                _r(self.root_dir),
                _r(self.internals_dir),
                [(_r(base), prefix) for prefix, base in self._prefix_map],
            )
        return self._resolved

    def _match_logical(self, text: str) -> str | None:
        """Map an absolute path STRING to its logical path by prefix, or None.

        Same order and results as the ``relative_to`` loop it replaces: each
        base with its prefix, then the internals dir and the root with none.
        Case-folded on Windows like ``relative_to``, and matched on a
        separator boundary so ``agntspace-knowledge2`` never matches
        ``agntspace-knowledge``. Python 3.14's ``relative_to`` builds a
        parent Path per level per base tried, which made it 55% of the
        search-index pass (profiled 2026-10-03).
        """
        if self._match_table is None:
            root_resolved, internals_resolved, bases = self._resolved_layout()
            rows = [*bases, (internals_resolved, ""), (root_resolved, "")]
            table = []
            for base, prefix in rows:
                base_text = str(base)
                norm = os.path.normcase(base_text)
                with_sep = norm if norm.endswith(os.sep) else norm + os.sep
                table.append((norm, with_sep, len(with_sep), prefix))
            self._match_table = table
        norm_text = os.path.normcase(text)
        for norm, with_sep, cut, prefix in self._match_table:
            if norm_text == norm:
                return prefix + "."
            if norm_text.startswith(with_sep):
                return prefix + text[cut:].replace("\\", "/")
        return None

    def resolve(self, relative_path: str) -> Path:
        """Convert a logical vault-relative path to a physical path.

        The returned path is CONFINED to ``root_dir``. Every logical
        prefix maps under the root by construction, so confinement here
        is a no-op for every legitimate caller — it exists to stop
        ``..`` traversal in the *remainder*, which is routinely built by
        f-string interpolation of a caller-supplied value:

            paths.resolve(f"knowledge/{kb}/inbox")        # kb from an LLM tool arg
            paths.resolve(f"projects/{slug}/output")      # slug from a request body

        Before this guard, ``kb="../../../../tmp/x"`` resolved OUTSIDE the
        vault and the caller then wrote there — a reachable arbitrary-write
        primitive (verified 2026-07-15, see tasks/decisions.md).

        Confining at this choke point defends all ~172 call sites at once,
        which is the correct architectural layer: per-site checks are the
        band-aid this replaces (Rule 15).

        Raises:
            TypeError: ``relative_path`` is not a str.
            PathEscape: the resolved path falls outside ``root_dir``.
        """
        if not isinstance(relative_path, str):
            raise TypeError(
                f"relative_path must be str, got {type(relative_path).__name__} "
                f"({relative_path!r:.80}). Tool handlers must validate input "
                f"types at the boundary before calling resolve()."
            )
        physical = self._map_to_physical(relative_path)
        # Confine to the vault root. `strict=False` semantics: the target
        # need not exist yet (most callers resolve a path they are about
        # to create), which `confine` already honours via Path.resolve().
        # The candidate is resolved every time; the root, once.
        root_resolved, _internals, _bases = self._resolved_layout()
        return confine(physical, root_resolved, root_is_resolved=True)

    def logical_roots(self) -> tuple[str, ...]:
        """The logical top-level folders (``knowledge``, ``journal``, ...,
        ``system``, ``memory``), in match order. Every other name resolves
        inside ``agntspace/``."""
        return tuple(prefix.rstrip("/") for prefix, _base in self._prefix_map)

    def has_logical_prefix(self, relative_path: str) -> bool:
        """True when ``relative_path`` starts with a logical prefix
        (``knowledge/…``, ``journal/…``) or is one (``knowledge``).

        The /files browser sends PHYSICAL root-relative paths, while the agent
        and its tools speak LOGICAL ones, so a link the agent gives in chat
        (``/files?path=knowledge/…``) reaches the same reader. That reader asks
        this before mapping, because ``resolve`` sends every unprefixed path
        into ``agntspace/`` and must not be handed a physical one (2026-11-14).
        """
        normalized = relative_path.replace("\\", "/").lstrip("/")
        with_slash = normalized if normalized.endswith("/") else normalized + "/"
        return any(with_slash.startswith(prefix) for prefix, _base in self._prefix_map)

    def _map_to_physical(self, relative_path: str) -> Path:
        """Prefix-map a logical path to a physical one. No confinement.

        Split out from ``resolve`` so the mapping rules stay readable and
        independently testable. Callers outside this class want
        ``resolve`` — it is the one that enforces confinement.
        """
        normalized = relative_path.replace("\\", "/")
        for prefix, base in self._prefix_map:
            if normalized.startswith(prefix):
                remainder = normalized[len(prefix):]
                return base / remainder if remainder else base
        # Bare names without slash (e.g., "inbox", "knowledge")
        with_slash = normalized + "/"
        for prefix, base in self._prefix_map:
            if with_slash == prefix:
                return base
        # Default: everything else inside agntspace/
        return self.internals_dir / normalized

    def to_logical(self, physical_path: Path) -> str:
        """Convert a physical path back to a logical vault-relative path.

        A path that already lies, as written, inside a resolved vault folder
        maps without being resolved (on Windows a resolve opens a file handle).
        That covers every file the vault walk produces and every output of
        ``resolve``. Anything else, such as a relative path, a short (8.3)
        name, or a root reached through a junction, is resolved first, as
        before. The only paths that map differently from the old
        resolve-every-time code are ones crossing a symlink INSIDE a vault
        folder: they map by where they sit, not by their target. Measured on
        the owner's 30,615 files (2026-10-03), each mapped identically.
        """
        lexical = self._match_logical(os.path.abspath(str(physical_path)))
        if lexical is not None:
            return lexical
        try:
            physical = str(physical_path.resolve())
        except (OSError, ValueError):
            physical = str(physical_path)
        resolved = self._match_logical(physical)
        return resolved if resolved is not None else physical

    def all_content_roots(self) -> list[Path]:
        """Return all physical directories that contain vault content."""
        roots = [
            self.root_dir / "agntspace-inbox",
            self.root_dir / "agntspace-journal",
            self.root_dir / "agntspace-knowledge",
            self.root_dir / "agntspace-projects",
            self.root_dir / "agntspace-goals",
            self.root_dir / "agntspace-finance",
            self.root_dir / "agntspace-career",
            self.root_dir / "agntspace-collections",
            self.internals_dir / "system",
            self.internals_dir / "memory",
        ]
        return [r for r in roots if r.is_dir()]

    def all_init_dirs(self) -> list[Path]:
        """Return all directories that should be created on init.

        MUST stay in sync with `setup/init.py:_ROOT_DIRS` + `_INTERNAL_DIRS`.
        The drift-guard test in `tests/unit/vault/test_paths.py` enforces
        agreement on the user-facing roots — when a new top-level subsystem
        ships its own `agntspace-<name>/` tree, add the entry here AND in
        `_ROOT_DIRS`, AND pre-create any drop-zone subdirs (e.g.
        `<subsystem>/inbox/`) so the user has a discoverable place to drop
        files from day one.
        """
        root = self.root_dir
        internal = self.internals_dir
        return [
            # User-facing root directories (agntspace-* siblings)
            root / "agntspace-inbox",
            root / "agntspace-journal",
            root / "agntspace-journal" / "user",  # discoverable user-journal dir (never agent-written)
            root / "agntspace-journal" / "agnt",  # discoverable agent-observations dir
            root / "agntspace-knowledge",
            root / "agntspace-projects",
            root / "agntspace-goals",
            root / "agntspace-finance",
            root / "agntspace-finance" / "inbox",  # discoverable receipt drop zone
            root / "agntspace-career",
            root / "agntspace-career" / "inbox",  # discoverable job-listing drop zone
            root / "agntspace-collections",
            # Agent internals (agntspace/system/, agntspace/memory/)
            internal / "system" / "identity",
            internal / "system" / "agents",
            internal / "system" / "skills",
            internal / "system" / "security",
            internal / "system" / "logs",
            internal / "system" / "logs" / "simulation",
            internal / "system" / "extracted",  # GAP 7 Phase 2 — non-KB binary text shadows
            internal / "memory",
            internal / "memory" / "pending",
            internal / "memory" / "graph",
            internal / "memory" / "summaries",
            internal / ".scratch",  # Bots B1 — scratch cwd for run_command
        ]
