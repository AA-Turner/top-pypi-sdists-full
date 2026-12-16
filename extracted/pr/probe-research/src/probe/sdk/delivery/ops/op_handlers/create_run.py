"""CreateRunHandler (OpHandler): deliver an offline run's create under its on_conflict policy and record local key -> server id."""

from __future__ import annotations

import hashlib
import json
import os
import re
import time
from pathlib import Path
from typing import TYPE_CHECKING, Any

from .... import errors
from .....foundation.durable.durable import write_text_atomic
from .....foundation.safe_warn import safe_warn as _diagnostics
from probe.sdk.routes import WriteOp, is_foreign_run, path_for

if TYPE_CHECKING:
    from ....client.client import Client
    from ...journal.journal import Journal


# -- the drain's half (called from journal._execute) ----------------------------
#: How long a key the server had no run for is left before it is asked again (T9.8, E8).
LOOKUP_RECHECK_SECONDS = 30.0
#: (queue, key) -> when the server last answered "no run yet" (monotonic), for this process.
_LOOKED_UP: dict[tuple[str, str], float] = {}
#: (queue, key) the server last answered has no run (404), as against not answering: a refused create's writes go
#: aside only once Probe says its run does not exist (a create out of 5xx retries may have landed).
_ANSWERED_NO_RUN: set[tuple[str, str]] = set()
#: queue -> {failed/ file name: (its inode, run_ref, is a create, last_error, the run it waits for)}: each letter
#: is read once (again only once rewritten), not once per later write (R2-H2: a rescan per write was O(n^2), 0.61 s a
#: scan at 5,000 letters). The inode comes with the directory listing (no `stat`: 16.5 ms a lookup at 5,000 letters,
#: L-d) and changes on every atomic rewrite.
_LETTERS_READ: dict[str, dict[str, tuple[int, str, bool, str, str | None]]] = {}
#: Where a refused deferred run's writes say why.
NEVER_CREATED = "was never created: its create was refused"


class RunNeverCreated(errors.ValidationError):
    """A write (or a child's create) set aside because what it needs was refused or discarded: a deferred run
    (``waits_for_run`` its `local:` ref), or a queued project, experiment or manifest (`op:<op id>`, `ops/awaited.py`).
    The drain stamps the ref on the letter (`WAITS_FOR_RUN_KEY`) so its landing brings it back; ``is_discarded``
    (a person dropped it) sets the letter aside for good (`CREATE_DISCARDED_KEY`)."""

    def __init__(self, message: str, waits_for_run: str, *, is_discarded: bool = False):
        super().__init__(message, status=422)
        self.waits_for_run = waits_for_run
        self.is_create_discarded = is_discarded
#: A deferred run's whole ref, `local:<creation_key>` (uuid4 hex), in a field that names a run.
_LOCAL_RUN_REF = re.compile(r"local:[0-9a-f]{32}")


def bind_local_refs(journal: Journal, op: dict, client: Client | None = None) -> None:
    """Rewrite ``local:<key>`` to the run's server id in the op's path, body and upload
    anchor. ``run_ref`` keeps the key (the run's lane identity). With ``client``, a key this
    outbox queue has no id for is asked of the server (another node's queue made the run); a
    run token may not ask, so it takes the id recorded beside this outbox's credential queues, and only its own
    run's (another launch's writes in root wait for that launch's token holder)."""
    ref = str(op.get("run_ref") or "")
    key = ref[len(LOCAL_PREFIX) :]
    # The run the bearer may write, when it is a run token (the one it sends, not the `token` setting a team key
    # may outrank: #6859 round 7 low).
    own = client.settings.get_bearer_run_id() if client is not None else None
    entry = read_mapping(journal.dir).get(key)
    if own and entry and entry.get("id") and is_foreign_run(own, entry["id"]):
        entry = None  # root's id for another launch's run (a login drain wrote it): those writes wait for its holder
    is_outbox = read_manifest(journal.dir) is None  # the outbox itself (T9.8), not a `probe sync` folder
    if (not entry or not entry.get("id")) and is_outbox:
        if own:
            # A Ray worker's (E9): `take_run_token` recorded the id beside its token's queue, never root's (that
            # would re-bind tokenless workers' handles, #6859 R5-M3); the creation-key route 404s a run token. Only
            # this token's own run: another launch's id is refused as a foreign run and dead-lettered (R6-H1), so
            # that launch's writes wait in root for its own token holder.
            entry = next((found for queue in credential_queue_dirs(journal.outbox_root)
                          if (found := read_mapping(queue).get(key)) and found.get("id")
                          and not is_foreign_run(own, found["id"])),
                         None)
        elif client is not None:
            entry = _fetch_created_run(journal, client, key)
        if not entry or not entry.get("id"):
            _raise_if_create_refused(journal, client, ref, "This write is set aside with it")
    if not entry or not entry.get("id"):
        raise errors.OfflineRunNotCreated(
            f"offline run {ref} is not on the server yet: its create has not been "
            "delivered (still queued, or refused: its own error says why and names the "
            "fix). `probe sync --list` shows it.", waits_for=ref
        )
    run_id = str(entry["id"])
    if isinstance(op.get("path"), str):
        op["path"] = op["path"].replace(ref, run_id)
    if op.get("body") is not None:
        op["body"] = _bind_run_fields(journal, client, _replace(op["body"], ref, run_id), entry.get("parent"))
    upload = op.get("upload")
    if isinstance(upload, dict) and upload.get("anchor_id") == ref:
        upload["anchor_id"] = run_id
    if entry.get(HOME_MARKS_KEY):
        # A waiting run's metadata write keeps the marks its bound create carried (daemon-files-runs D19).
        keep_home_marks(op, entry[HOME_MARKS_KEY])


def _raise_if_create_refused(journal: Journal, client: Client | None, ref: str, what: str) -> None:
    """A deferred run whose own create is a dead letter (refused: a parent or home that does not exist) is never
    created by waiting, so what names it goes aside with it, naming that cause, instead of waiting for good and
    asking the server each time; `deliver_create` requeues it once the create lands. Only once Probe answered that
    no run has its key (`_fetch_created_run`, asked first): a create out of 5xx retries may have landed. Outbox
    only: a `probe sync` folder keeps its writes, since `--project` refiles its create."""
    is_discarded = bool((read_mapping(journal.dir).get(ref[len(LOCAL_PREFIX) :]) or {}).get("discarded"))
    cause = DISCARDED_CAUSE if is_discarded else _find_refused_create(journal, ref)
    if cause is None:
        return
    if client is not None and (str(journal.dir), ref[len(LOCAL_PREFIX) :]) not in _ANSWERED_NO_RUN:
        return  # Probe has not said the run does not exist: the caller waits
    never = DISCARDED if is_discarded else NEVER_CREATED
    raise RunNeverCreated(f"run {ref} {never} ({cause}). {what}.", ref, is_discarded=is_discarded)


#: Where a write whose run's create a person discarded says why (L-f): set aside for good, not waiting.
DISCARDED = "was never created: its create was discarded"
DISCARDED_CAUSE = "`probe outbox discard`"


def _find_refused_create(journal: Journal, ref: str) -> str | None:
    """The cause of ``ref``'s create in failed/, or None."""
    letters = _read_letters(journal).values()
    return next((error or "refused" for _t, run_ref, is_create, error, _w in letters if is_create and run_ref == ref),
                None)


def _move_back_letters_waiting_for(journal: Journal, ref: str) -> None:
    """``ref`` landed (its create retried, M1): every letter set aside waiting for it (`WAITS_FOR_RUN_KEY`) goes back
    to the queue now, in order, whatever run it is for: its own writes, a child's create (whose landing then brings
    its own writes), a write naming it. Not at auto-retry's backoff (up to 24 h). Best effort: the create landed."""
    try:
        if read_manifest(journal.dir) is None and (
            any(waits == ref for *_rest, waits in _read_letters(journal).values())
            or any(op.get(WAITS_FOR_RUN_KEY) == ref for _path, op in list_letters_waiting_for_run(journal))
        ):
            journal.retry_failed(waits_for_run=ref, should_restart_clock=True)  # what they were refused for is gone
    except OSError:
        pass  # auto-retry still brings them


def _read_letters(journal: Journal) -> dict[str, tuple[int, str, bool, str, str | None]]:
    """failed/'s letters as (inode, run_ref, is a create, last_error, waits for run), reading only those not read
    as they are now: a name gone (retried, discarded) is dropped, a new or rewritten one read."""
    try:
        with os.scandir(journal.failed_dir) as entries:
            stamps = {e.name: e.inode() for e in entries if e.name.endswith(".json")}
    except OSError:
        return {}
    read = _LETTERS_READ.setdefault(str(journal.dir), {})
    for gone in read.keys() - stamps.keys():
        read.pop(gone, None)
    for name, stamp in stamps.items():
        if name in read and read[name][0] == stamp:
            continue
        try:
            op = json.loads((journal.failed_dir / name).read_text())
        except (OSError, ValueError):
            read.pop(name, None)
            continue  # read again next time
        if isinstance(op, dict):
            waits = op.get(WAITS_FOR_RUN_KEY)
            read[name] = (stamp, str(op.get("run_ref")), op.get("kind") in CREATE_KINDS, str(op.get("last_error") or ""),
                          waits if isinstance(waits, str) else None)
    return read


def _bind_run_fields(journal: Journal, client: Client | None, body: Any, parent: dict | None = None) -> Any:
    """``body`` with the fields that name ANOTHER run (a child's `parent_run_id`, a fork's `foreign_keys.fork_of`)
    bound to that run's id: a deferred run's `local:<key>`, or the parent ref a deferred child was opened under
    (``parent``: ``{"ref", "id"}``, recorded when its create was delivered; a slug, D4). Free text (a log line, a
    config value, a note) is never read as a run. Raises OfflineRunNotCreated while a named run has no id."""
    if not isinstance(body, dict):
        return body
    out = dict(body)
    if isinstance(out.get("parent_run_id"), str):
        out["parent_run_id"] = _bind_run_ref(journal, client, out["parent_run_id"], parent)
    keys = out.get("foreign_keys")
    if isinstance(keys, dict) and isinstance(keys.get("fork_of"), str):
        out["foreign_keys"] = {**keys, "fork_of": _bind_run_ref(journal, client, keys["fork_of"], parent)}
    return out


def _bind_run_ref(journal: Journal, client: Client | None, ref: str, parent: dict | None = None) -> str:
    """The server id of the run ``ref`` names, when it is a deferred run's `local:<key>` or the recorded parent ref;
    any other ref as it is. Raises OfflineRunNotCreated while that `local:` run has no id: the op waits for it."""
    if parent and parent.get("id") and ref == parent.get("ref"):
        return str(parent["id"])
    if not _LOCAL_RUN_REF.fullmatch(ref):
        return ref
    key = ref[len(LOCAL_PREFIX) :]
    entry = read_mapping(journal.dir).get(key)
    if (not entry or not entry.get("id")) and client is not None:
        entry = _fetch_created_run(journal, client, key)
    if (not entry or not entry.get("id")) and read_manifest(journal.dir) is None:
        # A child of a refused deferred run, or a write naming one, never waits for it either.
        _raise_if_create_refused(journal, client, ref, "What names it is set aside with it")
    if not entry or not entry.get("id"):
        raise errors.OfflineRunNotCreated(
            f"this write names run {ref}, which is not on the server yet: it waits for that run's create", waits_for=ref
        )
    return str(entry["id"])


def _fetch_created_run(journal: Journal, client: Client, key: str) -> dict | None:
    """The run a create under ``key`` made, asked of the server at most once per `LOOKUP_RECHECK_SECONDS` while
    it has none, and recorded beside the queue. A rank on another node holds `local:<key>` from rank 0's broadcast
    and no copy of the queue whose create made it (E8). Any failure reads as "not yet": the op waits, uncharged."""
    asked = (str(journal.dir), key)
    last = _LOOKED_UP.get(asked)
    if last is not None and time.monotonic() - last < LOOKUP_RECHECK_SECONDS:
        return None
    try:
        row = client.transport.get(f"/v1/runs/by-creation-key/{key}")
    except errors.NotFoundError:
        row = None  # Probe answered: no run has this key
    except errors.RosError:
        _LOOKED_UP[asked] = time.monotonic()
        return None
    run_id = row.get("id") if isinstance(row, dict) else None
    if not run_id:
        _LOOKED_UP[asked] = time.monotonic()
        _ANSWERED_NO_RUN.add(asked)
        return None
    _LOOKED_UP.pop(asked, None)
    _ANSWERED_NO_RUN.discard(asked)
    _write_mapping(journal.dir, key, str(run_id), via="lookup")
    return {"id": str(run_id)}


def _replace(value: Any, old: str, new: str) -> Any:
    if isinstance(value, str):
        return value.replace(old, new) if old in value else value
    if isinstance(value, list):
        return [_replace(v, old, new) for v in value]
    if isinstance(value, dict):
        return {k: _replace(v, old, new) for k, v in value.items()}
    return value


def deliver_create(journal: Journal, client: Client, op: dict, op_path: Path) -> dict:
    """Deliver an offline run's create and record ``key -> id`` before the op is
    dequeued. Idempotent by creation key: a crash between create and mapping replays the
    create and gets the same run.

    The OFFLINE create always goes first. A create the init fallback kept a sent request
    for (``create["request"]``) replays it verbatim only when the server answers that the
    key already made a run (422 ``creation_key_reused``: the online create landed, its
    answer was lost). Never on a client-side guess.

    ``op_path`` is the queued op's file, required on every send path (the drain's lone op and its batches both pass
    it): what is settled before the first POST (its stage, a waiting run's project) is saved there first
    (`_save_op`), so a retry re-sends exactly what went."""
    create = op.get("create") or {}
    key = str(create.get("creation_key") or "")
    if not key:
        raise errors.ValidationError(f"offline create op {op.get('op_id')} has no creation_key", status=422)
    known = read_mapping(journal.dir).get(key)
    if known and known.get("id"):
        # Replayed after a crash between the mapping and the requeue below: requeue now.
        _move_back_letters_waiting_for(journal, local_ref(key))
        _forget_waiting(create, key)
        return {"id": known["id"]}
    kept = create.get("request")
    via = "offline"
    _settle_stage(client, op, op_path)
    parent = None
    try:
        if create.get("home_of_run"):
            # A deferred `run child`/`run fork` (T9.8): its parent is read now, as typed (an id, a slug, D4, or a
            # deferred run's `local:<key>`, which waits for that run's create).
            path, parent = _fetch_parent_home(client, create, key, journal)
            create["body"] = {**(create.get("body") or {}), "parent_run_id": parent["id"]}
        else:
            from ..awaited import bind_awaited

            # A run waiting for its chat's project: that project, fixed into the op before the first send (D19).
            bind_session_home(journal, op, client, op_path)
            create["body"] = _bind_run_fields(journal, client, create.get("body"))
            # A project or experiment it names whose create was queued first: filed in what that create made, or
            # waits for it, or is set aside with it (`ops/awaited.py`), never filed in whoever holds the slug now.
            bind_awaited(journal, op, client, is_run_create=True)
            path = create.get("path") or _home_path(client, create, key, journal, op_id=op.get("op_id"))
        if path == UNFILED_CREATE_PATH:
            raise _no_home(key, journal, op_id=op.get("op_id"))
        try:
            row = _create_with_policy(client, path, create)
        except errors.RosError as gone:
            # The fallback's create carries the home init resolved (project or experiment
            # id); deleted or trashed since, the POST is a 404/410. Name the fix instead
            # of dead-lettering a bare "not found".
            if not (isinstance(gone, errors.NotFoundError) or gone.status == 410):
                raise
            raise errors.ValidationError(
                f"offline run {local_ref(key)} was recorded for a project or experiment "
                f"that is gone from this server ({gone}). " + _get_refile_text(
                    journal, "File it somewhere that exists: `probe sync <its folder> --project <slug>` (and "
                    "`--experiment <slug>`).",
                    # Its queued path holds the gone home's id: a new one of the same slug is another home.
                    "If it is in the trash, restore it (Probe support can, for 30 days), then `probe outbox retry`; "
                    f"else {_get_discard_text(op.get('op_id'))}",
                ),
                status=422,
            ) from gone
    except errors.ValidationError as exc:
        if kept is None or not _key_made_a_run(exc):
            raise
        try:
            row = _post(client, kept["path"], kept["body"])
        except errors.ValidationError as again:
            if not _key_made_a_run(again):
                raise
            raise errors.ValidationError(
                f"offline run {local_ref(key)}: the create init sent online before the "
                "outage made a run under this key, but this login cannot replay it (only "
                "the user who sent it can). Sync this folder logged in as that user.",
                status=422,
            ) from again
        via = "online"
    if parent is not None:
        # The ref the child was opened under, for its own later writes (a fork's `fork_of`, `_bind_run_fields`).
        _write_mapping(journal.dir, key, row["id"], via=via, parent={"ref": create["home_of_run"], "id": parent["id"]})
    else:
        from ..awaited import (HOME_NOTES_KEY, MADE_CREATE_KEY, MADE_EXPERIMENT_KEY, get_taken_experiment_note,
                               settle_made_create)

        # Its home taken before its project's create was sent (`awaited._take_live_home`): said on its entry.
        notes = list(create.get(HOME_NOTES_KEY) or [])
        settled_id = row.get("experiment_id") if create.get(MADE_CREATE_KEY) else None
        # Made by this run only as its own experiment create answered (`_ensure_made_experiment`, R8-1).
        is_made = settled_id is not None and str(settled_id) == create.get(MADE_EXPERIMENT_KEY)
        if settled_id is not None and not is_made:
            notes.append(get_taken_experiment_note(create.get("experiment")))
        marks = get_bound_home_marks(create)
        bound = {HOME_MARKS_KEY: marks, HOME_PROJECT_KEY: create.get("project")} if marks else {}
        _write_mapping(journal.dir, key, row["id"], via=via, **({HOME_NOTES_KEY: notes} if notes else {}), **bound)
        if settled_id is not None:
            settle_made_create(journal, str(create[MADE_CREATE_KEY]), str(settled_id) if is_made else None)
    _move_back_letters_waiting_for(journal, local_ref(key))
    _forget_waiting(create, key)
    warn_if_stage_not_applied((create.get("body") or {}).get("stage"), row)
    # Said as online: a queued slug taken meanwhile is stored as `<slug>-N` (`_add_slug_policy`), never refused.
    from probe.generated.enums import OnSlugTaken
    from ....client.client import Client

    Client._verify_slug_written((create.get("body") or {}).get("slug"), row, OnSlugTaken.next_free)
    return row


def _forget_waiting(create: dict, key: str) -> None:
    """A run that waited for its chat's project landed: off the chat's waiting list (`<sid>.waiting`, D25)."""
    from ..ops import HOME_OF_SESSION_KEY

    session_id = create.get(HOME_OF_SESSION_KEY)
    if session_id:
        from .... import session_marker

        session_marker.remove_waiting_run(str(session_id), local_ref(key))


def _settle_stage(client: Client, op: dict, op_path: Path) -> None:
    """Decide once whether the queued create sends its stage: a server without plan stages gets none (one
    warning). The decision is saved to the op before the first POST, so every retry sends the same body: an
    upgrade between attempts never changes the creation fingerprint."""
    create = op.get("create") or {}
    body = create.get("body") or {}
    if "stage" not in body or create.get("stage_settled"):
        return
    if not client.supports_feature(PLAN_STAGES_FEATURE):
        stage = body.pop("stage")
        warn_stage_once("old", f"probe: this Probe server has no plan stages yet; synced without stage {stage!r}.")
    create["stage_settled"] = True
    _save_op(op_path, op)


def _save_op(op_path: Path, op: dict) -> None:
    """Write what the create settled into its queued op, fsynced, before the first POST: a retry after a lost answer
    sends the same body to the same place (no `422 creation_key_reused`)."""
    write_text_atomic(op_path, json.dumps(op, indent=2) + "\n", mode=0o600)


def _key_made_a_run(exc: errors.RosError) -> bool:
    detail = exc.detail if isinstance(exc.detail, dict) else {}
    return exc.status == 422 and detail.get("code") == "creation_key_reused"


def _post(client: Client, path: str, body: dict) -> dict:
    # The server declares run_creation_key (checked before a sync starts), so a create
    # whose answer is lost is safe to re-send: retried like a read.
    return client.transport.request("POST", path, json_body=body, idempotent=True).json()


#: Where an older CLI sent a run with no home. Never sent again: every run has a project.
UNFILED_CREATE_PATH = "/v1/runs"


def _no_home(key: str, journal: Journal | None = None, *, op_id: str | None = None) -> errors.ValidationError:
    """An older CLI queued this create with no project: refused here, refiled by the researcher."""
    return errors.ValidationError(
        f"offline run {local_ref(key)} was recorded with no project, and every run needs one. "
        + _get_refile_text(
            journal, "File it: `probe sync <its folder> --project <slug>` (and `--experiment <slug>`).",
            f"A run waiting in the outbox cannot be refiled: {_get_discard_text(op_id)}",
        ),
        status=422,
    )


#: A refused deferred run's fix (M2): it waits in the outbox, which no `--project` refiles.
CREATE_HOME_TEXT = (
    "Create the project or experiment it names (`probe project create <slug>`, `probe experiment create <slug> "
    "--question \"<the question it answers>\"`), then `probe outbox retry` sends it and what it recorded."
)


def _get_discard_text(op_id: str | None) -> str:
    """The command that drops a refused create waiting in the outbox (its writes, set aside with it, stay there)."""
    return f"`probe outbox discard {op_id or '<op id>'}` drops it."


def _get_refile_text(journal: Journal | None, sync_fix: str, outbox_fix: str = CREATE_HOME_TEXT) -> str:
    """How to fix a refused create's home: ``sync_fix`` for a `probe sync` folder (`--project` refiles it), else
    ``outbox_fix`` for a run waiting in the outbox (T9.8), whose home cannot be changed."""
    return outbox_fix if journal is not None and read_manifest(journal.dir) is None else sync_fix


def _home_path(client: Client, create: dict, key: str, journal: Journal | None = None, *, op_id: str | None = None) -> str:
    project, experiment = create.get("project"), create.get("experiment")
    question = create.get("question")
    if not project and not experiment:
        raise _no_home(key)
    try:
        project_id = None
        if project:
            # `workspace=` (kept as given) files a NEW project; without it, the
            # syncing computer's workspace (`Client.create_project`).
            workspace = create.get("workspace")
            # An id-shaped project is resolved, never created (`Client._project_named`); a new
            # slug is created as online (R23), unless beside an experiment named without a question.
            by_id, slug = client._project_named(project)
            project_id = (
                by_id["id"]
                if by_id is not None
                else client.resolve_or_raise("project", slug)["id"]
                if experiment and question is None
                else client.ensure_project(slug, **({"workspace_id": workspace} if workspace else {}))["id"]
            )
        if experiment:
            from ..awaited import MADE_CREATE_KEY

            if question is not None and create.get(MADE_CREATE_KEY):
                exp = _ensure_made_experiment(client, create, experiment, question, project_id)
            elif question is not None:
                exp = client.ensure_experiment(
                    experiment, create.get("experiment_name"), question=question, project_id=project_id,
                    stage=(create.get("body") or {}).get("stage"),  # a fresh experiment's default stage, as online
                )
            else:
                exp = client.resolve_or_raise("experiment", experiment, project_id=project_id)
            if project_id and exp.get("project_id") not in (None, project_id):
                # As online (`_resolve_run_experiment`): never filed in another project unsaid.
                raise errors.ValidationError(
                    f"offline run {local_ref(key)} was recorded for experiment {experiment!r} in project "
                    f"{project!r}, but that experiment is in another project. " + _get_refile_text(
                        journal, "File it: `probe sync --project <slug>` (and `--experiment <slug>`).",
                        f"`probe experiment move {experiment} --to {project}` files the experiment there (its runs "
                        f"move with it), then `probe outbox retry`; else {_get_discard_text(op_id)}",
                    ),
                    status=422,
                )
            # The experiment API's run create: under the project it is filed
            # in (an experiment row always names it).
            return f"/v1/projects/{exp['project_id']}/experiments/{exp['id']}/runs"
        return f"/v1/projects/{project_id}/runs"
    except errors.NotFoundError as exc:
        where = f"project {project!r}" + (f", experiment {experiment!r}" if experiment else "")
        raise errors.ValidationError(
            f"offline run {local_ref(key)} was recorded for {where}, which does not exist "
            f"on this server ({exc}). "
            + _get_refile_text(journal, "File it somewhere that does: `probe sync --project <slug>` (and "
                               "`--experiment <slug>`)."),
            status=422,
        ) from exc


def _ensure_made_experiment(client: Client, create: dict, slug: str, question: str, project_id: str | None) -> dict:
    """The chain's experiment a run that went live into a taken project is filed in (`awaited._take_live_home`).
    Made by this run only when Probe answers its own create here 2xx: its id is kept on the run's create
    (`MADE_EXPERIMENT_KEY`, parked with it on a transient), never decided from an earlier read. One that exists, read
    or won by someone else's create (409), is theirs, and no id is kept (review of #6849 R8-1)."""
    from ..awaited import MADE_EXPERIMENT_KEY

    kw = {"question": question, "project_id": project_id, "stage": (create.get("body") or {}).get("stage")}
    found = client.resolve_experiment(slug, project_id=project_id)
    if found is not None:
        return found
    client._guard_creatable("experiment", slug)
    try:
        made = client.create_experiment(slug, create.get("experiment_name"), **kw)
    except errors.ConflictError:
        return client.ensure_experiment(slug, create.get("experiment_name"), **kw)  # lost a race: adopted, as online
    create[MADE_EXPERIMENT_KEY] = str(made["id"])
    return made


def _fetch_parent_home(client: Client, create: dict, key: str, journal: Journal) -> tuple[str, dict]:
    """Where a deferred `run child`/`run fork` goes, and its parent's row: the parent's experiment, else its
    project, read now that Probe answers (T9.8). The parent as typed: an id, a slug or petname (D4: the run read
    resolves it), or a deferred run's `local:<key>`. A parent gone or unfiled is a refusal naming it."""
    from urllib.parse import quote

    parent = _bind_run_ref(journal, client, str(create["home_of_run"]))
    try:
        row = client.transport.get(f"/v1/runs/{quote(parent, safe=':')}") or {}
    except errors.NotFoundError as exc:
        raise errors.ValidationError(
            f"run {local_ref(key)} was opened under run {parent}, which is not on this server ({exc})", status=422
        ) from exc
    if not row.get("id"):
        raise errors.ValidationError(f"run {local_ref(key)}: its parent {parent} could not be read", status=422)
    if row.get("experiment_id"):
        # As online (`run child`, `fork_run`): the parent row names where its experiment is filed.
        project_id = row.get("project_id") or client.resolve_or_raise("experiment", f"id:{row['experiment_id']}")[
            "project_id"
        ]
        return f"/v1/projects/{project_id}/experiments/{row['experiment_id']}/runs", row
    if row.get("project_id"):
        return f"/v1/projects/{row['project_id']}/runs", row
    raise errors.ValidationError(
        f"run {local_ref(key)} was opened under run {parent}, which is filed nowhere: move that run into a project",
        status=422,
    )


def _add_slug_policy(body: dict) -> dict:
    """``body`` with `on_slug_taken: next_free` when it has a slug and no policy: a queue entry written before
    the field (D29). Nobody is there to pick again, so a slug taken meanwhile takes `<slug>-N`, never a 409."""
    if body.get("slug") is None or "on_slug_taken" in body:
        return body
    from probe.generated.enums import OnSlugTaken

    return {**body, "on_slug_taken": OnSlugTaken.next_free.value}


def _create_with_policy(client: Client, path: str, create: dict) -> dict:
    body = _add_slug_policy(create["body"])
    ref = local_ref(str(create.get("creation_key")))
    try:
        return _post(client, path, body)
    except errors.ConflictError as conflict:
        base = body.get("external_id")
        if create.get("on_conflict") == "supersede" and base is not None:
            incumbent = conflict.existing_id
        else:
            # Re-raised WITHOUT `existing_id`: the drain reads a 409 naming one on a retried
            # op as its own earlier delivery and would drop this create with no mapping,
            # stranding every write behind it.
            raise errors.ConflictError(_conflict_message(client, ref, base, conflict)) from conflict
    # SUPERSEDE: a fresh run as <external_id>-rN with retry lineage, each slot
    # under a key DERIVED from the run's own, so a re-sync replays the same one.
    for n in range(2, 7):
        retry = dict(
            body,
            external_id=f"{base}-r{n}",
            creation_key=get_retry_creation_key(str(create["creation_key"]), n),
        )
        if incumbent:
            retry.update(
                parent_run_id=str(incumbent), parent_relation="retry", parent_provenance="observed_call"
            )
        try:
            row = _post(client, path, retry)
        except errors.ConflictError:
            continue
        _mark_supersede(client, row, incumbent, n)
        return row
    raise errors.ConflictError(f"{ref}: no free retry slot for {base!r} after 5 attempts")


def get_retry_creation_key(creation_key: str, slot: int) -> str:
    """The key supersede slot ``slot`` (2..6) creates under: derived, so a re-sync replays the same run. The server's
    `GET /v1/runs/by-creation-key/{key}` answers these for the base key (`get_superseding_creation_keys`); both sides
    pin the same values in their tests."""
    return hashlib.sha256(f"{creation_key}:r{slot}".encode()).hexdigest()[:32]


def _conflict_message(client: Client, ref: str, base: str | None, conflict: errors.ConflictError) -> str:
    if base is None:
        return f"offline run {ref}: {conflict}"
    holder = conflict.existing_id
    status = None
    if holder:
        try:
            status = (client.transport.get(f"/v1/runs/{holder}") or {}).get("status")
        except errors.RosError:
            status = None  # only for the message
    held = f"run {holder}" + (f" ({status})" if status else "") if holder else "another run"
    return (
        f"offline run {ref} was recorded with external_id {base!r}, which {held} already "
        "has on this server. An offline recording cannot resume that run; deliver it as "
        f"a retry of it with `probe sync <its folder> --on-conflict supersede` (it opens as "
        f"{base}-r2, linked to it)."
    )


def _mark_supersede(client: Client, row: dict, incumbent: str | None, attempt: int) -> None:
    """What an online supersede records (`Client._create_run_with_policy`): the new run's
    ``retry_of``/``retry_attempt`` foreign keys and a dead incumbent tagged
    ``superseded``. Both idempotent (per-key merge, a set), so a re-synced slot repeats
    them harmlessly. Best effort: the run and its data matter more than lineage tags."""
    if not incumbent:
        return
    try:
        client.transport.request(
            "PATCH",
            path_for(WriteOp.RUN_PATCH, row['id']),
            json_body={"foreign_keys": {"retry_of": str(incumbent), "retry_attempt": attempt}},
            idempotent=True,
        )
        old = client.transport.get(f"/v1/runs/{incumbent}") or {}
        if old.get("status") in client._DEAD_RUN_STATUSES:
            tags = sorted({*(old.get("tags") or []), "superseded"})
            client.transport.request(
                "PATCH", path_for(WriteOp.RUN_PATCH, incumbent), json_body={"tags": tags}, idempotent=True
            )
    except errors.RosError as exc:
        _diagnostics.warn(
            f"probe sync: run {row.get('id')} superseded {incumbent}, but its retry lineage "
            f"(retry_of, the incumbent's `superseded` tag) was not recorded: {exc}"
        )
from probe.sdk.values.stage_key import PLAN_STAGES_FEATURE, warn_if_stage_not_applied, warn_stage_once  # noqa: E402 -- pieces need each other
from probe.sdk.delivery.offline.offline import CREATE_KINDS, LOCAL_PREFIX, local_ref  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.paths import credential_queue_dirs  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.offline.queue import _write_mapping, read_manifest, read_mapping  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.ops.ops import WAITS_FOR_RUN_KEY  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.ops.waiting_creates import HOME_MARKS_KEY, HOME_PROJECT_KEY, get_bound_home_marks, keep_home_marks  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.artifact.storage_handlers.multipart import list_letters_waiting_for_run  # noqa: E402 -- pieces need each other; the front door loads this one first


# -- a run waiting for its chat's project (daemon-files-runs D18, D19) ----------------------------------------------


def bind_session_home(journal: Journal, op: dict, client: Any, op_path: Path) -> None:
    """A run waiting for its chat's project (`create_waiting_run`, daemon-files-runs D18, D19): at its first send the
    chat's project (`probe session home set`) is fixed into the op, written (fsynced) and only then sent, so a retry
    after a lost answer goes to the same project even if the chat moved meanwhile (no `422 creation_key_reused`).
    Raises `RunWaitsForChatProject` while the chat has none here: the run waits on its own lane, uncharged and never
    dead-lettered, while other runs land, and a drain left with only such runs exits as an idle one does.
    Its project set for another server or team never lands it there: it keeps waiting, and the op records that
    record (`HOME_TRIED_KEY`) so the rescue sweep asks for no drain again until the chat's project changes."""
    from ..awaited import get_session_home_wait
    from ..waiting_creates import HOME_ELSEWHERE, fix_session_home, get_session_home_mark, load_chat_home
    from ..ops import HOME_OF_SESSION_KEY, HOME_TRIED_KEY

    create = op.get("create")
    if not isinstance(create, dict) or create.get("project") or not create.get(HOME_OF_SESSION_KEY):
        return
    session_id = str(create[HOME_OF_SESSION_KEY])
    record, elsewhere = load_chat_home(session_id, client.settings)
    if record is None:
        mark = get_session_home_mark(elsewhere)
        if mark is not None and op.get(HOME_TRIED_KEY) != mark:
            op[HOME_TRIED_KEY] = mark
            try:
                _save_op(op_path, op)
            except OSError:
                pass  # only spares the rescue sweep a look: waiting never fails on it (the next pass writes it)
        why = f" ({HOME_ELSEWHERE})" if elsewhere else " (`probe session home set`)"
        raise errors.RunWaitsForChatProject(
            f"run {op.get('run_ref')} waits for {get_session_home_wait(session_id)}{why}", session_id=session_id,
            home_mark=mark)
    fix_session_home(op, record, op_path)

