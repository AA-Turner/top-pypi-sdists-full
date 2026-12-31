"""LostOutputs: output files that no recovery could send, as the run's rows say (`OutputSweep.missing`), or `outputs/` for
the ones nobody can name. Not possible keys, so `probe run check` lists them on their own; sending one by hand, or leaving
it out, settles it as for a held file (twin: app/files/artifacts)."""

from __future__ import annotations

import os
import shlex
from typing import Any

from probe.generated.api_paths import RUN_ARTIFACTS

from .......generated.held_outputs import ALL_OUTPUTS, ALLOW_FILE, OutputSweep, fold_sweeps
from ...... import errors
from ..hold_source import LocalFile, RunHold, RunRecords, SentFile
from .outputs import OutputHolds, get_real_name, upload_output


class LostOutputs(OutputHolds):
    def fetch_holds(self, records: RunRecords, snapshot_meta: dict | None = None) -> list[RunHold]:
        return [hold for sweep in fold_sweeps(records.load_held_rows()) for hold in self._list_holds(sweep)]

    def _list_holds(self, sweep: OutputSweep) -> list[RunHold]:
        if not sweep.is_open and not sweep.is_short:
            return []
        is_named = sweep.is_short and sweep.unlisted_because is None and sweep.missing_count == len(sweep.missing)
        paths = {path: False for path in sweep.missing} | {ALL_OUTPUTS: not is_named}
        return [
            RunHold(self, {"path": path, "is_any_file": is_any_file}, host=sweep.host, local_path=sweep.root)
            for path, is_any_file in paths.items()
        ]  # fmt: skip

    def is_path_of(self, hold: RunHold, root: str, rel: str) -> bool:
        """By its name on the run: the file may have been moved, and another be in its place."""
        from ......capture.outputs import OUTPUT_PREFIX
        from ......held_files import mask_path

        if not hold.record["is_any_file"]:
            return mask_path(OUTPUT_PREFIX + rel) == hold.path
        folder = hold.local_path
        is_here = folder is not None and os.path.isdir(folder)
        return not is_here or os.path.realpath(os.path.join(root, rel)).startswith(folder.rstrip(os.sep) + os.sep)

    def describe(self, hold: RunHold) -> str:
        return "was not sent before the job died"

    def make_misplaced_error(self, path: str, cwd: str, holds: list[RunHold]) -> errors.BadArgument | None:
        folder = next((hold.local_path for hold in holds if hold.record["is_any_file"]), None)
        if folder is None:
            return None
        return errors.BadArgument(
            f"{path} is not a file in the folder the run wrote to: pass --cwd {shlex.quote(folder)}", argument="path"
        )

    def send(self, client: Any, run_id: str, file: LocalFile, hold: RunHold, why: str) -> SentFile:
        from ......capture.outputs import CAPTURE_OUTPUTS, OUTPUT_PREFIX, make_ended_row
        from ......held_files import make_kept_meta, mask_path

        name = OUTPUT_PREFIX + file.rel if hold.record["is_any_file"] else hold.path
        if "<" in name and not hold.record["is_any_file"]:
            name = get_real_name(file, hold)
        meta = {"capture": CAPTURE_OUTPUTS, "kept": make_kept_meta(why, ())}  # nothing had held it; the server adds who
        is_being_checked = upload_output(client, run_id, name, file, meta)
        ended = make_ended_row(
            mask_path(name), ALLOW_FILE, sha256=file.sha256, size=file.size, why=why, meta={**meta, "host": hold.host}
        )
        client.transport.post(RUN_ARTIFACTS.format(run_ref=run_id), ended)
        return SentFile(name, is_being_checked=is_being_checked)

    def save_allowance(
        self, file: LocalFile, hold: RunHold, sent: SentFile, *, is_this_run_only: bool
    ) -> tuple[str | None, str | None]:
        return None, "the next run sends its own files"
