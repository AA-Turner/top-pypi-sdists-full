"""The patch of one held file, for a run whose code is a commit and a diff (agent feedback D75): built from the file as it
is now, stored as one more `code_diff` of the run's snapshot, and a restore applies it after the others (twin:
app/files/artifacts)."""

from __future__ import annotations

import os
import tempfile
from typing import Any

from probe.generated.api_paths import RUN_ARTIFACTS

from ......foundation.service_api.env import CALLER_FENCED_ENV
from ......generated.code_state import (
    CHANGES_NOT_SAVED,
    CODE_DIFF_KIND,
    CODE_STATE_KEY,
    DIFF_PATH_KEY,
    LISTED_AS_KEY,
    NEW_FILE_OVER_1_MIB,
    SNAPSHOT_ID_KEY,
    SUBMODULES_KEY,
    TRACKED,
    build_code_diff_name,
    clean_repo_path,
    get_listed_path,
    update_stored_reason,
)
from ..... import errors
from .....capture import code as _snapshot
from .....capture.code.diff import OVER_1_MIB, ChangedFile, HeldFilePatch, build_held_file_patch, describe_missing
from .....capture.owndirs import CODE_PREFIX
from .....secret_gate import check_upload
from .hold_source import LocalFile


def find_repository_root(cwd: str) -> str:
    """The root of the repository ``cwd`` is in."""
    at = cwd
    while not os.path.lexists(os.path.join(at, ".git")):
        parent = os.path.dirname(at)
        if parent == at:
            raise errors.BadArgument(
                f"{cwd} is not in a git repository: pass --cwd the folder the run started in. If that is a copy, put the file "
                "at its path in the repository it was copied from, and pass --cwd that repository", argument="cwd",
            )
        at = parent
    return at


def find_repository(file: LocalFile, code: dict) -> tuple[str, str, str, str]:
    """``(root, path in it, its folder in the outer one, base commit)`` of the repository ``file`` is in: the outer one,
    or a submodule the snapshot's ``code`` names."""
    inside = [entry for entry in code.get(SUBMODULES_KEY) or [] if file.rel.startswith(f"{entry.get('path')}/")]
    if not inside:
        return file.root, file.rel, "", str(code["base_commit"])
    module = max(inside, key=lambda entry: len(entry["path"]))
    folder = str(module["path"])
    return os.path.join(file.root, folder), file.rel[len(folder) + 1 :], folder, str(module["base_commit"])


def build_patch(file: LocalFile, code: dict) -> HeldFilePatch:
    """From the commit the snapshot's ``code`` names to ``file`` as it is now. Raises when there is none to make."""
    if clean_repo_path(file.rel) != file.rel:
        raise errors.BadArgument(f"{file.rel} is not a path Probe can store", argument="path")
    check_upload(os.path.join(file.root, file.rel))
    root, path, folder, commit = find_repository(file, code)
    # An inner repository may be a clone nobody chose to run a program from: read as the snapshot read it.
    is_fenced = bool(folder) or os.environ.get(CALLER_FENCED_ENV) == "1"
    try:
        return build_held_file_patch(root, path, commit, folder=folder, is_fenced=is_fenced)
    except _snapshot.SnapshotError as exc:
        raise errors.BadArgument(str(exc), argument="path") from exc


def clear_warning(client: Any, run_id: str, row: dict, path: str) -> None:
    """The run said this file was not saved; now it is. A state with another reason stands (a diff that was never
    sent). The row is written again under its uri, as the snapshot itself rewrites it."""
    meta = row["meta"]
    state = meta.get(CODE_STATE_KEY)
    if not isinstance(state, dict) or state.get("state") != CHANGES_NOT_SAVED:
        return
    allowed = load_allowed_paths(client, run_id, meta[SNAPSHOT_ID_KEY]) | {path}
    files = [ChangedFile.from_record(entry) for entry in meta.get("changed_files") or [] if isinstance(entry, dict)]
    missing = [file for file in files if file.not_saved and not file.is_optional]  # an older client counted data too
    rebuilt = describe_missing([file for file in missing if file.path == path or file.path not in allowed])
    # 0.970.0 said `over 1 MB` of a new file too.
    if update_stored_reason(str(state.get("reason"))).replace(NEW_FILE_OVER_1_MIB, OVER_1_MIB) != rebuilt.replace(NEW_FILE_OVER_1_MIB, OVER_1_MIB):
        return
    left = [file for file in missing if file.is_missing and file.path not in allowed]
    new = {**state, "state": CHANGES_NOT_SAVED if left else TRACKED, "reason": describe_missing(left) if left else None}
    body = {"kind": "code_snapshot", "name": row.get("name") or "code-snapshot", "uri": row.get("uri"),
            "is_reference": True, "meta": {**meta, CODE_STATE_KEY: new}}  # fmt: skip
    client.write("POST", RUN_ARTIFACTS.format(run_ref=run_id), body)


def load_allowed_paths(client: Any, run_id: str, snapshot_id: str) -> set[str]:
    """The held files of this snapshot that were let through after the run, as its record lists them."""
    return {
        path for row in client.list_run_artifacts(run_id, kind=CODE_DIFF_KIND) or []
        if row.get("status") == "complete" and (row.get("meta") or {}).get(SNAPSHOT_ID_KEY) == snapshot_id
        and (path := get_listed_path(row["meta"])) is not None
    }


def store_patch(
    client: Any, run_id: str, snapshot_id: str, path: str, packed: Any, *, listed_as: str, kept: dict[str, Any]
) -> bool:
    """Upload the patch and wait for it; whether the run already had this very one. ``kept``: why it goes up, and what
    had held it."""
    name = build_code_diff_name(snapshot_id, path)
    rows = client.list_run_artifacts(run_id, kind=CODE_DIFF_KIND, name=name) or []
    if any(row.get("status") == "complete" and row.get("content_hash") == packed.sha256 for row in rows):
        return True
    meta = {SNAPSHOT_ID_KEY: snapshot_id, DIFF_PATH_KEY: path, "kept": kept}
    if listed_as != path:
        meta[LISTED_AS_KEY] = listed_as
    with tempfile.TemporaryDirectory(prefix=CODE_PREFIX) as scratch:
        file = os.path.join(scratch, "file.diff.gz")
        with open(file, "wb") as fh:
            fh.write(packed.data)
        try:
            client.upload_file("run", run_id, name, file, content_type="application/gzip", kind=CODE_DIFF_KIND, meta=meta)
        except errors.RosError as exc:
            raise errors.RosError(f"{path} was not uploaded: {exc}") from exc
    return False
