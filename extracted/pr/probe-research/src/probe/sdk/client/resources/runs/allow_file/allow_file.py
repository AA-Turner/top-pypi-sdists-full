"""client.runs.allow_file(): upload one file a run held back as a possible key (D14 c, rev 2; FO-3), or an output its job
died before it sent (twin: app/files/artifacts).

Any hold can be allowed (a rule, an unfinished scan, a key file's name, a key-like path, the opt-in policy), from any
HoldSource. The exact bytes go up, never redacted, with why; bytes other than the held ones are refused."""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any

from ..... import errors
from .hold_source import (
    LocalFile, RunHold, RunRecords, describe_skip, make_changed_error, make_not_landed_error,
)

#: The recorded reason when the caller gave none (`--why` is optional, D23).
DEFAULT_WHY = "allowed with probe run allow-file"
#: The most archives named when a path fits several.
_ARCHIVES_SHOWN = 10


@dataclass(frozen=True)
class AllowedFile:
    """What `allow_file` uploaded and where it pinned it."""

    run_id: str
    path: str
    sha256: str
    size: int
    #: Why it was held, in words ("looks like a GitHub token, line 3").
    held_because: str
    #: A vendor's key shape or a key file's name: if it is a real key, rotate it.
    is_known_key_shape: bool
    #: Storage already held these bytes (this run's or another's), so none were sent.
    is_already_stored: bool
    #: The list written, `.probeallow` or the clone's private one, or None (then ``run_only_reason`` says why).
    allow_file_path: str | None
    run_only_reason: str | None
    #: The reason recorded with the upload.
    why: str = DEFAULT_WHY
    #: It went up in parts, and the server still reads it back: it opens on the run once that is done.
    is_being_checked: bool = False
    #: Not held as a possible key: its job died before it was sent.
    is_lost: bool = False

    @property
    def is_in_shared_list(self) -> bool:
        """Is its line in `.probeallow`, which teammates get once it is committed?"""
        from .....capture.code import ALLOW_FILE

        return os.path.basename(self.allow_file_path or "") == ALLOW_FILE


def allow_file(
    client: Any, run: str, path: str, *, why: str | None = None, cwd: str | None = None, is_this_run_only: bool = False
) -> AllowedFile:
    """Upload ``path`` (relative to ``cwd``, the folder the run captured) into run ``run``, for ``why``. Refuses a
    per-run token, a path outside the folder, a file the run did not hold back, and one whose bytes differ from what
    the run recorded."""
    from .....capture import code as _snapshot
    from .....keep_secrets import get_keep_reason, use_keep_reason
    from .hold_sources import LOST_OUTPUTS

    refuse_run_token(client)
    reason = check_why(why) or get_keep_reason() or DEFAULT_WHY
    records = RunRecords(client, client.get_run(run))
    root = os.path.abspath(cwd or os.getcwd())
    with use_keep_reason(reason):
        try:
            file, hold = _find_file(run, path, root, records)
        except errors.BadArgument:
            _check_not_member(path, root, fetch_holds(records), records.run_id)
            raise
        sent = hold.source.send(client, records.run_id, file, hold, reason)
    saved, run_only = hold.source.save_allowance(file, hold, sent, is_this_run_only=is_this_run_only)
    return AllowedFile(
        run_id=records.run_id, path=sent.path, sha256=sent.sha256 or file.sha256,
        size=file.size if sent.size is None else sent.size, held_because=hold.source.describe(hold),
        is_known_key_shape=_snapshot.is_known_key_shape(hold.record), is_already_stored=sent.is_already_stored,
        allow_file_path=saved, run_only_reason=run_only, why=reason, is_being_checked=sent.is_being_checked,
        is_lost=hold.source is LOST_OUTPUTS,
    )


def refuse_run_token(client: Any) -> None:
    from .....settings.settings import RUN_TOKEN_PREFIX

    if str(getattr(client.settings, "token", "") or "").startswith(RUN_TOKEN_PREFIX):
        raise errors.BadArgument(
            "a run's own token cannot allow a held-back file: run `probe run allow-file` from your own shell",
            argument="token",
        )


def check_why(why: str | None) -> str | None:
    """``why`` as it can be recorded, or None when none was given."""
    from ......foundation.keep_secrets import KeepReasonError
    from .....keep_secrets import to_keep_reason

    try:
        return to_keep_reason(why) if why is not None else None
    except KeepReasonError as exc:
        raise errors.BadArgument(str(exc), argument="why") from None


def fetch_holds(records: RunRecords) -> list[RunHold]:
    """Every file the run held back, code and outputs, then the outputs no recovery could send."""
    from .hold_sources import HOLD_SOURCES, LOST_OUTPUTS

    return [hold for source in (*HOLD_SOURCES, LOST_OUTPUTS) for hold in source.fetch_holds(records)]


def _find_file(run: str, path: str, cwd: str, records: RunRecords) -> tuple[LocalFile, RunHold]:
    """The file ``path`` names and the run's hold on it. A path the run held is checked against its own holds only;
    another path (a copy, a file moved since) must hold a held file's very bytes."""
    holds = fetch_holds(records)
    named: list[tuple[LocalFile, RunHold]] = []
    others: list[tuple[LocalFile, RunHold]] = []
    gone: list[errors.BadArgument] = []
    misplaced: list[errors.BadArgument] = []
    problems: list[errors.BadArgument] = []
    read: dict[tuple[str, str], LocalFile] = {}
    for source in {id(hold.source): hold.source for hold in holds}.values():
        mine = [hold for hold in holds if hold.source is source]
        try:
            places = source.list_places(path, cwd)
        except errors.BadArgument as exc:
            problems.append(exc)
            continue
        for root, rel in places:
            here = [hold for hold in mine if source.is_path_of(hold, root, rel)]
            if os.path.lexists(os.path.join(root, rel)):
                if (root, rel) not in read:
                    read[root, rel] = LocalFile.read(root, rel)
                file = read[root, rel]
                named += [(file, hold) for hold in here]
                others += [(file, hold) for hold in mine if hold not in here and source.can_be_elsewhere]
            elif here:
                why = f"{os.path.join(root, rel)} is not there to upload. {describe_skip(run, here[0].path)}"
                gone.append(errors.BadArgument(why, argument="path"))
        if (error := source.make_misplaced_error(path, cwd, mine)) is not None:
            misplaced.append(error)
    found = [(file, hold) for file, hold in named if _is_same_file(file, hold)]
    if not named:  # a size alone never tells a file at another path
        found = [(file, hold) for file, hold in others if hold.sha256 and _is_same_file(file, hold)]
    if found:
        return min(found, key=lambda pair: (pair[1].path != path, pair[1].ended is not None, pair[1].sha256 is None))
    if named:
        file, hold = named[-1]
        raise make_changed_error(run, file.rel, file.size, hold)
    known = [*gone, *misplaced, *problems]  # what is wrong with this very file first
    raise known[0] if known else _find_code_problem(records, holds) or make_not_held_error(path, holds)


def _is_same_file(file: LocalFile, hold: RunHold) -> bool:
    return hold.source.has_bytes_of(hold, file) is (None if hold.sha256 is None else True)


def _find_code_problem(records: RunRecords, holds: list[RunHold]) -> errors.BadArgument | None:
    """Why the run's code snapshot can list no held file yet, or ever."""
    from ......generated.code_state import SNAPSHOT_ID_KEY

    code = records.load_code()
    snapshot_id = code.get(SNAPSHOT_ID_KEY)
    if not records.has_code_record and not holds:
        return errors.BadArgument(
            "this run has no code record yet (its outbox may still be sending it): try again once it lands",
            argument="run",
        )
    if snapshot_id is None:
        return None
    if not code.get("base_commit"):
        return errors.BadArgument(
            "this run's code is not in git, so none of it was stored: commit it first, if you may commit here", argument="run"
        )
    if all((row.get("meta") or {}).get(SNAPSHOT_ID_KEY) != snapshot_id for row in records.load_snapshot_rows()):
        return make_not_landed_error()
    return None


def make_not_held_error(path: str, holds: list[RunHold]) -> errors.BadArgument:
    from ......generated.held_outputs import ALL_OUTPUTS
    from ......generated.hold_reasons import quote_name

    others = sorted({hold.path for hold in holds} - {ALL_OUTPUTS})
    listed = f"; held back on it: {', '.join(quote_name(other) for other in others[:5])}" if others else ""
    return errors.BadArgument(f"{quote_name(path)} was not held back on this run{listed}", argument="path")


def _check_not_member(path: str, root: str, holds: list[RunHold], run_id: str) -> None:
    """A file inside a held archive never goes up alone: raises with the archive's own command, or with every archive
    it may be in when the path fits several."""
    from ......generated.hold_reasons import quote_name
    from .....capture.outputs import OUTPUT_PREFIX
    from .....held_files import find_archives, make_allow_command, make_member_name

    paths = [path]
    for source in {id(hold.source): hold.source for hold in holds}.values():
        try:
            places = source.list_places(path, root)
        except errors.BadArgument:  # a member's name may start with `/` or `..`
            continue
        if any(source.is_path_of(hold, *place) for hold in holds if hold.source is source for place in places):
            return  # a held file itself: why it cannot go up was said
        paths += [name for _, rel in places for name in (rel, OUTPUT_PREFIX + rel)]  # an output is listed under `outputs/`
    archives = find_archives(paths, [hold.record for hold in holds])
    if not archives:
        return
    asked = quote_name(make_member_name(path))
    if len(archives) == 1:
        said = f"{asked} is inside {quote_name(archives[0])}, which goes up whole: `{make_allow_command(run_id, archives[0])}`"
    else:
        listed = ", ".join(quote_name(archive) for archive in archives[:_ARCHIVES_SHOWN])
        more = f" and {len(archives) - _ARCHIVES_SHOWN} more" if len(archives) > _ARCHIVES_SHOWN else ""
        said = f"{asked} may be inside {len(archives)} held archives: {listed}{more}. Each goes up whole: give the path of the one you mean"
    raise errors.BadArgument(said, argument="path") from None
