"""Turning what a person typed into the id an endpoint will accept.

ONE RULE: **a bare ref is the slug, and a slug always wins. ``id:<uuid>`` is only
ever the id, ``slug:<text>`` only ever the slug.**

    probe project delete folding            # the slug
    probe project delete id:6fa49e87-...    # the id
    probe project delete 6fa49e87-...       # the slug, or the id when Probe says there is no such slug

A bare project or experiment ref is read as an id in one case (cli-slim T7c): it is id-shaped, and Probe
clearly answered that nothing has it as its slug. An error, or no answer, is not that answer: it is raised.
So a ref still never means a second entity while the first one exists.

Why the rule, and not a smarter resolver
----------------------------------------
This module used to accept either spelling bare and work out which was meant.
That is the shape Git has, and ``fatal: ambiguous argument`` is the same error
class. It failed here in the worst available way: ``_project_id`` parsed the ref
as a UUID first and, if that parsed, never asked whether a *slug* also matched.
Observed 2026-08-04 with two live projects:

    A: slug ``parity-smoke-18cdeb5``  id ``6fa49e87-...-9f477c0d880e``
    B: slug ``6fa49e87-...-9f477c0d880e``  id ``17acbbb2-...-0d44b23bc558``

``probe project delete 6fa49e87-...``, meaning B by slug, deleted A. Exit 0, a
``deleted`` line echoing the ref, nothing to restore.

The fix after that incident detected the collision and refused. Then a bare id was refused outright, with
the edit to make; agents typed one all the same, and were told it was an id by a tool that had just looked it
up. Slug first closes the incident by order: in it, the slug matched, so B is what is deleted.

Why a prefix and not a ``--uuid`` flag
--------------------------------------
Because a single command line takes MORE THAN ONE ref::

    probe run start --project folding --experiment dockq-sweep

A flag cannot say which of them it applies to. Making it say so means
``--project-uuid`` and ``--experiment-uuid``, per ref, per verb -- the surface
multiplies with every command. A prefix rides on the ref itself, so one spelling
covers every position: positional arguments, ``--project``, ``--experiment``, and
anything added later. It is also the reason ``--by-id`` / ``--by-slug`` are gone
rather than kept as aliases: two spellings for one decision is the wart, and the
one that generalises won.

Which handle is "the name", per kind
------------------------------------
* **project / experiment** -- the slug. User-chosen, so it is what people recall.
* **run** -- the petname ``slug`` (``tunneling-sambar-254``). Server-minted
  and structurally not a UUID, so ``GET /v1/runs/{run_ref}`` resolves either form
  server-side and no collision is constructible.
* **workspace** -- the slug, ``UNIQUE (customer_id, slug)``. Resolved from the
  full listing rather than a server filter, which is safe HERE and nowhere else:
  ``GET /v1/workspaces`` is deliberately unpaginated (one per team member, no
  cursor), so the list is COMPLETE and a miss is a real absence. The same scan
  over projects is what capped resolution at 200 rows and reported live projects
  as missing -- do not copy this to a paginated endpoint.
* **artifact** -- id only. There is no by-name index and a name is anchor-scoped
  rather than unique, so there is no second spelling to accept.

Absence is absence
------------------
Slug lookups go through the SDK's ``resolve_*``: a server-side ``?slug=`` on a
UNIQUE column, so 0 or 1 row and no pagination. ``strict=True`` additionally
refuses to read a MISS from a backend that never applied the filter -- FastAPI
DROPS an undeclared query param, so an older engine answers an unfiltered page
and "no slug matched" would otherwise be a false absence, the kind of answer
someone acts on by creating a duplicate.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from uuid import UUID

from ..errors import NotFoundError

#: Kinds whose bare ref is a slug. Runs name themselves by petname and are
#: resolved server-side; artifacts have ids only.
SLUG_KINDS = ("project", "experiment")

#: Written in front of a ref to mean "this is the id, not the name". Reserved at
#: the front of a slug backend-side, so it can never also be somebody's name.
ID_PREFIX = "id:"

#: "This is the slug, never an id": what a bare ref means first, without its second reading.
SLUG_PREFIX = "slug:"

#: The human-readable display NAME, which is not unique. Resolves only when it
#: picks out exactly one row -- see :class:`AmbiguousName`.
NAME_PREFIX = "name:"
#: Before a run ref only: its kind, as `lineage show` prints it.
RUN_PREFIX = "run:"


@dataclass(frozen=True)
class Ref:
    """A resolved ref: the id an endpoint takes, and what to show a human.

    ``label`` exists so a destructive prompt can name what is about to die rather
    than echoing back the string that was typed.
    """

    id: str
    label: str
    row: dict = field(default_factory=dict)


class AmbiguousName(Exception):
    """A ``name:`` ref matched more than one row.

    Names are free text and carry no uniqueness constraint, so this is a normal
    outcome rather than a corrupt state -- which is exactly why it must not be
    ranked or "best matched". The candidates are listed WITH their slugs, because
    the slug is the thing that would have been unambiguous.
    """

    def __init__(self, kind: str, name: str, rows: list[dict]) -> None:
        lines = "\n".join(f"  {describe(kind, row)}" for row in rows)
        kinds = " and ".join(dict.fromkeys(f"{get_row_kind(kind, row)}s" for row in rows))
        super().__init__(
            f"{len(rows)} {kinds} are named {name!r}:\n{lines}\n"
            f"names are not unique -- name one of them by its slug instead."
        )


class NameFilterUnsupported(Exception):
    """The backend ignored ``?name=``, so what came back is not a name lookup.

    FastAPI DROPS a query parameter a route does not declare, so an engine
    predating the filter answers an unfiltered page. Detected exactly: a real
    ``?name=`` response cannot contain a row whose name is something else.
    """

    def __init__(self, kind: str, name: str) -> None:
        super().__init__(
            f"this backend does not support looking {kind}s up by name, so "
            f"'name:{name}' cannot be resolved. Use the slug, or upgrade the backend."
        )


class NotASlug(NotFoundError):
    """No project or experiment has this ref as its slug, nor, for a bare id-shaped one, as its id."""

    def __init__(self, kind: str, ref: str, *, is_slug_only: bool = False) -> None:
        if not is_uuid(ref):
            message = f"no {kind} with slug {ref!r}"
        elif is_slug_only:
            message = f"no {kind} with slug {ref!r}. If it is an id, write it as {ID_PREFIX}{ref}"
        else:
            message = f"no {kind} with slug or id {ref!r}"
        super().__init__(message)


def get_row_kind(kind: str, row: dict) -> str:
    """What to call `row`, read as a `kind`: a ``project`` ref can name an experiment (``/v1/projects`` serves
    both), so the row's own kind wins there."""
    return "experiment" if kind == "project" and row.get("kind") == "experiment" else kind


def describe(kind: str, row: dict) -> str:
    """``project "Parity smoke" - parity-smoke-18cdeb5 - 6fa49e87-...``.

    Name AND handle AND id, because each answers a different question: the name is
    what the operator recognises, the handle is what they typed, and the id is the
    thing that is actually about to be addressed.
    """
    parts: list[str] = []
    name = row.get("name")
    if name:
        parts.append(f'"{name}"')
    handle = row.get("slug") or row.get("slug")
    if handle and handle != name:
        parts.append(str(handle))
    parts.append(str(row.get("id", "?")))
    return f"{get_row_kind(kind, row)} " + " - ".join(parts)


def is_uuid(ref: str) -> bool:
    """Whether ``ref`` is id-shaped.

    Deliberately permissive (``UUID()`` also takes the dashless, braced and
    ``urn:`` spellings): its callers look an id-shaped value up as an id after no slug
    matched (``resolve``), or route it as an id -- an ambient
    project ref (``from_ambient``), an experiment's filing (``reads.filed_under``,
    ``reads.active_project_id``) and an ``lineage add`` run end that skips the petname
    lookup. Tightening or loosening it changes all of them.
    """
    try:
        UUID(ref)
    except (AttributeError, TypeError, ValueError):
        return False
    return True


def split_selector(ref: str) -> tuple[str, str]:
    """``"id:abc"`` -> ``("abc", "id")``. A bare ref -> ``(ref, "slug")``.

    Only the FIRST prefix is consumed, so a project genuinely slugged ``id:foo``
    is reachable as ``slug:id:foo``. New slugs cannot take that shape -- the
    backend reserves all three prefixes -- but rows minted before that rule must
    stay addressable.
    """
    for prefix, kind in ((ID_PREFIX, "id"), (SLUG_PREFIX, "slug"), (NAME_PREFIX, "name")):
        if ref.startswith(prefix):
            return ref[len(prefix) :], kind
    return ref, "slug"


def get_run_id(ref: str) -> str | None:
    """The run id ``ref`` spells (`id:<uuid>` or a bare uuid, any spelling), canonical as the SDK stamps it, with no
    lookup; None for a petname or `name:`."""
    bare, how = split_selector(ref)
    return str(UUID(bare)) if (how == "id" or bare == ref) and is_uuid(bare) else None


def strip_run_prefix(ref: str) -> str:
    """A run ref without `run:`, which says only what kind of thing it names (twin: `strip_run_id_prefix`, app/runs)."""
    return ref.removeprefix(RUN_PREFIX)


def run_path_ref(ref: str) -> str:
    """A run ref for ``GET /v1/runs/{run_ref}``, which takes a bare id or petname: ``id:<uuid>`` is
    stripped so the uniform spelling reads the run too (a server before it 404s on the prefix).
    ``id:`` before anything else stays as typed, so it never reads a petname or another route."""
    ref = strip_run_prefix(ref)
    bare, how = split_selector(ref)
    return bare if how == "id" and is_uuid(bare) else ref


def from_ambient(value: str | None) -> str | None:
    """Canonicalise a ref the TOOL stored, not one a person typed.

    ``probe project use`` records the project **id**, because an id survives a
    rename and a slug does not. That value then flows back in as a ``--project``
    default -- so under the slug-default rule it would stop resolving, through no
    fault of whoever set it.

    The rule is about what a human types. A machine-written anchor is already
    unambiguous and simply needs saying so, which is what this does: a bare UUID
    coming from the context file or ``PROBE_PROJECT`` is read as an id.

    New contexts store the explicit ``id:`` form (see ``project use``); this keeps
    the ones already on disk, and the env var, working either way.
    """
    if value is None:
        return None
    bare, how = split_selector(value)
    if how != "slug" or not is_uuid(bare):
        return value
    return f"{ID_PREFIX}{bare}"


def resolve(
    client, kind: str, ref: str, *, verify: bool = True, project_hint: str | None = None
) -> Ref:
    """Resolve a project/experiment ref to its id.

    ``id:`` -> id. ``slug:`` -> slug. Bare -> slug, or, when Probe answered that no slug matches, the id
    (`_find_by_bare_id`).

    ``verify=False`` skips confirming that an ``id:`` ref exists, for callers that
    were never a gate (the artifact anchors) and let the server answer a bad ref.
    It makes an ``id:`` ref cost zero requests, which matters on the path an agent
    filing thousands of artifacts pays for.

    ``project_hint`` (an experiment slug only): the project id to look in FIRST
    -- the active project -- which answers in one request. A miss there falls
    back to the tenant-wide lookup, so a hint can never hide an experiment.
    """
    if kind not in SLUG_KINDS:  # pragma: no cover -- guards a caller typo
        raise ValueError(f"{kind!r} has no slug form; use resolve_run/an id")

    bare, how = split_selector(ref)

    if how == "name":
        return _by_name(client, kind, bare)

    if how == "id":
        if not verify:
            return Ref(bare, f"{kind} {bare}", {"id": bare})
        try:
            row = getattr(client, f"get_{kind}")(bare)
        except NotFoundError:
            raise NotFoundError(f"no {kind} with id {bare!r}") from None
        return Ref(str(row["id"]), describe(kind, row), row)

    # strict: a MISS is about to become an error, so it has to be a real miss and
    # not an older backend quietly ignoring ?slug=.
    resolver = getattr(client, f"resolve_{kind}")
    if project_hint and kind == "experiment" and not is_uuid(bare):  # that route reads an id as an id, never a slug
        try:
            hinted = resolver(bare, project_id=project_hint)
        except TypeError:
            hinted = None  # a stub, or a client predating the keyword
        if hinted is not None:
            return Ref(str(hinted["id"]), describe(kind, hinted), hinted)
    is_certain = True
    try:
        row = resolver(bare, strict=True)
    except TypeError:
        is_certain = False
        # A stub, or a client predating the keyword. Losing the unfiltered-listing
        # guard degrades to a possible false absence; refusing to look at all
        # would be worse.
        row = resolver(bare)
    if row is None:
        if is_certain and bare == ref:
            row = _find_by_bare_id(client, kind, bare)
        if row is None:
            raise NotASlug(kind, bare, is_slug_only=bare != ref)
    return Ref(str(row["id"]), describe(kind, row), row)


def resolve_experiment_in(client, ref: str, project: Ref) -> Ref:
    """The experiment ``ref`` names in ``project``, and no other (R23): a typed ``--project`` is where it is, never
    a hint. Raises NotFoundError when it is not filed there."""
    bare, how = split_selector(ref)
    row = None
    if how == "name":
        row = _by_name(client, "experiment", bare, project_id=project.id).row
    elif how == "slug":
        # The project's own route reads an id-shaped word as an id only, so its slug is asked for team-wide.
        row = client.resolve_experiment(bare, **({"strict": True} if is_uuid(bare) else {"project_id": project.id}))
        if row is not None and str(row.get("project_id")) != project.id:
            row = None  # another project's slug names nothing here
    if row is None and (how == "id" or (bare == ref and is_uuid(bare))):
        try:
            row = client.get_experiment(bare)
        except NotFoundError:
            row = None
    if row is None or str(row.get("project_id")) != project.id:
        raise NotFoundError(f"no experiment {ref!r} in {project.label}")
    return Ref(str(row["id"]), describe("experiment", row), row)


def _by_name(client, kind: str, name: str, **where: str) -> Ref:
    """Resolve ``name:<text>`` -- exactly one match, or refuse.

    The server filter is exact and case-insensitive. Every returned row is checked
    against the name anyway, for the same reason ``_exactly`` checks a slug: a
    backend that never declared ``?name=`` DROPS it and answers an unfiltered
    page, and acting on row one of that is how a ref hits an arbitrary entity.
    Here the drop is detectable exactly -- a genuine name response cannot contain
    a row named something else. ``where``: more of the list's own filters (``project_id``).
    """
    lister = getattr(client, f"list_{kind}s")
    page = lister(name=name, limit=200, **where)
    rows = list(page.items)
    if page.next_cursor:
        # "Exactly one match" cannot be proven from one page. Rather than page the
        # whole tenant to answer a question the slug answers in one request, say so.
        raise AmbiguousName(kind, name, rows[:5])
    matched = [row for row in rows if str(row.get("name", "")).lower() == name.lower()]
    if len(matched) != len(rows):
        raise NameFilterUnsupported(kind, name)
    if not matched:
        raise NotFoundError(f"no {kind} named {name!r}")
    if len(matched) > 1:
        raise AmbiguousName(kind, name, matched)
    row = matched[0]
    return Ref(str(row["id"]), describe(kind, row), row)


def _find_by_bare_id(client, kind: str, ref: str) -> dict | None:
    """The project or experiment whose id is ``ref``, asked only after no slug matched; None when there is none. Any
    other failure is raised: it says nothing about the ref."""
    if not is_uuid(ref):
        return None
    try:
        row = getattr(client, f"get_{kind}")(ref)
    except NotFoundError:
        return None
    # `/v1/projects/{id}` serves an experiment too: its id names no project.
    return row if get_row_kind(kind, row) == kind else None


def resolve_workspace(client, ref: str) -> Ref:
    """Resolve a workspace slug (or ``id:``/``name:``) to its id.

    Reads the whole listing, which is correct only because that endpoint promises
    to return everything: ``list_workspaces`` is unpaginated by contract, bounded
    by team size, and offers no cursor. A miss is therefore a genuine absence
    rather than "not on this page" -- the distinction the projects resolver had to
    learn the hard way.
    """
    bare, how = split_selector(ref)
    if how == "id":
        return Ref(bare, f"workspace {bare}", {"id": bare})

    rows = list(client.list_workspaces())
    field = "name" if how == "name" else "slug"
    matched = [w for w in rows if str(w.get(field, "")).lower() == bare.lower()]
    if not matched:
        raise NotFoundError(
            f"no workspace with {field} {bare!r}. `probe workspace list` shows them; "
            f"if you meant an id, write {ID_PREFIX}{bare}"
        )
    if len(matched) > 1:
        # Only reachable via name:, which carries no uniqueness constraint --
        # (customer_id, slug) does, so a slug can never land here.
        raise AmbiguousName("workspace", bare, matched)
    row = matched[0]
    return Ref(str(row["id"]), describe("workspace", row), row)


def resolve_run(client, ref: str) -> Ref:
    """Resolve a run id OR its petname ``slug``.

    The one kind that stays polymorphic, because it cannot collide: a petname is
    server-minted and is not UUID-shaped, and ``GET /v1/runs/{run_ref}`` is the
    only item route whose path param is an untyped string rather than a UUID --
    the server resolves both forms itself. An ``id:`` prefix is accepted and
    stripped so the spelling is uniform across kinds.

    The mutating routes (``DELETE``/``PATCH /v1/runs/{run_id}``) are UUID-typed,
    which is why a petname that read fine in ``run get`` used to 422 in
    ``run delete``.

    The ref goes into the URL path, so it must be ONE segment and the row that
    comes back must be the run it names: `x/relations` answered a list (a crash
    further on) and `A/../B` answered run B while the command named A.
    """
    bare, how = split_selector(strip_run_prefix(ref))
    if how == "name":
        return _by_name(client, "run", bare)
    missing = NotFoundError(f"no run with id or petname {bare!r}")
    if not bare or "/" in bare or bare in (".", ".."):
        raise missing
    try:
        row = client.get_run(bare)
    except NotFoundError:
        raise missing from None
    if not isinstance(row, dict) or not _names(row, bare):
        raise missing
    return Ref(str(row["id"]), describe("run", row), row)


def _names(row: dict, bare: str) -> bool:
    """Is ``row`` the run ``bare`` names: its id (as typed, or any spelling
    ``UUID()`` reads) or its petname."""
    if str(row.get("id")) == bare:
        return True
    if is_uuid(bare):
        try:
            return UUID(bare) == UUID(str(row.get("id")))
        except ValueError:
            return False
    return str(row.get("slug") or "").lower() == bare.lower()
