"""A queued write that needs an earlier queued op first (outbox T9.13): a project or experiment created while Probe
is down, whose later writes name its slug, or a dataset's manifest ahead of its registration. Such a write binds to
that op's own answer, never to whatever holds the slug when it drains; it waits while that op is queued and is set
aside with it when it is refused or discarded (`create_run.RunNeverCreated`, the deferred run's mechanism)."""

from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
import functools
import json
import os
import re
import time
from typing import TYPE_CHECKING, Any, Callable, Iterator, NoReturn

from probe.foundation.compat.compat import StrEnum
from probe.foundation.idempotency import read_path
from probe.generated.api_paths import RELATIONS, PROJECTS
from probe.generated.units import SECONDS_PER_WEEK

from ... import errors
from ...routes import UNPLACED_PROJECT
from .ops import (AFTER_KEY, CATALOG_HOST, CATALOG_MANIFEST, CHILD_CREATE_KIND, CREATE_DISCARDED_KEY, CREATES_KEY, DIAGNOSTIC_BUNDLE,
                  KEY_EXPIRED_KEY, KEYED_HTTP, NOTE_CHANGE, REFUSED_STATUS_KEY, SUB_NOTE_CHANGE,
                  TAG_CHANGE, WAITING_CREATE_KIND,
                  ORDER_ONLY_KINDS, READ_AFTER_KEY, READ_LANE_PREFIX, WAITS_FOR_RUN_KEY,
                  get_dataset_lane)
from .dataset_refs import ANY_DATASET, get_read_datasets, get_registered_dataset
from .thread_refs import get_thread_names

if TYPE_CHECKING:
    from ..journal.journal import Journal

#: How a queued op others wait on is named: on their `AFTER_KEY`, their letters' `WAITS_FOR_RUN_KEY`, and its entry
#: beside the queue (`local_runs.json`).
REF_PREFIX = "op:"
_UUID = re.compile(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}")
#: The creates addressed by the slug in their body, and what they make.
_SCOPE_CREATES = (
    (re.compile(r"^/v1/projects$"), "project"),
    (re.compile(r"^/v1/projects/[^/]+/experiments$"), "experiment"),
    (re.compile(r"^/v1/projects/[^/]+/experiments/[^/]+/fork$"), "experiment"),
)
#: Which creates a position may have been made by (review E): a project's, an experiment's, or either (a relation end
#: of type `project` names both, one slug namespace).
PROJECT = ("project",)
EXPERIMENT = ("experiment",)
SCOPE = ("project", "experiment")
#: Queued routes whose body names a project or experiment, and that field (D4: by id, or a slug as typed).
SCOPE_BODY_FIELDS = (
    (re.compile(r"^/v1/projects/[^/]+/references$"), ("to_project_id",)),
    (re.compile(r"^/v1/(?:projects|workspaces)/[^/]+/best$"), ("experiment_id",)),
)
_FIELD_KINDS = {"to_project_id": PROJECT, "experiment_id": EXPERIMENT}
#: `lineage add`'s route: an end of type `project` may be a slug as typed (`_resolve_queued_relation_ends`).
RELATIONS_PATH = RELATIONS
_RELATION_ENDS = ("source", "target")
#: `decision add`'s route: a target of type `experiment` is an id or a slug the route resolves.
_DECISIONS = re.compile(r"^/v1/projects/[^/]+/decisions$")
#: The paths whose path or body may name a project or experiment slug: every other route is never read for one.
_NAMING_PREFIXES = (PROJECTS, "/v1/workspaces/", "/v1/threads/")
#: How long a settled create's entry is kept beside the queue for writes still bound to it: past a day's transient
#: budget and a day's dead-letter retry with days spare, as a key's life is (`KEY_TTL_SECONDS`).
SETTLED_ENTRY_SECONDS = SECONDS_PER_WEEK
#: Where a write whose create was refused, discarded or lost says why.
_NEVER_MADE = "was never created"


class CreateStanding(StrEnum):
    """Where a queued create stands, for the writes naming its slug."""

    #: In ops/: they wait for it.
    QUEUED = "queued"
    #: Dead-lettered with no answer from Probe (its retry budget spent): an automatic retry sends it, they wait.
    WAITING = "waiting"
    #: Dead-lettered as `WAITING`, but first failed over 7 days ago (`auto_retries.RETRY_LIFE_SECONDS`, D8): no
    #: automatic retry sends it any more. It still holds its slug, and they wait for `probe outbox retry <op id>` (or
    #: go with `probe outbox discard <op id>`): released, they would only fail for a run that does not exist.
    CAPPED = "capped"
    #: Set aside for a person (its key not kept, or with a create it waits for): they are set aside with it and
    #: come back when it lands.
    SET_ASIDE = "set_aside"
    #: Refused by Probe (a 4xx) or set aside for good: its slug is free (D).
    REFUSED = "refused"


class SlugNaming(StrEnum):
    """How an op kind may name a project or experiment (review of #6849 A2)."""

    #: It may name one by slug, so it binds to that slug's queued create (`get_waiter_scopes`, `_bind_slug`).
    BOUND = "bound"
    #: It names one only by id, or none: nothing to bind.
    IDS_ONLY = "ids_only"


#: Every op kind (`ops.OP_KINDS`) and how it names a project or experiment; `ops/DESIGN.md` says why for each, and a
#: test fails on a kind missing here.
OP_KIND_NAMING = {
    "http": SlugNaming.BOUND,
    KEYED_HTTP: SlugNaming.BOUND,
    "create_run": SlugNaming.BOUND,
    CHILD_CREATE_KIND: SlugNaming.BOUND,
    WAITING_CREATE_KIND: SlugNaming.BOUND,
    NOTE_CHANGE: SlugNaming.BOUND,
    SUB_NOTE_CHANGE: SlugNaming.BOUND,
    TAG_CHANGE: SlugNaming.BOUND,
    "upload": SlugNaming.IDS_ONLY,
    "multipart_upload": SlugNaming.IDS_ONLY,
    "rejected_http": SlugNaming.IDS_ONLY,
    CATALOG_MANIFEST: SlugNaming.IDS_ONLY,
    CATALOG_HOST: SlugNaming.IDS_ONLY,
    DIAGNOSTIC_BUNDLE: SlugNaming.IDS_ONLY,
}


def get_op_ref(op_id: str) -> str:
    """The ref a queued op is waited on by."""
    return f"{REF_PREFIX}{op_id}"


def get_created_scope(method: str, path: str, body: Any) -> dict | None:
    """``{"kind", "slug"}`` a write creates by the slug in its body, or None."""
    bare = str(path or "").partition("?")[0]
    if str(method).upper() != "POST" or not isinstance(body, dict) or not isinstance(body.get("slug"), str):
        return None
    kind = next((kind for pattern, kind in _SCOPE_CREATES if pattern.match(bare)), None)
    return {"kind": kind, "slug": body["slug"]} if kind else None


def can_name_scope(path: str) -> bool:
    """Whether a write to ``path`` may name a project or experiment by slug (`get_named_scopes`): a cheap test, so
    no file is read for any other write."""
    bare = read_path(str(path or ""))
    return bare.startswith(_NAMING_PREFIXES) or bare == RELATIONS_PATH


def get_named_scopes(path: str, body: Any) -> list[tuple[str, tuple[str, ...]]]:
    """``(slug, the create kinds it may name)`` for each project or experiment slug a write names (never an id, nor
    the unplaced `~`): its project and experiment segments, the body fields its route takes one in, a relation's
    `project` ends and a decision's `experiment` targets."""
    bare = str(path or "").partition("?")[0]
    segments = bare.split("/")
    named = [(ref, EXPERIMENT if position == 5 and segments[4] == "experiments" else PROJECT)
             for position, ref in _get_scope_segments(segments).items()]
    fields = next((names for pattern, names in SCOPE_BODY_FIELDS if pattern.match(bare)), ())
    if isinstance(body, dict):
        named += [(body[field], _FIELD_KINDS[field]) for field in fields if isinstance(body.get(field), str)]
        if bare == RELATIONS_PATH:
            named += [(body[f"{side}_id"], SCOPE) for side in _RELATION_ENDS
                      if body.get(f"{side}_type") == "project" and isinstance(body.get(f"{side}_id"), str)]
        if _DECISIONS.match(bare) and isinstance(body.get("targets"), list):
            named += [(target["ref"], EXPERIMENT) for target in body["targets"] if _is_experiment_target(target)]
    found: dict[str, tuple[str, ...]] = {}
    for ref, kinds in named:
        if ref and ref != UNPLACED_PROJECT and not _UUID.fullmatch(ref):
            found[ref] = tuple(dict.fromkeys((*found.get(ref, ()), *kinds)))
    # Each kind on its own: a newer experiment Probe refused must not hide the project still to be created.
    return [*found.items(), *((slug, kind) for slug in get_thread_names(str(path or ""), body)
                                if not _UUID.fullmatch(slug) for kind in (PROJECT, EXPERIMENT))]


def get_run_home_scopes(create: dict) -> list[tuple[str, tuple[str, ...]]]:
    """The project and experiment slugs a deferred run's create names for its home (`create_run._home_path`), or
    none when it carries a resolved path or names its home by id."""
    if create.get("path"):
        return []
    named = []
    for field, kinds in (("project", PROJECT), ("experiment", EXPERIMENT)):
        ref = create.get(field)
        if isinstance(ref, str) and not ref.startswith("id:"):
            ref = ref.removeprefix("slug:")
            if ref and not _UUID.fullmatch(ref):
                named.append((ref, kinds))
    return named


def get_note_scopes(note: Any) -> list[tuple[str, tuple[str, ...]]]:
    """The project or experiment slug a queued note change (`NoteChange.to_record`) names for its note, or none when
    it names it by id or names a run (review of #6849 A2)."""
    if not isinstance(note, dict) or note.get("target") not in SCOPE or not isinstance(note.get("ref"), str):
        return []
    ref, prefix = note["ref"], next((p for p in ("id:", "slug:") if note["ref"].startswith(p)), "")
    bare = ref[len(prefix):]
    if prefix == "id:" or not bare or _UUID.fullmatch(bare) or bare == UNPLACED_PROJECT:
        return []
    return [(bare, PROJECT if note["target"] == "project" else EXPERIMENT)]


#: The op kinds whose entity is a `{target, ref}` record, and the field holding it.
_CHANGE_FIELDS = {NOTE_CHANGE: "note", SUB_NOTE_CHANGE: "note", TAG_CHANGE: "tag_change"}


def get_waiter_scopes(op: dict) -> list[tuple[str, tuple[str, ...]]]:
    """``(slug, the create kinds it may name)`` for each slug a queued op names that a create may have made: an
    http write's (`get_named_scopes`), a deferred run's home (`get_run_home_scopes`), a note change's note."""
    create = op.get("create")
    if isinstance(create, dict):
        return get_run_home_scopes(create)
    if op.get("kind") in _CHANGE_FIELDS:
        # A note's or a tag change's entity, as typed: one shape (`target`, `ref`; a run or paper names none).
        return get_note_scopes(op.get(_CHANGE_FIELDS[op["kind"]]))
    return get_named_scopes(op.get("path"), op.get("body"))


def _is_experiment_target(target: Any) -> bool:
    return isinstance(target, dict) and target.get("type") == "experiment" and isinstance(target.get("ref"), str)


def _get_scope_segments(segments: list[str]) -> dict[int, str]:
    """Position -> the project or experiment a `/v1/projects/{P}[/experiments/{E} | /references/{Q}]` path names
    there."""
    if segments[:3] != ["", "v1", "projects"] or len(segments) < 4:
        return {}
    found = {3: segments[3]}
    if len(segments) > 5 and segments[4] in ("experiments", "references"):
        found[5] = segments[5]  # an experiment, or the project a reference names
    return found


def find_queued_create(journal: Journal, slug: str, kinds: tuple[str, ...] = SCOPE) -> str | None:
    """The op id of the create of ``slug`` (one of ``kinds``) that holds its slug in this outbox, or None: the newest
    such create decides (`find_pending_create`). Only a pending create holds it: one landed, refused or set aside
    holds nothing, and the slug is looked up as any slug is (D4; review of #6849 R5-3, R5-5)."""
    found = find_pending_create(journal, slug, kinds)
    return found[0] if found is not None else None


#: Where a create stands while it holds its slug: still to be sent, failed and waiting for its automatic retry, or
#: failing for 7 days and waiting for a person.
PENDING = (CreateStanding.QUEUED, CreateStanding.WAITING, CreateStanding.CAPPED)
#: A dead letter that holds what waits for it: due an automatic retry, or past them and waiting for a person.
_DEAD_PENDING = (CreateStanding.WAITING, CreateStanding.CAPPED)


def find_pending_create(journal: Journal, slug: str, kinds: tuple[str, ...] = SCOPE
                        ) -> tuple[str, CreateStanding] | None:
    """(op id, where it stands) of the newest create of ``slug`` when it is pending (`PENDING`), else None. An entry
    whose op is in neither folder (its append failed) is skipped for an older create."""
    found = _find_newest_create(journal, slug, kinds)
    return (found[0], found[1]) if found is not None and found[1] in PENDING else None


def get_op_standing(journal: Journal, op_id: str) -> CreateStanding | None:
    """Where the queued create ``op_id`` stands now; None once it left both folders (it landed)."""
    standing = _get_standing(journal, op_id)
    return standing[0] if standing is not None else None


def get_held_create_line(journal: Journal, slug: str, kinds: tuple[str, ...] = SCOPE) -> tuple[str, str] | None:
    """``(op id, how it stands)`` for the pending create holding ``slug`` here (`find_pending_create`), said for a
    person: still to be sent, failed and waiting for its automatic retry (review of #6849 R3-4), or failing for 7
    days and waiting for a person (D8). None when no create holds it."""
    found = find_pending_create(journal, slug, kinds)
    if found is None:
        return None
    return found[0], say_standing(*found)


def say_standing(op_id: str, standing: CreateStanding) -> str:
    """How a pending create stands, said for a person."""
    if standing is CreateStanding.QUEUED:
        return f"waits in the outbox to be created (op {op_id})"
    if standing is CreateStanding.CAPPED:
        return f"has failed to be created for 7 days, {_say_capped(op_id)}"
    return f"failed to be created and waits in the outbox for its automatic retry (op {op_id})"


def _say_capped(op_id: str) -> str:
    """What a `CreateStanding.CAPPED` create waits for, said for a person. Never "refused": a capped create is one
    Probe never refused (it would hold nothing, B2), only failed to answer for 7 days."""
    return f"so it waits in the outbox for `probe outbox retry {op_id}` (or `probe outbox discard {op_id}`)"


def get_held_refusal(kind: str, slug: str, op_id: str, standing: CreateStanding) -> str:
    """The line a command exits 1 with when it names ``slug``, held by the pending create ``op_id``."""
    return (f"{kind} {slug} {say_standing(op_id, standing)}. Nothing was done: by its slug this would reach whoever "
            f"holds {slug} now. Run it again once the create lands (`probe outbox status`).")


#: True where a lookup may read a slug held here live: the drain, which binds and settles creates itself, and
#: `probe.init` once it settled its home's create (`runs.settle_held_home`).
_is_held_lookup_live: ContextVar[bool] = ContextVar("probe_held_lookup_live", default=False)


@contextmanager
def skip_held_slug_checks() -> Iterator[None]:
    """Inside it, `refuse_held_slug` lets every lookup through."""
    token = _is_held_lookup_live.set(True)
    try:
        yield
    finally:
        _is_held_lookup_live.reset(token)


def skip_held_slug_checks_in(function: Callable[..., Any]) -> Callable[..., Any]:
    """``function`` runs inside `skip_held_slug_checks`."""

    @functools.wraps(function)
    def call_permitted(*args: Any, **kwargs: Any) -> Any:
        with skip_held_slug_checks():
            return function(*args, **kwargs)

    return call_permitted


def refuse_held_slug(client: Any, slug: Any, kinds: tuple[str, ...]) -> None:
    """The one check every SDK slug lookup makes (`resolve_project`, `resolve_experiment`, `get_scope_by_slug`;
    review of #6849 R4-3): looked up live, a slug whose create is pending here would find whoever holds it now. A
    command (`should_refuse_held_slugs`) raises `errors.WaitsInOutbox` (a write that can queue keeps the slug, bound
    to the create), and in a daemon's jailed child, for a create the daemon's queue holds, `errors.HeldInDaemonOutbox`
    (`handed_creates`). Training code settles it first, as `probe.init` does (`held_creates.settle_held_lookup`,
    R5-8), and never raises. A settled create (landed, refused, set aside) holds nothing: the lookup goes live (R5-5)."""
    journal = getattr(client, "journal", None)
    if journal is None or not isinstance(slug, str) or not slug or _is_held_lookup_live.get():
        return
    found = find_pending_create(journal, slug, kinds)
    should_refuse = getattr(client, "should_refuse_held_slugs", False)
    if found is None:
        if should_refuse:
            from .handed_creates import refuse_handed_create

            refuse_handed_create(slug, kinds)  # a daemon's jailed child: the daemon's queue's creates (R3-2)
        return
    if not should_refuse:
        from .held_creates import settle_held_lookup

        settle_held_lookup(client, journal, slug, kinds)
        return
    kind = get_entry_kind(journal, found[0]) or kinds[0]
    raise errors.WaitsInOutbox(get_held_refusal(kind, slug, *found))


def get_entry_kind(journal: Journal, op_id: str) -> str | None:
    """The kind (project, experiment) of the create ``op_id`` recorded beside the queue."""
    from ..offline.queue import read_mapping

    entry = read_mapping(journal.dir).get(get_op_ref(op_id))
    return str(entry["kind"]) if isinstance(entry, dict) and entry.get("kind") else None


def find_refused_create(journal: Journal, slug: str, kinds: tuple[str, ...] = SCOPE) -> dict | None:
    """The letter of the newest create of ``slug`` from this outbox when Probe refused it (a 4xx), else None."""
    found = _find_newest_create(journal, slug, kinds)
    return found[2] if found is not None and found[1] is CreateStanding.REFUSED else None


def _find_newest_create(journal: Journal, slug: str, kinds: tuple[str, ...]) -> tuple[str, CreateStanding, dict] | None:
    """(op id, where it stands, its letter or {}) of the newest create of ``slug`` still in this outbox, or None
    when the newest one landed or was discarded, or none was queued here."""
    from ..offline.queue import read_mapping

    for key, entry in reversed(list(read_mapping(journal.dir).items())):
        if not key.startswith(REF_PREFIX) or not isinstance(entry, dict) or entry.get("slug") != slug:
            continue
        if entry.get("kind") not in kinds:
            continue
        if entry.get("id") or entry.get("discarded"):
            return None
        op_id = key[len(REF_PREFIX):]
        standing = _get_standing(journal, op_id)
        if standing is not None:
            return (op_id, *standing)
    return None


def _get_standing(journal: Journal, op_id: str, folders: dict | None = None) -> tuple[CreateStanding, dict] | None:
    """Where the op ``op_id`` stands, and its letter ({} while queued); None when it is in neither folder.
    ``folders``: a caller's {queue dir: `load_op_files`}, so many lookups list each queue once (#6959 review 10)."""
    if folders is None:
        folder, name = _find_folder(journal, op_id), None
    else:
        index = folders[str(journal.dir)] = folders.get(str(journal.dir)) or journal.load_op_files()
        folder, name = index.get(op_id, (None, None))
    if folder == "ops":
        return CreateStanding.QUEUED, {}
    if folder != "failed":
        return None
    try:
        letter = json.loads((journal.failed_dir / name if name else next(
            path for path in journal.failed_dir.iterdir() if path.name.endswith(f"-{op_id}.json"))).read_text())
    except (OSError, ValueError, StopIteration):
        return CreateStanding.SET_ASIDE, {}
    return _get_letter_standing(letter)


def _get_letter_standing(letter: Any) -> tuple[CreateStanding, dict]:
    """Where a dead letter's op stands, and the letter ({} when it is no letter)."""
    if not isinstance(letter, dict):
        return CreateStanding.SET_ASIDE, {}
    if letter.get(REFUSED_STATUS_KEY) or letter.get(CREATE_DISCARDED_KEY):
        return CreateStanding.REFUSED, letter
    if letter.get(WAITS_FOR_RUN_KEY) and get_registered_dataset(letter) is not None:
        # A dataset version set aside for its run lands by itself once that run does: it still holds the versions of
        # its dataset queued after it, as a dead-lettered one does (R4-2), or they would become older than it
        # (review of #6884, R67-1). A discarded run's create marks it refused above, which releases them.
        return CreateStanding.WAITING, letter
    if letter.get(KEY_EXPIRED_KEY) or letter.get(WAITS_FOR_RUN_KEY):
        return CreateStanding.SET_ASIDE, letter
    from ..journal.failures.auto_retries import is_capped_letter

    return (CreateStanding.CAPPED if is_capped_letter(letter) else CreateStanding.WAITING), letter


def _find_folder(journal: Journal, op_id: str, folders: tuple[str, ...] = ("ops", "failed")) -> str | None:
    """Which of ``folders`` of this queue holds the op (by file name: `<seq>-<time>-<op id>.json`), or None."""
    suffix = f"-{op_id}.json"
    for folder in folders:
        try:
            if any(name.endswith(suffix) for name in os.listdir(journal.dir / folder)):
                return folder
        except OSError:
            continue
    return None


def stamp_awaited(journal: Journal, op: dict) -> None:
    """At append: a create by slug records itself beside the queue (`CREATES_KEY`, `op:<op id>`), and a write
    naming a slug whose create holds it here binds to that create (`AFTER_KEY`): an http write by its path and
    body, a deferred run's create by the home it names, a note change by its note (`get_waiter_scopes`). No file
    is read for a write that names no slug."""
    from ..offline.queue import update_mapping
    from ....foundation.durable.durable import now_iso

    method, path, body = op.get("method"), op.get("path"), op.get("body")
    after = {get_op_ref(op_id): slug for slug, kinds in get_waiter_scopes(op)
             if (op_id := find_queued_create(journal, slug, kinds)) is not None}
    if after:
        op[AFTER_KEY] = {**(op.get(AFTER_KEY) or {}), **after}
    created = get_created_scope(method, path, body)
    if created is not None:
        op[CREATES_KEY] = created
        update_mapping(journal.dir, get_op_ref(op["op_id"]), {**created, "queued_at": now_iso()})


#: Beside the queue: each dataset's registrations appended to it, oldest first, `{name: [[op file name, op id]]}`
#: (`index_registration_locked`), so a write that waits for them finds them without reading ops/ (review of #6884
#: R23-5: a scan cost 0.26 s per 20k queued ops on the training thread).
REGISTRATIONS_INDEX_NAME = ".registrations.json"


def stamp_read_after(journal: Journal, op: dict) -> None:
    """At append. A registration rides its dataset's lane (`get_dataset_lane`), so the dataset's versions land in
    the order they were made: Probe numbers them as they arrive (review of #6884 R23-1). A write read as of when it
    was made (`get_read_datasets`: a use, or a registration's composition) waits for every registration of those
    datasets queued here before it and still pending (`AFTER_KEY`, `READ_AFTER_KEY`), so the version one makes
    counts though it rides another lane. A registration waits for its own dataset's too, so one dead-lettered and
    due an automatic retry is not overtaken by the next version behind it on the lane (R4-2). Such a use then rides a lane of its run's waiting uses
    (`READ_LANE_PREFIX`), so the run's metrics and close never wait behind those bytes (R1-1). They are found in
    the index beside the queue (`REGISTRATIONS_INDEX_NAME`), one file check each, never by reading ops/ (R23-5)."""
    registered = get_registered_dataset(op)
    if registered is not None:
        op["lane"] = get_dataset_lane(registered)
    refs = [get_op_ref(op_id) for op_id in find_awaited_registrations(journal, op)]
    if not refs:
        return
    op[AFTER_KEY] = {**(op.get(AFTER_KEY) or {}), **dict.fromkeys(refs)}
    op[READ_AFTER_KEY] = refs
    if registered is None:
        op["lane"] = f"{READ_LANE_PREFIX}{op.get('run_ref')}"


def find_awaited_registrations(journal: Journal, op: dict) -> list[str]:
    """The op ids of the queued, still pending registrations ``op`` (``{"method", "path", "body"}``) waits for
    (`stamp_read_after`): those of each dataset it reads as of its time (`get_read_datasets`), and of its own
    dataset's for a registration (R4-2). A live send of it waits for them too (`sender.get_wait_reason`, R4-1). No
    file is read for any other write; one index read for a registration or a use."""
    registered = get_registered_dataset(op)
    names = get_read_datasets(op) | ({registered} if registered is not None else set())
    return _find_queued_registrations(journal, names) if names else []


def index_registration_locked(journal: Journal, op: dict, filename: str) -> None:
    """Under the append lock, once a registration's op file ``filename`` is written in ops/: it joins its dataset's
    list in the index (`REGISTRATIONS_INDEX_NAME`). An entry whose op left both ops/ and failed/ (it landed or was
    discarded) leaves it. Never raises: without the index a later write waits for nothing, as before T9.22."""
    from ....foundation.durable.durable import write_text_atomic

    name = get_registered_dataset(op)
    if name is None or not isinstance(op.get("op_id"), str):
        return
    index: dict[str, list] = {}
    for dataset, entries in _read_registrations_index(journal).items():
        kept = [entry for entry in entries
                if (journal.ops_dir / entry[0]).exists() or (journal.failed_dir / entry[0]).exists()]
        if kept:
            index[dataset] = kept
    index.setdefault(name, []).append([filename, op["op_id"]])
    try:
        write_text_atomic(journal.dir / REGISTRATIONS_INDEX_NAME, json.dumps(index) + "\n", mode=0o600)
    except OSError:
        pass


def _read_registrations_index(journal: Journal) -> dict[str, list[list[str]]]:
    """The index beside the queue (`REGISTRATIONS_INDEX_NAME`), only its well-formed entries; {} without one."""
    try:
        raw = json.loads((journal.dir / REGISTRATIONS_INDEX_NAME).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(raw, dict):
        return {}
    return {name: [entry for entry in entries if isinstance(entry, list) and len(entry) == 2
                   and all(isinstance(part, str) and part and "/" not in part for part in entry)]
            for name, entries in raw.items() if isinstance(name, str) and isinstance(entries, list)}


def _find_queued_registrations(journal: Journal, names: set[str]) -> list[str]:
    """The op ids of the registrations of ``names`` (every dataset's, for `ANY_DATASET`) queued here that are still
    pending (`PENDING`: in ops/, or dead-lettered with no answer and due an automatic retry), from the index."""
    found: list[str] = []
    for name, entries in _read_registrations_index(journal).items():
        if ANY_DATASET not in names and name not in names:
            continue
        for filename, op_id in entries:
            if (journal.ops_dir / filename).exists():
                found.append(op_id)
                continue
            try:
                letter = json.loads((journal.failed_dir / filename).read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if _get_letter_standing(letter)[0] in _DEAD_PENDING:
                found.append(op_id)
    return found


def _release_reads(journal: Journal, op: dict, after: dict) -> None:
    """Before a write read as of its time is sent (`READ_AFTER_KEY`): raises `OfflineRunNotCreated` while a
    registration it waits for is pending (`PENDING`: queued, or dead-lettered with no answer and due an automatic
    retry; it waits, uncharged, as every order-only waiter does; review of #6884 R23-4; or set aside waiting for its
    run, which lands it by itself, R67-1). One that landed, was refused, otherwise set aside or discarded leaves its
    `AFTER_KEY`, never setting the write aside: it reads as of its own time. A use a lane move took into a credential queue looks in the outbox root too, where its registration
    stayed (`move_lane` moves by run, R23-6)."""
    for ref, op_id, standing, letter in _iter_reads(journal, op, after):
        if standing in PENDING:
            raise errors.OfflineRunNotCreated(f"this write {_say_read_wait(op_id, standing, letter)}")
        after.pop(ref)
    if isinstance(reads := op.get(READ_AFTER_KEY), list) and not any(ref in after for ref in reads):
        op.pop(READ_AFTER_KEY, None)


def get_read_waits(journal: Journal, op: dict, folders: dict | None = None) -> list[tuple[str, CreateStanding, str]]:
    """(op id, where it stands, why) of each registration queued ``op`` reads as of its time and still waits for
    (`_release_reads`, `PENDING`), for `probe outbox status` to name (#24); ``folders``: as `_get_standing`."""
    after = op.get(AFTER_KEY)
    return [(op_id, standing, _say_read_wait(op_id, standing, letter))
            for _, op_id, standing, letter in _iter_reads(journal, op, after if isinstance(after, dict) else {}, folders)
            if standing in PENDING]


def _iter_reads(journal: Journal, op: dict, after: dict, folders: dict | None = None):
    """(ref, op id, standing, letter) of each registration ``op`` reads as of its time that ``after`` still holds."""
    reads = op.get(READ_AFTER_KEY)
    for ref in list(reads) if isinstance(reads, list) else ():
        if ref in after:
            op_id = str(ref)[len(REF_PREFIX):]
            yield (ref, op_id, *_get_read_standing(journal, op_id, folders))


def _say_read_wait(op_id: str, standing: CreateStanding, letter: dict) -> str:
    """Why a write read as of its time waits for pending registration ``op_id`` (``letter``: its dead letter)."""
    where = ("waits in the outbox" if standing is CreateStanding.QUEUED
             else "is set aside until its run lands in Probe" if letter.get(WAITS_FOR_RUN_KEY)
             else f"has failed for 7 days, {_say_capped(op_id)}" if standing is CreateStanding.CAPPED
             else "is retried from the outbox")
    return f"reads a dataset as of when it was made; registration op {op_id} of it {where}: it is sent after it"


def _get_read_standing(journal: Journal, op_id: str, folders: dict | None = None) -> tuple[CreateStanding | None, dict]:
    """Where registration ``op_id`` stands in ``journal``, else in the outbox root it is a credential queue of, and
    its letter ({} while queued or found nowhere). ``folders``: as `_get_standing`."""
    standing = _get_standing(journal, op_id, folders)
    root = getattr(journal, "outbox_root", journal.dir)
    if standing is None and root != journal.dir:
        from ..journal.journal import Journal

        standing = _get_standing(Journal(root), op_id, folders)
    return standing if standing is not None else (None, {})


def refuse_refused_slugs(journal: Journal, op: dict) -> None:
    """At append, for a command's write Probe did not answer: raise `errors.CreateRefused` when a slug it names is
    one whose newest create from this outbox Probe refused (review of #6849 E2). Queued, it would be sent by the
    slug to whoever holds it; online the lookup answers instead (D)."""
    for slug, kinds in get_waiter_scopes(op):
        letter = find_refused_create(journal, slug, kinds)
        if letter is None:
            continue
        raise_refused_create(letter, slug, "this write was not queued")


def raise_refused_create(letter: dict, slug: str, outcome: str) -> NoReturn:
    """`errors.CreateRefused` for a write or lookup naming ``slug``, whose create from this outbox Probe refused
    (``letter``); ``outcome``: what was not done. Points at the refused op, never at an id (R3-3)."""
    kind = (letter.get(CREATES_KEY) or {}).get("kind") or "project"
    status = letter.get(REFUSED_STATUS_KEY)
    op_id = letter.get("op_id")
    if status == 409:
        # Never "name it by id": the only grpo-math id Alice can look up is the other person's (R3-3).
        raise errors.CreateRefused(
            f"the create of {kind} {slug} was refused because the name is taken (op {op_id}): {slug} is someone "
            f"else's {kind}, so {outcome}. To write to yours, create it under another slug; "
            f"`probe outbox discard {op_id}` drops the refused create.")
    raise errors.CreateRefused(
        f"the create of {kind} {slug} was refused (Probe answered {status}; op {op_id}), so {outcome}: by the slug "
        f"it would reach whoever holds {slug} now. `probe outbox retry {op_id}` sends it again; "
        f"`probe outbox discard {op_id}` drops it.")


def bind_awaited(journal: Journal, op: dict, client: Any = None, *, is_run_create: bool = False) -> None:
    """Before an op that waits for earlier ones is sent: each slug it names becomes the id its create made, and
    that ref leaves its `AFTER_KEY` (kept so, the op no longer needs the entry). Raises `OfflineRunNotCreated`
    while such an op is queued or dead-lettered with no answer (the op waits, uncharged; B2), and
    `RunNeverCreated` once it was refused, set aside, discarded or lost (the op is set aside with it, and comes
    back when it lands). A run's create (``is_run_create``) whose create was refused as taken goes to the slug
    live instead (`_take_live_home`), as does one whose experiment create was settled as taken (R9-1): a run is
    never set aside for its home's create."""
    from ..offline.queue import read_mapping

    after = op.get(AFTER_KEY)
    if not isinstance(after, dict) or not after:
        return
    _release_reads(journal, op, after)
    mapping = read_mapping(journal.dir)
    for ref, slug in list(after.items()):
        entry = mapping.get(ref) if isinstance(mapping.get(ref), dict) else {}
        if entry.get("id"):
            if isinstance(slug, str) and slug:
                _bind_slug(op, slug, str(entry["id"]), str(entry.get("kind") or ""))
            after.pop(ref)
            continue
        if (is_run_create and entry.get(WAS_SLUG_TAKEN_KEY) and entry.get("kind") in EXPERIMENT
                and not entry.get("discarded") and isinstance(slug, str) and slug):
            # Settled as someone else's by an earlier run of this chain: this run goes there too, by the slug (R9-1).
            _add_home_note(op, get_taken_experiment_note(slug))
            after.pop(ref)
            continue
        if is_run_create and not entry.get("discarded") and _take_live_home(journal, op, ref, entry, slug):
            after.pop(ref)
            continue
        _raise_unless_made(journal, ref, entry, slug)
    if not after:
        op.pop(AFTER_KEY, None)


def get_session_home_wait(session_id: str) -> str:
    """What a run waiting for its chat's project waits for, in words (the hold, `probe outbox status`)."""
    return f"the chat's project of session {session_id}"


#: On a run's create: what happened to its home on the way (`_take_live_home`), kept in its entry once it lands.
HOME_NOTES_KEY = "home_notes"
#: On a run's create: the experiment create (`op:<id>`) `_take_live_home` sent live with it, settled when it lands
#: (R6-6).
MADE_CREATE_KEY = "made_create"
#: On a run's create: the id of that experiment when its own create in `create_run._home_path` answered 2xx (made
#: by this run, so its landing keeps the id); never set from a read, nor on a 409 (R7-1, R8-1).
MADE_EXPERIMENT_KEY = "made_experiment_id"
#: On a settled create's entry: Probe already had its slug (someone else's), so it has no id here (R7-1).
WAS_SLUG_TAKEN_KEY = "was_slug_taken"


def get_taken_experiment_note(slug: Any) -> str:
    """A run's `home_notes` line: experiment ``slug`` was someone else's, not made by its queued create (R7-1)."""
    return (f"experiment {slug} already existed too (not made by this run); the writes you queued for it go only "
            "if another queued run of yours made it, else they stay set aside")


def _add_home_note(op: dict, note: str) -> None:
    """``note`` on the run's create ``op``, once."""
    create = op.get("create")
    if isinstance(create, dict) and note not in (create.get(HOME_NOTES_KEY) or []):
        create[HOME_NOTES_KEY] = [*(create.get(HOME_NOTES_KEY) or []), note]


def say_home_notes(entry: dict) -> None:
    """A landed run's `home_notes`, on stderr: once, by the landing watch (`deferred._watch_for_landing`) while the
    job is still alive (review of #6849 R6-1). Never raises."""
    import sys

    for note in entry.get(HOME_NOTES_KEY) or []:
        try:
            print(f"probe: run {entry.get('id')}: {note}", file=sys.stderr, flush=True)
        except (OSError, ValueError):
            return


def get_current_home_notes(entry: Any) -> list[str]:
    """A landed run's `home_notes` while they are news: for `SETTLED_ENTRY_SECONDS` after it landed (its
    `synced_at`), as long as a settled create's own entry is kept; none after, or without a landing time (R7-4)."""
    from datetime import datetime

    if not isinstance(entry, dict) or not entry.get(HOME_NOTES_KEY):
        return []
    try:
        landed = datetime.fromisoformat(str(entry.get("synced_at"))).timestamp()
    except (TypeError, ValueError):
        return []
    return list(entry[HOME_NOTES_KEY]) if time.time() - landed <= SETTLED_ENTRY_SECONDS else []


def settle_made_create(journal: Journal, ref: str, created_id: str | None) -> None:
    """The experiment create ``ref`` is settled by the run that waited for it (`_take_live_home`, R6-6): its
    set-aside letter leaves `failed/` as a landed one does (no retry 409s). Made by that run (``created_id``): its
    id is kept for the writes bound to it, and what waited for it comes back. Someone else's (None, R7-1): no id,
    and what waited for it stays set aside, never sent by the slug to theirs. Best effort: the run landed."""
    from .op_handlers.create_run import _move_back_letters_waiting_for

    settle_entry(journal, ref, {"id": str(created_id)} if created_id else {WAS_SLUG_TAKEN_KEY: True})
    try:
        journal.discard_failed_counts(ref[len(REF_PREFIX):], should_set_aside_waiters=False)
    except OSError:
        pass
    if created_id:
        _move_back_letters_waiting_for(journal, ref)


def _take_live_home(journal: Journal, op: dict, ref: str, entry: dict, slug: Any) -> bool:
    """Whether a run's create waiting for ``ref`` goes to its slug live: that create was refused because the slug is
    taken (409), itself or through the create it waited for (an experiment set aside with its project). The slug is
    then the team's existing one, where online init puts the run; losing the run is worse (review of #6849 R5-1).
    Says so on the run's create. A discarded create and any other refusal keep the run set aside."""
    root = _find_taken_root(journal, ref)
    create = op.get("create")
    if root is None or not isinstance(slug, str) or not slug or not isinstance(create, dict):
        return False
    # An experiment set aside only with its project's: it exists once the run lands, so its own create is settled
    # then (`settle_made_create`, R6-6), never left for a retry that 409s. Made by the run only when Probe answers
    # its own create 2xx (`create_run._home_path`, R8-1); an existing one keeps its question (first write wins).
    is_chained = entry.get("kind") == "experiment" and root.get("op_id") != ref[len(REF_PREFIX):]
    if entry.get("kind") == "experiment" and create.get("question") is None:
        # As online init with `question=`: the experiment its queued create would have made is made live.
        standing = _get_standing(journal, ref[len(REF_PREFIX):])
        body = (standing[1].get("body") if standing else None) or {}
        if isinstance(body.get("question"), str):
            create["question"] = body["question"]
            if isinstance(body.get("name"), str):
                create.setdefault("experiment_name", body["name"])
    if is_chained:
        create[MADE_CREATE_KEY] = ref
    made = f", in experiment {slug}" if is_chained else ""
    taken = root.get(CREATES_KEY) or {}
    head = f"{taken.get('kind') or 'project'} {taken.get('slug') or slug} already existed; "
    note = (f"{head}this run went into it{made}; your queued create was refused (op {root.get('op_id')}; "
            f"`probe outbox discard {root.get('op_id')}` drops it)")
    # One line per taken root, whichever of its refs (the project's, the experiment's) came first.
    create[HOME_NOTES_KEY] = [*(n for n in create.get(HOME_NOTES_KEY) or [] if not n.startswith(head)), note]
    return True


def _find_taken_root(journal: Journal, ref: str) -> dict | None:
    """The letter of the create refused as taken (409) that set ``ref``'s create aside: that create, or the one it
    waited for, and so on. None for any other standing, or a discarded one."""
    seen: set[str] = set()
    while ref.startswith(REF_PREFIX) and ref not in seen:
        seen.add(ref)
        standing = _get_standing(journal, ref[len(REF_PREFIX):])
        if standing is None or standing[1].get(CREATE_DISCARDED_KEY):
            return None
        state, letter = standing
        if state is CreateStanding.REFUSED:
            return letter if letter.get(REFUSED_STATUS_KEY) == 409 else None
        if state is not CreateStanding.SET_ASIDE:
            return None
        ref = str(letter.get(WAITS_FOR_RUN_KEY) or "")
    return None


def _raise_unless_made(journal: Journal, ref: str, entry: dict, slug: Any) -> None:
    """Why the op ``ref`` names has made nothing to bind to, raised; returns when an order-only op was delivered."""
    from .op_handlers.create_run import RunNeverCreated

    what = f"{entry.get('kind') or 'the write'} {slug}" if slug else f"op {ref[len(REF_PREFIX):]}"
    tail = "This write is set aside with it; it is sent once that lands (`probe outbox retry` it)."
    if entry.get("discarded"):
        raise RunNeverCreated(f"{what} {_NEVER_MADE}: it was discarded (`probe outbox discard`). {tail}", ref,
                              is_discarded=True)
    standing = _get_standing(journal, ref[len(REF_PREFIX):])
    if standing is None and entry.get(WAS_SLUG_TAKEN_KEY):
        # Settled with a run that went into someone else's (R7-1): by the slug this write would reach theirs.
        raise RunNeverCreated(f"{what} {_NEVER_MADE} from this outbox: Probe already had it (someone else's; a run "
                              "of yours went into it). This write is kept here for a person: send it again by id, or "
                              "discard it.", ref)
    if standing is None:
        if slug:
            # Neither queued, set aside nor landed here (moved with another queue): never bound to whoever has the
            # slug. A landed create's entry is kept while this waits (`settle_entry`), so this is no landing.
            raise RunNeverCreated(f"{what} {_NEVER_MADE} from this outbox: its create is gone from it, so this "
                                  "write cannot tell what it would name. It is kept here for a person: send it "
                                  "again by id, or discard it.", ref)
        return
    state, letter = standing
    if state in PENDING:
        # Dead-lettered with no answer is no refusal: the automatic retry sends it, and this waits (B2); failing for 7
        # days, a person's `probe outbox retry` does.
        where = ("waits in the outbox" if state is CreateStanding.QUEUED
                 else f"has failed to be created for 7 days, {_say_capped(ref[len(REF_PREFIX):])}"
                 if state is CreateStanding.CAPPED else "is retried from the outbox")
        raise errors.OfflineRunNotCreated(f"this write names {what}, which {where}: it is sent after it")
    refusal = str(letter.get("last_error") or "refused").split(f". {tail}")[0]  # a chain's own refusal, said once
    how = "refused" if state is CreateStanding.REFUSED else "set aside"
    raise RunNeverCreated(f"{what} {_NEVER_MADE}: it was {how} "
                          f"({refusal}). {tail}", ref)


def _bind_slug(op: dict, slug: str, created_id: str, kind: str) -> None:
    """``slug`` -> ``created_id`` where the op names a project or experiment: its path segments, body fields, relation
    ends and decision targets; a deferred run's create, its project (as `id:<uuid>`, which `_home_path` reads and
    never creates). An experiment it names stays its slug: one namespace, held by the create that landed."""
    create = op.get("create")
    if isinstance(create, dict):
        if kind == "project" and str(create.get("project") or "").removeprefix("slug:") == slug:
            create["project"] = f"id:{created_id}"
        return
    field = _CHANGE_FIELDS.get(op.get("kind"))
    note = op.get(field) if field else None
    if isinstance(note, dict):
        if note.get("target") == kind and get_note_scopes(note)[:1] == [(slug, PROJECT if kind == "project"
                                                                            else EXPERIMENT)]:
            op[field] = {**note, "ref": f"id:{created_id}"}  # read as an id at drain, never a slug lookup (A2)
        return
    path = str(op.get("path") or "")
    bare, mark, query = path.partition("?")
    segments = bare.split("/")
    for position, ref in _get_scope_segments(segments).items():
        if ref == slug:
            segments[position] = created_id
    op["path"] = "/".join(segments) + mark + query
    body = op.get("body")
    if not isinstance(body, dict):
        return
    fields = next((names for pattern, names in SCOPE_BODY_FIELDS if pattern.match(bare)), ())
    bound = {field: created_id for field in fields if body.get(field) == slug}
    if bare == RELATIONS_PATH:
        bound.update({f"{side}_id": created_id for side in _RELATION_ENDS
                      if body.get(f"{side}_type") == "project" and body.get(f"{side}_id") == slug})
    if _DECISIONS.match(bare) and isinstance(body.get("targets"), list):
        bound["targets"] = [{**target, "ref": created_id} if _is_experiment_target(target) and target["ref"] == slug
                            else target for target in body["targets"]]
    if bound:
        op["body"] = {**body, **bound}


def record_landing(journal: Journal, client: Any, op: dict, response: Any) -> None:
    """After an op others may wait for landed: a create's id is recorded (from its answer; a replay whose body the
    server elided is looked up by its slug, which the replay proves is this create's), then what waits for it
    and was set aside comes back (`_move_back_letters_waiting_for`)."""
    from .op_handlers.create_run import _move_back_letters_waiting_for

    created = op.get(CREATES_KEY)
    if not isinstance(created, dict) and op.get("kind") not in ORDER_ONLY_KINDS:
        return
    ref = get_op_ref(str(op.get("op_id")))
    if isinstance(created, dict):
        record_created(journal, ref, _get_answer_id(response) or _fetch_scope_id(client, str(created.get("slug"))))
    _move_back_letters_waiting_for(journal, ref)


def record_created(journal: Journal, ref: str, created_id: str) -> None:
    """Keep the id a queued create made, for the writes bound to it (`bind_awaited`)."""
    settle_entry(journal, ref, {"id": str(created_id)})


def settle_entry(journal: Journal, key: str, fields: dict) -> None:
    """Merge ``fields`` (an id, or `discarded`) into a queued op's entry beside the queue and stamp when it settled;
    entries settled over `SETTLED_ENTRY_SECONDS` ago are pruned in the same write (review E, G), unless an op still
    names one (review of #6849 C2: a write that has not bound yet needs its id however long ago it landed). A
    run's entry (no `op:` prefix) is kept as it is."""
    from ..offline.offline import MANIFEST_LOCK_NAME
    from ..offline.queue import MAPPING_NAME, read_mapping
    from ....foundation.durable.durable import file_lock, write_text_atomic

    now = time.time()
    with file_lock(journal.dir / MANIFEST_LOCK_NAME):
        mapping = read_mapping(journal.dir)
        entry = mapping.get(key) if isinstance(mapping.get(key), dict) else {}
        mapping[key] = {**entry, **fields, **({"settled_at": now} if key.startswith(REF_PREFIX) else {})}
        old = {name for name, value in mapping.items()
               if name.startswith(REF_PREFIX) and isinstance(value, dict)
               and isinstance(value.get("settled_at"), (int, float))
               and now - value["settled_at"] > SETTLED_ENTRY_SECONDS}
        for name in old - _find_named_refs(journal, old):
            mapping.pop(name)
        write_text_atomic(journal.dir / MAPPING_NAME, json.dumps(mapping, indent=2) + "\n", mode=0o600)


def _find_named_refs(journal: Journal, refs: set[str]) -> set[str]:
    """Which of ``refs`` an op in ops/ or a letter in failed/ still names (its `after`, or `waits_for_run`). Read
    only when an entry is old enough to prune, so a settle with nothing to prune reads no op."""
    named: set[str] = set()
    for folder in (journal.ops_dir, journal.failed_dir) if refs else ():
        try:
            paths = [entry.path for entry in os.scandir(folder) if entry.name.endswith(".json")]
        except OSError:
            continue
        for path in paths:
            try:
                text = open(path, encoding="utf-8").read()
            except OSError:
                continue
            named |= {ref for ref in refs - named if f'"{ref}"' in text}
            if named == refs:
                return named
    return named


def _get_answer_id(response: Any) -> str | None:
    answer = response
    if hasattr(response, "json"):
        try:
            answer = response.json()
        except ValueError:
            return None
    return str(answer["id"]) if isinstance(answer, dict) and answer.get("id") else None


def _fetch_scope_id(client: Any, slug: str) -> str:
    """The id a landed create's slug names now; raises while Probe does not answer (the create is resent and
    replayed, never written twice)."""
    row = client.get_scope_by_slug(slug)
    return str(row["id"])


def set_aside_waiters(journal: Journal, discarded: list[dict]) -> None:
    """A person discarded these letters (L-f): each that others wait for (a run's create, a queued project,
    experiment or manifest) is recorded discarded, and the letters waiting for it are set aside for good
    (`CREATE_DISCARDED_KEY`), never held in the queue for a create that will not come. Under the append lock."""
    from ..offline.offline import CREATE_KINDS, local_ref
    from ....foundation.durable.durable import file_lock, write_text_atomic
    from .op_handlers.create_run import _read_letters
    from ...artifact.storage_handlers import multipart

    def get_refs(ops: list[dict]) -> dict[str, str]:
        """Ref -> mapping key of each op others may wait for."""
        refs: dict[str, str] = {}
        for op in ops:
            create = op.get("create")
            if op.get("kind") in CREATE_KINDS and isinstance(create, dict) and create.get("creation_key"):
                refs[local_ref(str(create["creation_key"]))] = str(create["creation_key"])
            elif isinstance(op.get(CREATES_KEY), dict) or op.get("kind") in ORDER_ONLY_KINDS:
                refs[get_op_ref(str(op.get("op_id")))] = get_op_ref(str(op.get("op_id")))
        return refs

    def mark(queue: Journal, refs: dict[str, str]) -> list[dict]:
        """Set aside for good ``queue``'s letters waiting for ``refs``: the ordinary ones marked, returned."""
        marked = []
        for name, (*_rest, waits) in list(_read_letters(queue).items()):
            if waits not in refs:
                continue
            path = queue.failed_dir / name
            try:
                letter = json.loads(path.read_text())
            except (OSError, ValueError):
                continue
            if isinstance(letter, dict) and not letter.get(CREATE_DISCARDED_KEY):
                letter[CREATE_DISCARDED_KEY] = True
                write_text_atomic(path, json.dumps(letter, indent=2) + "\n", mode=0o600)
                marked.append(letter)
        for path, letter in multipart.list_letters_waiting_for_run(queue):
            if letter.get(WAITS_FOR_RUN_KEY) in refs and not letter.get(CREATE_DISCARDED_KEY):
                letter[CREATE_DISCARDED_KEY] = True  # its kept copy goes at the next gc (#6897 F1)
                write_text_atomic(path, json.dumps(letter, indent=2) + "\n", mode=0o600)
        return marked

    refs = get_refs(discarded)
    while refs:
        for key in refs.values():
            settle_entry(journal, key, {"discarded": True})
        marked = mark(journal, refs)
        # A run token's writes wait in its credential queue for a create left here (`move_lane`, #6897 L3). Each
        # under its own append lock, taken after this one's, as `move_lane` does.
        for child in journal.namespaces()[1:]:
            with file_lock(child.append_lock):
                marked += mark(child, refs)
        refs = get_refs(marked)  # a create set aside for good makes nothing: what waits for it goes too

