"""Whether a run's code can be rebuilt from git, and the names a commit + diff snapshot uses (agent feedback D61-D79).

One owner per run: `meta.code_state` on its `code_snapshot` row, `{state, reason, checked}`. The server's run reads,
`code_not_tracked` alert and run page, and the SDK's warning and `probe run check`, all say it in these words
(`probe.generated.code_state`). Stdlib only.

What a client sends. First ask `GET /v1/server/features`: only a server that lists `code_diff_snapshots` takes any of
this (an older one replaces the whole record and files a diff as `other`). Then, in this order:

1. The record: `POST /v1/runs/{run}/execution-record` with `sections` (the ones this record holds: `["code"]` from a
   launch, `["deps", "hardware", ...]` from a job; the run keeps its others), `writer` (`launch` or `job`, required with
   `sections`), `recorded_at` (when it was captured, ISO 8601: it never replaces a newer one) and the sections
   themselves. The answer holds the sections sent and the `content_hash` of the merged record, never another writer's
   sections. The keys of `code`:
   - `snapshot_id`: a new id for each snapshot; the diffs and the row below carry the same one.
   - `vcs` (`git`; left out when the folder is not in git), `remote` (fetchable, no login in it), `base_commit` (what
     the diff applies to; left out when there is none), `head`, `branch`, `folder` (where in the repository the run
     started), `tree_id`.
   - `diff_sha256`: the sha256 of the stored file (the gzip, not the text); left out when nothing changed or the diff
     is not sent.
   - `changed_files`: `[{path, status, old_path, size_bytes, not_saved}]`. `status` is `added`, `modified`, `deleted`
     or `renamed`; `old_path` only on a rename; `not_saved` says why the diff does not hold the file (`over 1 MB`).
   - `submodules`: `[{path, remote, base_commit, head, diff_sha256}]`, each a commit and a diff of its own (D69).
2. The diffs the record names, each a normal upload: `POST /v1/runs/{run}/artifacts/uploads`, the PUT, then
   `/v1/artifacts/{id}/confirm` (or their `many` forms). Registering one by `uri` is refused. `kind` is
   `code_diff`, `name` is `build_code_diff_name`, the body is a gzipped `git diff --binary` with mtime 0 (so a retry has
   the same hash), and `meta` is `{snapshot_id}` for the repository's own, plus `submodule_path` (the record's `path`)
   for a submodule's.
3. A held-back file the person allowed (`probe run allow-file`): its own patch against `base_commit`, sent the same
   way, with `meta.path` and no `submodule_path`. The record does not name it.
4. The snapshot row: `POST /v1/runs/{run}/artifacts`, `kind` `code_snapshot`, `name` `code-snapshot`, `is_reference`
   true, `uri` `probe-snapshot:<snapshot_id>` (the same uri again updates the row in place), and `meta` with
   `snapshot_id`, `folder` (alerts are batched by it), the commit keys above and
   `code_state: {state, reason, checked}`. The server warns when it lands, so open every upload before it: a named diff
   with no open upload reads as not saved. Until it lands the state is read off the record: `tracked` (not checked with
   the remote) with a `base_commit`, else `git_unreadable` with a `vcs`, else `not_tracked`; and a named diff that is
   not there reads as on its way until the run has ended.

A path (`submodules[].path`, `meta.submodule_path`, `meta.path`) starts at the repository's root; send it through
`clean_repo_path`. The server does the same (a leading `./` and a trailing `/` go), and what is still not inside the
repository depends on where it is. In a record, never refused for it: that submodule's `path` is dropped (kept as
`dropped_path`), the rest of the record is stored, and the run warns `changes_not_saved` with the path in the reason. On
a diff: that one upload is refused (422). Whoever restores checks `is_safe_repo_path` again before writing anything.

A diff over `MAX_CODE_DIFF_BYTES` is refused (413), so do not send it: leave its `diff_sha256` out, of `code` or of that
one submodule, send the others, and record the state `changes_not_saved` with the size as the reason (`62 MB, over 50 MB`;
`libs/layers: 62 MB, over 50 MB`). A state that already warns (`not_pushed`) stays, with that text added to its reason.

A diff rebuilt against another base (D81) goes the same way under the same name: the record first, with its new
`base_commit` and `diff_sha256`. Readers use only a diff whose hash the record names, so the old one is never applied
to the new commit.

What a client reads: `code_state` on the run (`{state, reason, checked, is_warning, text, fix}`), never the row's own
`meta`: only the server knows whether the diffs arrived. `probe run check` must read it: a warning
means git cannot rebuild the code (say its `text` and `fix`), `changes_uploading` that it is not known yet. `GET /v1/runs/{run}/reproduce` lists the diffs in the order to apply, each with the
folder to apply it in (`apply_in`)."""

from __future__ import annotations

import re
from typing import Any

#: The keys of the snapshot row's `meta`; `SNAPSHOT_ID_KEY` is also in the record's `code` section and on each
#: `code_diff` row, so the three always describe one snapshot (D79).
CODE_STATE_KEY = "code_state"
SNAPSHOT_ID_KEY = "snapshot_id"
#: The sha256 of the stored diff file, on the snapshot row and in the record's `code`; None when nothing changed.
DIFF_SHA256_KEY = "diff_sha256"
#: On a `code_diff` row that is one held-back file's own patch (`probe run allow-file`): that file's path.
DIFF_PATH_KEY = "path"
#: In the record's `code`: the submodules. On a `code_diff` row that is one submodule's diff: that submodule's path.
SUBMODULES_KEY = "submodules"
SUBMODULE_PATH_KEY = "submodule_path"
#: On a submodule in a stored record: the path the server dropped, as it leaves the repository.
DROPPED_PATH_KEY = "dropped_path"

#: The artifact kind of a stored diff: a gzipped `git diff --binary` against the snapshot's base commit.
CODE_DIFF_KIND = "code_diff"
#: The largest stored diff (D62). The server refuses a larger one; the client then records `CHANGES_NOT_SAVED`.
MAX_CODE_DIFF_BYTES = 50 * 1024 * 1024

TRACKED = "tracked"
NOT_TRACKED = "not_tracked"
NOT_PUSHED = "not_pushed"
GIT_UNREADABLE = "git_unreadable"
DIFFERS = "differs"
SET_BY_HAND = "set_by_hand"
#: The commit is there and what was changed on top of it is not: a diff over the cap (the client says so, with the
#: size as the reason), or one the record names and nobody stored (the server says so).
CHANGES_NOT_SAVED = "changes_not_saved"
#: Only the server says it, while a diff's upload is open; a client never stores it.
CHANGES_UPLOADING = "changes_uploading"

#: Where the diffs a record names are, when one is not stored (`apply_diff_state`).
DIFF_MISSING = "missing"
DIFF_UPLOADING = "uploading"

STATE_WORDS = {
    TRACKED: "code tracked with git",
    NOT_TRACKED: "code not tracked: this folder is not in git",
    NOT_PUSHED: "code not tracked: its commit is not pushed",
    GIT_UNREADABLE: "code not tracked: git could not be read",
    DIFFERS: "code differs from its commit",
    SET_BY_HAND: "commit set by hand, not checked",
    CHANGES_NOT_SAVED: "code not tracked: its changes were not saved",
    CHANGES_UPLOADING: "changes still uploading",
}

#: The states that warn until fixed, each with what fixes it before `probe snapshot RUN` records the code again.
_FIXES = {
    NOT_TRACKED: "put the code in git, commit and push it",
    NOT_PUSHED: "push the commit",
    GIT_UNREADABLE: "make git work there and push the commit",
    DIFFERS: "commit and push the code that ran",
    CHANGES_NOT_SAVED: "commit and push the changes",
}
WARNING_STATES = frozenset(_FIXES)

#: What no path in a repository is: absolute, with a backslash or a drive (`C:/`), or with an empty, `.`, `..` or `.git`
#: part. Matched without case, by Python and by Postgres (`!~*`) alike; no brace in it, as some SQL is a format string.
UNSAFE_PATH_PATTERN = r"^[a-z]:/|\\|(^|/)(\.|\.\.|\.git)?(/|\Z)"
_UNSAFE_PATH = re.compile(UNSAFE_PATH_PATTERN, re.IGNORECASE)

#: The longest client-written reason a reader shows.
REASON_MAX_CHARS = 200
#: How many dropped submodule paths a reason names, and how much of each.
_SHOWN_PATHS = 2
_SHOWN_PATH_CHARS = 80


def build_code_diff_name(snapshot_id: str, path: str | None = None, *, submodule_path: str | None = None) -> str:
    """A `code_diff` row's name: the snapshot's diff, one held-back file's patch (`path`, from the repository's root),
    or one submodule's diff. It holds the snapshot id because a run's artifacts are unique by (name, content): the same
    diff in a later snapshot must be a row of its own, carrying the later id."""
    if path is not None and submodule_path is not None:
        raise ValueError("a held-back file's path starts at the repository's root, never at a submodule")
    if submodule_path is not None:
        return f"code-diff/{snapshot_id}/submodules/{submodule_path}.diff.gz"
    return f"code-diff/{snapshot_id}/{'files/' + path if path is not None else 'code'}.diff.gz"


def is_safe_repo_path(path: Any) -> bool:
    """Whether `path` stays inside a repository when a diff is applied at it, and out of its `.git`."""
    return isinstance(path, str) and _UNSAFE_PATH.search(path) is None


def clean_repo_path(path: Any) -> str | None:
    """`path` without a leading `./` or a trailing `/`; None when it still is not one inside the repository."""
    if not isinstance(path, str):
        return None
    while path.startswith("./"):
        path = path[2:]
    path = path.rstrip("/")
    return path if is_safe_repo_path(path) else None


def read_code_state(meta: Any) -> dict[str, Any] | None:
    """`{state, reason, checked}` of a snapshot row's meta; None when it has none or a state no client stores (an older
    or newer client). `checked` is False when the remote did not answer, None when nothing says."""
    found = meta.get(CODE_STATE_KEY) if isinstance(meta, dict) else None
    if not isinstance(found, dict) or not isinstance(found.get("state"), str):
        return None
    if found["state"] not in STATE_WORDS or found["state"] == CHANGES_UPLOADING:
        return None
    reason, checked = found.get("reason"), found.get("checked")
    reason = _clean_text(reason, REASON_MAX_CHARS) if isinstance(reason, str) else None
    return {"state": found["state"], "reason": reason or None, "checked": checked if isinstance(checked, bool) else None}


def apply_diff_state(found: dict[str, Any] | None, diff_state: str | None) -> dict[str, Any] | None:
    """The stored state, corrected by whether the diffs the record names arrived (`DIFF_MISSING`, `DIFF_UPLOADING`,
    None: they did, or it names none). A state that already warns stays, since its fix records the changes again too,
    and says in its reason that they are missing."""
    if found is None or diff_state is None or found["state"] == CHANGES_NOT_SAVED:
        return found
    if not is_code_warning(found["state"]):
        return {**found, "state": CHANGES_NOT_SAVED if diff_state == DIFF_MISSING else CHANGES_UPLOADING, "reason": None}
    if diff_state != DIFF_MISSING:
        return found
    return _add_reason(found, "its changes were not saved")


def apply_dropped_paths(found: dict[str, Any] | None, dropped: Any) -> dict[str, Any] | None:
    """The state of a run whose record named submodules outside the repository: a warning that names their paths."""
    paths = [path for path in dropped if isinstance(path, str)] if isinstance(dropped, list) else []
    if found is None or not paths:
        return found
    shown = ", ".join(f"'{_clean_text(path, _SHOWN_PATH_CHARS)}'" for path in paths[:_SHOWN_PATHS])
    more = f" and {len(paths) - _SHOWN_PATHS} more" if len(paths) > _SHOWN_PATHS else ""
    if not is_code_warning(found["state"]):
        found = {**found, "state": CHANGES_NOT_SAVED, "reason": None}
    return _add_reason(found, f"submodule path not inside the repository: {shown}{more}")


def _add_reason(found: dict[str, Any], reason: str) -> dict[str, Any]:
    return {**found, "reason": "; ".join(filter(None, [found["reason"], reason]))}


def _clean_text(text: str, max_chars: int) -> str:
    """One line, with no backtick to end the code it may stand beside."""
    return " ".join(text.replace("`", "'").split())[:max_chars]


def is_code_warning(state: str) -> bool:
    return state in WARNING_STATES


def describe_code_state(state: str, reason: str | None = None, is_checked: bool | None = None) -> str:
    """The state in words: `code not tracked: git could not be read (timeout)`."""
    notes = [reason] if reason else []
    if state == TRACKED and is_checked is False:
        notes.append("not checked with the remote")
    return STATE_WORDS[state] + (f" ({'; '.join(notes)})" if notes else "")


def describe_code_fix(state: str, run_ref: str) -> str | None:
    """What clears a warning: `push the commit, then run `probe snapshot RUN` from that folder`. None: no warning."""
    fix = _FIXES.get(state)
    return f"{fix}, then run `probe snapshot {run_ref}` from that folder" if fix else None
