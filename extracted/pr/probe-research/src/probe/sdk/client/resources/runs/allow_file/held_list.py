"""The held files of a run, as `probe run check` and `probe run get` list them (twin: app/files/artifacts)."""

from __future__ import annotations

import shlex
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from ......generated.held_outputs import (
    ALL_OUTPUTS, ALLOW_FILE, KEEP_SECRETS, MACHINE_STOPPED, SHARED_FOLDER, SKIPPED, OutputSweep, find_skips, fold_held_rows, fold_sweeps
)  # fmt: skip
from .....capture.outputs.queue import OUTPUT_PREFIX
from .hold_source import RunHold, RunRecords
from .sent_files import SentFiles, add_reason

#: The most missing files a text names; the run's `outputs-manifest.json` has them all.
_MISSING_SHOWN = 5


@dataclass
class HeldList:
    """``withheld``: still on the machine, each with the command that sends it and the one that leaves it out for good.
    ``allowed``: sent anyway: how, and `host`, `why` and `sent_by` where known. ``skipped``: left out for good, and why when that was said."""

    run_id: str
    withheld: list[dict] = field(default_factory=list)
    allowed: list[dict] = field(default_factory=list)
    skipped: list[dict] = field(default_factory=list)
    #: A held file worth a word: not only the untracked `.env` beside the code.
    is_notable: bool = False
    #: Part of the list could not be read, so it may be short.
    is_unread: bool = False
    #: Each machine's pass over the run's output files, where it said so.
    sweeps: list[OutputSweep] = field(default_factory=list)

    def add_kept_outputs(self, rows: list[dict]) -> None:
        """What the run's own ``rows`` add to what its sweeps said (`OutputSweep.kept`): an SDK older than those rows, or
        more files than one lists. A file's row keeps the `meta` of its first upload, so the sweeps go first."""
        from .....held_files import mask_path

        by_path = {item["path"]: item for item in self.allowed}
        for name, row in find_newest(rows).items():
            kept, path = (row.get("meta") or {}).get("kept"), mask_path(name)
            if not name.startswith(OUTPUT_PREFIX) or not isinstance(kept, dict):
                continue
            item = by_path.get(path)
            if item is None:
                item = by_path[path] = {"path": path, "how": KEEP_SECRETS}
                self.allowed.append(item)
            if not item.get("sent_by"):
                add_reason(item, row)

    @property
    def allowed_outputs(self) -> list[dict]:
        return [item for item in self.allowed if str(item.get("path")).startswith(OUTPUT_PREFIX)]

    def describe_pending(self) -> str | None:
        """Which machines have not sent every output yet, in words; None when all are done."""
        left = [sweep for sweep in self.sweeps if sweep.is_open]
        if not left:
            return None
        parts = [
            _get_host(sweep) + (f" had {sweep.file_count:,} to send" if sweep.file_count else "") + (
                ", and a process the job started still runs there and holds its output, so they are sent when that ends"
                if sweep.is_held_open else ""
            ) for sweep in left
        ]  # fmt: skip
        return (
            f"Not all of this run's output files are stored yet: {'; '.join(parts)}. What is left follows while that "
            "machine is up, or when the next run starts on it. If it or its disk is gone, nobody can say what it had not "
            f"sent: {self._make_skip_all_command()} says that nothing more will come."
        )

    def describe_missing(self) -> str | None:
        """What no machine will send any more, and what to do about it; None when nothing is."""
        parts = [self._describe_short(sweep) for sweep in self.sweeps if sweep.is_short]
        return " ".join(parts) or None

    def _describe_short(self, sweep: OutputSweep) -> str:
        from .....held_files import make_allow_command

        if sweep.unlisted_because == MACHINE_STOPPED:
            return (
                f"Probe does not know which of this run's output files on {_get_host(sweep)} are missing, because the machine "
                f"stopped before it could look. This stays until {self._make_skip_all_command()} says that the run needs no "
                "more of them."
            )
        root = sweep.root or "<the run's folder>"
        cwd = f"--cwd {shlex.quote(root) if '<' not in root else root}"
        if sweep.unlisted_because is not None:
            why = (
                "another run wrote there at the same time" if sweep.unlisted_because == SHARED_FOLDER
                else "the job ended, and nothing on the machine could list its files then"
            )  # fmt: skip
            return (
                f"This run's output files in {root} on {_get_host(sweep)} are not all stored: {why}, so Probe cannot tell "
                f"which are its own and will not send them. To send one: `{make_allow_command(self.run_id, '<file>')} {cwd}`. "
                f"This stays until {self._make_skip_all_command()} says that the run needs no more of them."
            )
        shown = ", ".join(sweep.missing[:_MISSING_SHOWN])
        more = f" and {sweep.missing_count - _MISSING_SHOWN:,} more" if sweep.missing_count > _MISSING_SHOWN else ""
        first = sweep.missing[0] if sweep.missing else ALL_OUTPUTS
        return (
            f"{sweep.missing_count:,} of this run's output files in {root} on {_get_host(sweep)} are not stored: {shown}{more}. "
            "They changed or were removed after the job died, so Probe will not send them. To send one: "
            f"`{make_allow_command(self.run_id, first)} {cwd}`. To leave one out: the same with `--skip` and no `--cwd`. "
            f"{self._make_skip_all_command()} leaves out all of them."
        )

    def _make_skip_all_command(self) -> str:
        from .....held_files import make_skip_command

        return f'`{make_skip_command(self.run_id, ALL_OUTPUTS)} --why "<why>"`'


def _get_host(sweep: OutputSweep) -> str:
    return sweep.host or "one machine"


def find_newest(rows: list[dict]) -> dict[str, dict]:
    """Name -> its row: a file written again counts by its last bytes. Not a pointer: nothing went up for it."""
    rows = sorted(rows, key=lambda row: str(row.get("created_at") or ""))
    return {str(row.get("name")): row for row in rows if not row.get("is_reference")}


def fetch_held_list(client: Any, records: RunRecords, snapshot_meta: dict, *, should_list_added: bool = False) -> HeldList:
    """Every source's holds on the run of ``records``. `meta.allowed` lists the code files let through at capture. ``should_list_added``:
    the files somebody added with `--keep-secrets` too, which no capture held. A failed read never fails the caller."""
    from .....capture import code as _snapshot
    from .hold_sources import HOLD_SOURCES

    run_id = records.run_id
    out = HeldList(run_id, allowed=[
        {"path": item.get("path"), "how": item.get("how") or _snapshot.ALLOWED_BY_FILE}
        for item in snapshot_meta.get("allowed") or [] if isinstance(item, dict)
    ])
    for source in HOLD_SOURCES:
        try:
            holds = source.fetch_holds(records, snapshot_meta)
        except Exception:  # noqa: BLE001 -- said as unread, never as "nothing held"
            out.is_unread = True
            continue
        if not holds:
            continue
        try:
            ended = source.find_ended(client, run_id, holds)
        except Exception:  # noqa: BLE001 -- unread: every held file is still listed as held
            ended = [hold.ended for hold in holds]
        for hold, how in zip(holds, ended):
            if how == SKIPPED:
                item = {"path": hold.path, "why": records.find_skips().get(hold.path, {}).get("why")}
                out.skipped.extend([item] if item not in out.skipped else [])  # once, however many machines held it
            elif how is not None:
                out.allowed.append(_make_allowed(hold.path, how, hold.host, hold.ended_by or {}))
            else:
                out.withheld.append(_describe(run_id, hold))
                out.is_notable |= not hold.is_expected
    if not out.is_unread:
        _add_what_the_job_said(out, records.load_held_rows())
    if out.allowed or should_list_added:
        sent = SentFiles.fetch(records, snapshot_meta)
        sent.add_reasons(out.allowed)
        out.allowed += sent.list_added(out.allowed) if should_list_added else []
    return out


def _add_what_the_job_said(out: HeldList, rows: list[dict]) -> None:
    out.sweeps = fold_sweeps(rows)
    shown = {item["path"] for item in out.skipped}
    out.skipped += [
        {"path": path, "why": end.get("why")} for path, end in find_skips(rows).items()
        if path.startswith(OUTPUT_PREFIX) and path not in shown
    ]  # fmt: skip
    by_path: dict[str, dict] = {}
    for sweep in out.sweeps:
        for path, why in sweep.kept.items():
            by_path[path] = _make_allowed(path, KEEP_SECRETS, sweep.host, {"meta": {"kept": {"why": why}}})
    held = {hold.path for hold in fold_held_rows(rows)}
    for row in rows:
        end = row["meta"].get("ended") or {}
        path = str(end.get("path"))
        if end.get("how") == ALLOW_FILE and path.startswith(OUTPUT_PREFIX) and path not in held:  # a `LostOutputs` one
            by_path[path] = _make_allowed(path, ALLOW_FILE, row["meta"].get("host"), row)
    shown = {item["path"] for item in out.allowed}
    out.allowed += [item for path, item in by_path.items() if path not in shown]


def _make_allowed(path: str, how: str, host: str | None, row: Mapping[str, Any]) -> dict:
    return add_reason({"path": path, "how": how, **({"host": host} if host else {})}, row)


def _describe(run_id: str, hold: RunHold) -> dict:
    from .....capture import code as _snapshot
    from .....held_files import get_member_fields, make_allow_command, make_skip_command

    return {
        "path": hold.path,
        "held_because": _snapshot.describe_hold(hold.record),
        "lines": list(hold.record.get("lines") or []),
        # An archive's: `members` (each file inside with its rules and lines), `members_more`, `members_unread`.
        **get_member_fields(hold.record),
        "command": make_allow_command(run_id, hold.path),
        **({"command_note": "works once the run's code is uploaded"} if hold.is_uploading else {}),
        "skip_command": make_skip_command(run_id, hold.path),
        "is_alerted": hold.is_alerted,
        "is_expected": hold.is_expected,
        **({"host": hold.host} if hold.host else {}),  # two machines may each hold a file of this name
    }
