"""OutputHolds: files a run's output sweep held back. The rows under `probe/held/` say which are still held
(`generated/held_outputs.py`), never the file's own row. One goes up as the output it would have been, with why it was
sent in `meta.kept`, then a row that ends its hold (twin: app/files/artifacts)."""

from __future__ import annotations

import os
import shlex
from typing import Any

from probe.generated.api_paths import RUN_ARTIFACTS

from .......generated.held_outputs import ALLOW_FILE, REPLACED, fold_held_rows
from ...... import errors
from ......keep_secrets import KEEP_SECRETS_ENV
from ..hold_source import HoldSource, LocalFile, RunHold, RunRecords, SentFile, to_tree_path

RUN_ONLY_OUTPUT = f'`.probeallow` is for committed code; {KEEP_SECRETS_ENV}="<why>" on the job sends the next run\'s too'


class OutputHolds(HoldSource):
    def fetch_holds(self, records: RunRecords, snapshot_meta: dict | None = None) -> list[RunHold]:
        """The files held now, and those sent or left out since. Not one the job wrote again without a key: those bytes
        are gone."""
        return [
            RunHold(self, hold.record, hold.record.get("sha256") or None, hold.record.get("size"), host=hold.host,
                    local_path=hold.source_path, ended=hold.ended, ended_by=hold.ended_by)
            for hold in fold_held_rows(records.load_held_rows()) if hold.ended != REPLACED
        ]

    def find_ended(self, client: Any, run_id: str, holds: list[RunHold]) -> list[str | None]:
        return [hold.ended for hold in holds]

    def list_places(self, path: str, cwd: str) -> list[tuple[str, str]]:
        """Under the run's output folder, which ``cwd`` is; `probe run check` lists it with `outputs/` in front."""
        from ......capture.outputs import OUTPUT_PREFIX

        rel = to_tree_path(path, cwd)
        inside = [(cwd, to_tree_path(rel.removeprefix(OUTPUT_PREFIX), cwd))] if rel.startswith(OUTPUT_PREFIX) else []
        return [(cwd, rel), *inside]

    def is_path_of(self, hold: RunHold, root: str, rel: str) -> bool:
        """The file's own place, as the hold recorded it. Where that is not on this machine (a copied run folder), its
        path under the caller's folder."""
        from ......capture.outputs import OUTPUT_PREFIX
        from ......held_files import mask_path

        full = os.path.realpath(os.path.join(root, rel))
        if hold.local_path is not None and mask_path(full) == hold.local_path:
            return True
        if hold.local_path is not None and os.path.lexists(hold.local_path):
            return False
        return mask_path(OUTPUT_PREFIX + rel) == hold.path

    def make_misplaced_error(self, path: str, cwd: str, holds: list[RunHold]) -> errors.BadArgument | None:
        from ......capture.outputs import OUTPUT_PREFIX
        from ......held_files import mask_path

        names = {mask_path(OUTPUT_PREFIX + rel) for _root, rel in self.list_places(path, cwd)}
        hold = next((hold for hold in holds if hold.path in names), None)
        if hold is None:
            return None
        end = os.sep + hold.path.removeprefix(OUTPUT_PREFIX)
        folder = (hold.local_path or "").removesuffix(end)
        if not folder or folder == hold.local_path or "<" in folder:  # masked: not a path to type
            folder = ""
        place = f" ({folder}{f' on {hold.host}' if hold.host else ''})" if folder else ""
        return errors.BadArgument(
            f"{path} is an output file this run held back, and {cwd} is not the run's folder: run this in the run's "
            f"folder{place}, or pass --cwd {shlex.quote(folder) if folder else '<that folder>'}",
            argument="path",
        )

    def send(self, client: Any, run_id: str, file: LocalFile, hold: RunHold, why: str) -> SentFile:
        from ......capture.outputs import CAPTURE_OUTPUTS, make_ended_row
        from ......held_files import get_rule_names, make_kept_meta

        name = get_real_name(file, hold) if "<" in hold.path else hold.path
        meta = {"capture": CAPTURE_OUTPUTS, "kept": make_kept_meta(why, get_rule_names(hold.record))}
        is_being_checked = upload_output(client, run_id, name, file, meta)
        place = {**meta, "host": hold.host, "source_path": hold.local_path}
        ended = make_ended_row(hold.path, ALLOW_FILE, sha256=hold.sha256, size=hold.size, meta=place)
        client.transport.post(RUN_ARTIFACTS.format(run_ref=run_id), ended)
        return SentFile(name, is_being_checked=is_being_checked)

    def save_allowance(
        self, file: LocalFile, hold: RunHold, sent: SentFile, *, is_this_run_only: bool
    ) -> tuple[str | None, str | None]:
        return None, RUN_ONLY_OUTPUT


def get_real_name(file: LocalFile, hold: RunHold) -> str:
    """The name the sweep would have given a file whose path it stored masked: its place under the run's folder, cut
    from the end of its real path."""
    from ......capture.outputs import OUTPUT_PREFIX
    from ......held_files import mask_path

    parts = os.path.realpath(os.path.join(file.root, file.rel)).split(os.sep)
    names = (OUTPUT_PREFIX + "/".join(parts[-count:]) for count in range(1, len(parts)))
    return next((name for name in names if mask_path(name) == hold.path), OUTPUT_PREFIX + file.rel)


def upload_output(client: Any, run_id: str, name: str, file: LocalFile, meta: dict) -> bool:
    """Send the bytes that were read, or raise: both doors check the digest before anything is stored. True when the
    server still has to read them back. Never through a `Run`: that would let the reason cover the run's every later
    file (one override, one file)."""
    from ......artifact.filetype import artifact_kind_for, kind_to_send
    from ......artifact.storage_handlers import multipart

    full = os.path.join(file.root, file.rel)
    kind = kind_to_send(artifact_kind_for(name, checkpoints=False))
    if file.size > multipart.threshold_bytes() and client.supports_feature(multipart.FEATURE):
        row = multipart.upload_now(
            client, run_id=run_id, name=name, src=full, kind=kind, content_type=None, meta=meta, timeline_event_id=None,
            step_index=None, sha256=file.sha256,
        )
        return row.get("state") == "verifying"
    client.upload_fingerprinted("run", run_id, name, full, digest=file.sha256, size=file.size, kind=kind, meta=meta)
    return False
