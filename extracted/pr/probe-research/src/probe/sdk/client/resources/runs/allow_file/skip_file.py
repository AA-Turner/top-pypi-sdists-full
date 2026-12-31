"""client.runs.skip_file(): leave one held-back file out of a run for good (`probe run allow-file --skip`; twin:
app/files/artifacts). Nothing is sent, so it works when the bytes are gone, and it is the answer for a real key. An
output no recovery could send is left out the same way, and `outputs/` leaves out all that the run still waits for."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from probe.generated.api_paths import RUN_ARTIFACTS

from ......generated.held_outputs import SKIPPED
from ..... import errors
from .....capture.outputs import OUTPUT_PREFIX, make_ended_row
from .....held_files import mask_path
from .allow_file import check_why, fetch_holds, make_not_held_error, refuse_run_token
from .hold_source import RunHold, RunRecords


@dataclass(frozen=True)
class SkippedFile:
    """What `skip_file` left out."""

    run_id: str
    #: As the run shows it: any key in it hidden.
    path: str
    why: str | None
    #: The held files this ended that share the shown path once the key in theirs is hidden; 1 for any other path.
    file_count: int = 1
    #: Not held as a possible key: its job died before it was sent.
    is_lost: bool = False


def skip_file(client: Any, run: str, path: str, *, why: str | None = None) -> SkippedFile:
    """Leave the file run ``run`` held back at ``path`` (as `probe run check` lists it) out for good, whichever machine
    held it and whatever its bytes, then and later. The row it writes records who, when and ``why``; `probe run
    allow-file` can still send the file. Refuses a per-run token, and a path the run did not hold."""
    from .hold_sources import LOST_OUTPUTS

    refuse_run_token(client)
    reason = check_why(why)
    row = client.get_run(run)
    run_id = str(row["id"])
    holds = fetch_holds(RunRecords(client, row))
    shown = _find_shown_path(path, holds)
    named = [hold for hold in holds if hold.path == shown]
    left = [hold for hold in named if hold.source.find_ended(client, run_id, [hold])[0] in (None, SKIPPED)]
    if not left:
        raise errors.BadArgument(f"{shown} was sent: it is on the run already", argument="path")
    client.transport.post(RUN_ARTIFACTS.format(run_ref=run_id), make_ended_row(shown, SKIPPED, why=reason))
    # Nothing else tells two such files apart, so one command leaves out both: the caller is told.
    file_count = len({hold.sha256 or hold.size for hold in left}) if "<" in shown else 1
    return SkippedFile(run_id, shown, reason, file_count, is_lost=all(hold.source is LOST_OUTPUTS for hold in left))


def _find_shown_path(path: str, holds: list[RunHold]) -> str:
    """The path the run shows for the file: as given, or an output named as it is in the run's output folder."""
    shown = {hold.path for hold in holds}
    plain = path.replace("\\", "/").removeprefix("./")
    for candidate in (path, plain, mask_path(plain), OUTPUT_PREFIX + plain, mask_path(OUTPUT_PREFIX + plain), plain.rstrip("/") + "/"):
        if candidate in shown:
            return candidate
    raise make_not_held_error(path, holds)
