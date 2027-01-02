"""A run waiting for its chat's project (`create_waiting_run`, daemon-files-runs B4): how that project is read, why
one set elsewhere is never used, and how it is fixed into the queued create before any send (D19)."""

from __future__ import annotations

import json
import time
from collections import Counter
from pathlib import Path
from typing import Any, Callable


#: Why a run still waits though its chat has a project: that one was set for another Probe server or team than the
#: run's login, so it never lands there (daemon-files-runs D19, `create_run.bind_session_home`).
HOME_ELSEWHERE = "its project is set on another Probe server or team than this run's login"


def describe_home_elsewhere(session_id: str) -> str:
    """Why a run waiting for chat ``session_id``'s project is not filed though the chat has one (`HOME_ELSEWHERE`):
    `probe sync`'s line and a waiting run's close on a throwaway disk say it alike."""
    return f"this run waits for the project of chat {session_id}, but {HOME_ELSEWHERE}, so it is not filed there"


#: How an outbox run (online, not a `probe sync` folder: its own home can't be changed) is filed when its chat's project
#: is set elsewhere: the chat's project set again under the run's login, which the drain then fixes into its create.
NAME_IT_ONLINE = "`probe session project set <project>`, logged in to this run's Probe server and team"


def describe_home_elsewhere_fix(session_id: str, name_it: str) -> str:
    """`describe_home_elsewhere` and its fix, ``name_it``: `probe sync <dir> --project <slug>` for an offline run's
    folder (`probe sync`'s line), `NAME_IT_ONLINE` for an outbox run (its close on a throwaway disk)."""
    return f"{describe_home_elsewhere(session_id)}. Name its project here: {name_it}"


def has_chat_home(session_id: str) -> bool:
    """Has chat ``session_id`` a project, on whichever server or team?"""
    from ... import session_marker  # 1 MB: never at the background service's start

    return session_marker.read_run_home(session_id) is not None


def load_chat_home(session_id: str, settings: Any) -> "tuple[dict | None, dict | None]":
    """`(record, elsewhere)`: chat ``session_id``'s project when it was set on ``settings``' server and team, else
    None, with ``elsewhere`` the record when one is set for another (as `home.load_session_home` reads it). The drain
    binds a waiting create to it (`create_run.bind_session_home`); a waiting run's close reads whether it is held."""
    from ... import session_marker
    from ...client import load_customer_id
    from ...settings.hosted import is_same_service

    record = session_marker.read_run_home(session_id)
    if record is None:
        return None, None
    team = record.get("customer_id")
    if not is_same_service(record["base_url"], settings.base_url) or (
            team and load_customer_id(settings) not in (None, team)):
        return None, record
    return record, None


#: How far up its parents a run is followed for the chat it waits on (`get_waited_chat`): a run's queued parents are a
#: handful; a cycle or a corrupt queue stops here.
MAX_PARENT_HOPS = 32


def get_waited_chat(ref: str, find_create: "Callable[[str], dict | None]") -> "str | None":
    """The chat whose project run ``ref`` (`local:<key>`) still waits for, through its queued parents, or None.
    ``find_create`` gives a run's queued create (its first create-kind op), None once it left the queue. A
    `create_waiting_run` with no project fixed yet waits for its chat; a deferred child's (`create_child_run`) waits
    for its `local:` parent's, followed up the chain (each run once, at most MAX_PARENT_HOPS): a grandchild of a
    waiting run waits for that run's chat as its child does. The drain (`settle._get_waited_chat`) and a run's close
    (`deferred.find_waited_run`) read it alike."""
    from .ops import CHILD_CREATE_KIND, HOME_OF_SESSION_KEY, WAITING_CREATE_KIND

    seen: set = set()
    while isinstance(ref, str) and ref.startswith("local:") and ref not in seen and len(seen) < MAX_PARENT_HOPS:
        seen.add(ref)
        op = find_create(ref)
        create = op.get("create") if isinstance(op, dict) else None
        if not isinstance(create, dict):
            return None
        if op.get("kind") == WAITING_CREATE_KIND:
            return None if create.get("project") else (str(create.get(HOME_OF_SESSION_KEY) or "") or None)
        if op.get("kind") != CHILD_CREATE_KIND:
            return None
        body = create.get("body")
        ref = create.get("home_of_run") or (body.get("parent_run_id") if isinstance(body, dict) else None)
    return None


def get_chat_waiting_refs(queued: "list[dict]") -> frozenset:
    """Each run among the ``queued`` ops that waits for its chat's project (`get_waited_chat`, as the drain holds it)
    while that chat has none: `probe outbox status` counts its writes as waiting by design, not undelivered. A chat
    whose project is set (elsewhere, or not yet fixed into the create) is not that: its run needs a person or a send."""
    from ... import session_marker
    from .ops import RUN_CREATE_KINDS

    creates: dict = {}
    for op in queued:
        if op.get("kind") in RUN_CREATE_KINDS and isinstance(op.get("run_ref"), str):
            creates.setdefault(op["run_ref"], op)  # a lane's first create-kind op is the run's create
    chats = {ref: get_waited_chat(ref, creates.get) for ref in creates}
    unset = {chat for chat in set(chats.values()) - {None} if session_marker.read_run_home(chat) is None}
    return frozenset(ref for ref, chat in chats.items() if chat in unset)


def get_stranded_refs(queued: "list[dict]") -> frozenset:
    """Each run among the ``queued`` ops that waits for its chat's project though that is set, on another Probe server
    or team as a drain found (`session_marker.is_op_unfiled`): only a login of its own account files it."""
    from ... import session_marker
    from .ops import HOME_OF_SESSION_KEY, WAITING_CREATE_KIND

    return frozenset(
        op["run_ref"] for op in queued if op.get("kind") == WAITING_CREATE_KIND and isinstance(op.get("run_ref"), str)
        and (record := session_marker.read_run_home(str((op.get("create") or {}).get(HOME_OF_SESSION_KEY)))) is not None
        and session_marker.is_op_unfiled(op, record))


def count_chat_waiting_writes(queued: "list", waiting_refs: frozenset) -> "Counter":
    """{(queue dir, producer id): its queued writes of a run among ``waiting_refs`` (`get_chat_waiting_refs`)}, from
    ``queued`` `(namespace, (path, op))` pairs: `probe outbox status` counts such a producer waiting, not undelivered."""
    return Counter((namespace.dir, op.get("producer_id")) for namespace, (_, op) in queued
                   if op.get("run_ref") in waiting_refs and op.get("producer_id"))


def fix_session_home(op: dict, record: dict, op_path: Path) -> None:
    """Fix the chat's project ``record`` into a waiting run's create (`op`, its file `op_path`), written and fsynced
    before any send (D19): the drain at its first send, or `probe session project set` for an offline run's, which
    `probe sync` then sends there."""
    from ...client import HOME_SOURCE_KEY, HOME_WAIT_KEY, HomeSource
    from ....foundation.durable.durable import write_text_atomic

    create = op["create"]
    create["project"] = "id:" + str(record["project_id"])
    body = create.get("body") if isinstance(create.get("body"), dict) else {}
    metadata = dict(body.get("metadata") or {})
    metadata[HOME_SOURCE_KEY] = HomeSource.SESSION.value
    waited = _get_waited_seconds(op)
    if waited is not None:
        metadata[HOME_WAIT_KEY] = waited
    create["body"] = {**body, "metadata": metadata}
    write_text_atomic(op_path, json.dumps(op, indent=2) + "\n", mode=0o600)


#: On a waiting run's mapping entry once its create landed: the marks `fix_session_home` fixed into it
#: (`get_bound_home_marks`), kept on the run's later metadata writes (`keep_home_marks`).
HOME_MARKS_KEY = "home_marks"
#: Beside them: the project (`id:<uuid>`) the chat's project bound into that create, so the run's landing line never
#: names a project the chat moved to since (`DeferredRun.say_where_filed`).
HOME_PROJECT_KEY = "home_project"


def get_bound_home_marks(create: dict) -> dict:
    """The marks `fix_session_home` fixed into a waiting run's create (`home_source`, `home_wait_s`), else {}."""
    from ...client import HOME_MARK_KEYS
    from .ops import HOME_OF_SESSION_KEY

    body = create.get("body")
    metadata = body.get("metadata") if create.get(HOME_OF_SESSION_KEY) and isinstance(body, dict) else None
    if not isinstance(metadata, dict):
        return {}
    return {key: metadata[key] for key in HOME_MARK_KEYS if key in metadata}


def keep_home_marks(op: dict, marks: dict) -> None:
    """``op`` with a waiting run's bound ``marks`` kept when it writes the run's metadata (`PATCH /v1/runs/{id}`,
    which replaces metadata): the run's handle took its metadata before its create was bound, so its launch block
    would otherwise erase where the run's project came from."""
    from ...routes import WriteOp, classify

    body = op.get("body")
    if not marks or op.get("method") != "PATCH" or not isinstance(body, dict) or not isinstance(body.get("metadata"), dict):
        return
    if classify("PATCH", str(op.get("path") or "")).op is not WriteOp.RUN_PATCH:
        return
    op["body"] = {**body, "metadata": {**body["metadata"], **marks}}


def _get_waited_seconds(op: dict) -> float | None:
    """How long a waiting run waited for its chat's project, from when it was queued, in seconds."""
    from datetime import datetime

    try:
        queued = datetime.fromisoformat(str(op.get("enqueued_at")))
    except (TypeError, ValueError):
        return None
    if queued.tzinfo is None:
        return None
    return round(max(0.0, time.time() - queued.timestamp()), 1)
