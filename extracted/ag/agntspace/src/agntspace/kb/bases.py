"""Base identity — which tree a knowledge base actually lives in.

Until 2026-08-09 there was exactly one namespace: every base was
``knowledge/<slug>``, hardcoded at 108 sites across 67 methods of
``KnowledgeBaseService``. Projects were given ``wiki/``, ``library/`` and
``inbox/`` folders and described in CLAUDE.md as "fully wikized like main +
dedicated bases" — but the pipeline was never taught to read them, so a file
routed into ``projects/<slug>/inbox/`` sat there forever. Four were stranded
on the live vault when this module was written.

**A bare slug still means a knowledge base.** That is the load-bearing
back-compat property: every existing caller, route, CLI argument, agent tool
and persisted ``.compile-state.json`` keeps its current meaning without being
touched. Only code that wants a PROJECT base has to say so.

    "main"                     -> knowledge/main
    "kb:main"                  -> knowledge/main
    "project:boalife-felicia"  -> projects/boalife-felicia

**Why a typed id rather than disambiguating by slug.** Projects and knowledge
bases are two user-named namespaces, and nothing prevents a collision: the
live vault has 21 projects and 5 KBs with zero overlap *today*, but a user may
create a KB named ``food`` while a project ``food`` exists. Any scheme that
guesses from a bare slug is a bug waiting for that day — and it would fail
silently, filing one base's articles into the other's tree.

**Why not a ``base_kind=`` parameter.** It would change 67 method signatures,
and a defaulted parameter does the wrong thing every time a caller forgets it.
Encoding the kind IN the id means a base id is self-describing wherever it
travels — including through the work queue and into stored state.
"""

from __future__ import annotations

# The two trees a base can live in. Adding a third means adding a folder
# layout AND teaching ingest about it, so this is deliberately closed.
_KIND_ROOTS = {  # arch:deterministic — logical vault root per base kind
    "kb": "knowledge",
    "project": "projects",
}

_DEFAULT_KIND = "kb"  # arch:deterministic — a bare slug is a knowledge base


class UnknownBaseKind(ValueError):
    """Raised for an id like ``notes:foo``.

    Deliberately raises rather than falling back to ``kb``: a silent default
    would resolve an unknown kind into the knowledge tree and write one
    base's articles into another's folder, which is exactly the failure mode
    the typed id exists to prevent.
    """


def parse_base_id(base_id: str) -> tuple[str, str]:
    """Split ``base_id`` into ``(kind, slug)``.

    A bare slug is ``("kb", slug)``. Raises :class:`UnknownBaseKind` for an
    unrecognised prefix and ``ValueError`` for an empty slug.

    A slug containing ``:`` is not representable and never has been — slugs
    are ASCII kebab-case (``text.slug.ascii_slug``), so the separator cannot
    collide with a real name.
    """
    raw = str(base_id or "").strip()
    if not raw:
        raise ValueError("base id is empty")
    if ":" not in raw:
        return (_DEFAULT_KIND, raw)
    kind, _, slug = raw.partition(":")
    kind = kind.strip().lower()
    slug = slug.strip()
    if kind not in _KIND_ROOTS:
        raise UnknownBaseKind(
            f"unknown base kind {kind!r} in {base_id!r} "
            f"(known: {', '.join(sorted(_KIND_ROOTS))})"
        )
    if not slug:
        raise ValueError(f"base id {base_id!r} has no slug")
    return (kind, slug)


def base_path(base_id: str) -> str:
    """The LOGICAL vault path for a base id — no trailing slash.

    ``"main"`` / ``"kb:main"`` → ``"knowledge/main"``;
    ``"project:boalife-felicia"`` → ``"projects/boalife-felicia"``.

    This is the single expression that replaced 108 hardcoded
    ``f"knowledge/{slug}"`` literals, which is why it is a module-level
    function rather than a method: one of those sites lives in a
    ``@staticmethod`` with no ``self``, and a uniform substitution is far
    easier to review than 107 of one shape and 1 of another.
    """
    kind, slug = parse_base_id(base_id)
    return f"{_KIND_ROOTS[kind]}/{slug}"


def make_base_id(kind: str, slug: str) -> str:
    """Build a base id. Knowledge bases stay BARE so ids already stored on
    disk (compile state, bibliography keys, work-queue payloads) keep the
    exact form they have today."""
    k = str(kind or "").strip().lower()
    if k not in _KIND_ROOTS:
        raise UnknownBaseKind(f"unknown base kind {kind!r}")
    s = str(slug or "").strip()
    if not s:
        raise ValueError("slug is empty")
    return s if k == _DEFAULT_KIND else f"{k}:{s}"


def base_kind(base_id: str) -> str:
    """``"kb"`` or ``"project"``."""
    return parse_base_id(base_id)[0]


def base_slug(base_id: str) -> str:
    """The slug without its kind prefix."""
    return parse_base_id(base_id)[1]


def is_project_base(base_id: str) -> bool:
    return base_kind(base_id) == "project"
