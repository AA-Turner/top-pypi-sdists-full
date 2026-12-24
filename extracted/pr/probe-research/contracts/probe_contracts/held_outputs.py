"""Which of a run's held output files are still held (agent feedback FO-3): one rule for `probe run check` (the agent's
copy, `probe.generated.held_outputs`), the server's count and the dashboard's ZIP (its twin, `held-outputs.ts`; both
read `held_outputs_vectors.json`). Stdlib only.

Only the rows with no bytes under `probe/held/` say it. The file's own row cannot: the run keeps one row per name, and
each upload replaces its bytes, whoever sent it.

- `probe/held/outputs/<path>`, `meta.withheld`: a machine held the file. A later one from the same machine and place
  replaces it: that place rewrote the file.
- `probe/held/sent/outputs/<path>`, `meta.ended`: that hold is over, and `how`. Bytes that were sent end every
  machine's hold on those bytes at that path, whenever it is recorded. A file left out for good (`skip`) ends every
  hold at its path, whatever the bytes, until a file there is sent after all; a code file held in the run's snapshot can
  be left out the same way.
- `probe/held/sent/sweep/<id>`, `meta.sweep`: a machine began to send the run's outputs, or is done: nothing more
  follows, and what it could not send is in `missing`. A reader older than these rows skips them: their `meta.ended`
  names no path. A person or agent settles what is missing the same way as a held file: by sending it, or leaving it
  out, one path or `outputs/` for all of it."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field, replace
from typing import Any

HELD_PREFIX = "probe/held/"
ENDED_PREFIX = HELD_PREFIX + "sent/"
SWEEP_PREFIX = ENDED_PREFIX + "sweep/"
#: `GET /v1/server/features`: this server's readers know the sweep rows. The SDK writes them to no other.
SWEEP_FEATURE = "run_output_sweeps"
#: What a run lacks while a sweep of it is not over, in `probe run check` and the reproduce view.
PENDING_OUTPUTS = "pending_outputs"

#: What a run lacks once a sweep of it is over and could not send every file. Nothing more follows by itself.
MISSING_OUTPUTS = "missing_outputs"

#: A sweep's row names at most this many files it kept, or could not send; the files' own rows and the run's
#: `outputs-manifest.json` say the rest.
FILES_LISTED_MAX = 100
#: As the path of an end: every output of the run that is not on it, named or not.
ALL_OUTPUTS = "outputs/"

#: Why nobody can say which files were the run's: no list of them was made or is left, or another run wrote there too.
NO_LIST = "no_list"
SHARED_FOLDER = "shared_folder"
#: The run's machine is gone, before it could look. No row says it, so a reader adds it (`make_unswept_rows`).
MACHINE_STOPPED = "machine_stopped"

#: How a hold ended. `allow-file`: a person or agent sent those bytes; the other two are the job's own later close.
ALLOW_FILE = "allow-file"
KEEP_SECRETS = "keep-secrets"
#: The job wrote other bytes there, which went up.
REPLACED = "replaced"
#: A person or agent left the file out for good: nothing was sent.
SKIPPED = "skip"
#: The ends that sent a held file: somebody chose to, so an earlier skip of its path no longer stands.
_SENT = (ALLOW_FILE, KEEP_SECRETS)


@dataclass(frozen=True)
class OutputHold:
    """One file a machine held back. ``ended``: how the hold ended, or None while the file is still held."""

    path: str
    record: dict[str, Any]
    host: str | None = None
    #: Its place on that machine, with any key in it masked.
    source_path: str | None = None
    ended: str | None = None
    #: The row that ended it: whose it is, and why.
    ended_by: Mapping[str, Any] | None = None

    @property
    def content(self) -> str | None:
        """Its bytes as far as they are known: the digest, or for a file never read its size."""
        return _get_content(self.record)

    @property
    def is_masked(self) -> bool:
        """Two files can share a masked path, so there the bytes tell them apart."""
        return "<" in self.path


def fold_held_rows(rows: Iterable[Mapping[str, Any]]) -> list[OutputHold]:
    """Every hold of a run, from its rows (`name`, `meta`) oldest first. A client writes them, so anything malformed is
    skipped."""
    holds: dict[tuple, OutputHold] = {}
    keys_of: dict[str, dict[tuple, None]] = {}
    sent: dict[tuple[str, str], Mapping[str, Any]] = {}  # (path, digest) that went up, and the row that says so
    skipped: set[str] = set()
    for row in rows:
        meta = row["meta"]
        if not isinstance(meta, dict):
            continue
        record, end = meta.get("withheld"), meta.get("ended")
        if isinstance(record, dict) and isinstance(record.get("path"), str):
            hold = OutputHold(record["path"], record, _get_text(meta, "host"), _get_text(meta, "source_path"))
            sender = sent.get((hold.path, _get_text(record, "sha256") or ""))
            ended = SKIPPED if hold.path in skipped else None
            if sender is not None:
                ended = str(sender["meta"]["ended"].get("how"))
            key = (hold.path, hold.host, hold.source_path, hold.content if hold.is_masked else None)
            holds[key] = replace(hold, ended=ended, ended_by=sender)
            keys_of.setdefault(hold.path, {})[key] = None
        elif isinstance(end, dict) and isinstance(end.get("path"), str):
            path, how, sha256 = end["path"], str(end.get("how")), _get_text(end, "sha256")
            if how == SKIPPED:
                skipped.add(path)
            elif how in _SENT:
                skipped.discard(path)
            if how != SKIPPED and sha256 and how != REPLACED:
                sent[path, sha256] = row
            for key in keys_of.get(path, ()):
                # A file left out can still be sent, or written again: that is the last word on it.
                is_open = holds[key].ended is None or (holds[key].ended == SKIPPED and how != SKIPPED)
                if is_open and _is_ended_by(holds[key], end, meta):
                    holds[key] = replace(holds[key], ended=how, ended_by=row)
    return list(holds.values())


def find_skips(rows: Iterable[Mapping[str, Any]]) -> dict[str, dict[str, Any]]:
    """Each path left out for good, a code file's too, and its record (`why`, when one was given)."""
    skips: dict[str, dict[str, Any]] = {}
    for row in rows:  # oldest first
        end = row["meta"].get("ended") if isinstance(row["meta"], dict) else None
        if not isinstance(end, dict) or not isinstance(end.get("path"), str):
            continue
        if end.get("how") == SKIPPED:
            skips[end["path"]] = end
        elif end.get("how") in _SENT:
            skips.pop(end["path"], None)
    return skips


@dataclass(frozen=True)
class OutputSweep:
    """One machine's pass over the run's output files, at its close or after it was killed. ``id``: the same for both
    of its rows."""

    id: str
    host: str | None = None
    #: The machine is done: nothing more follows.
    is_over: bool = False
    #: The job is gone, and a process it started still writes: its files are listed again when that ends.
    is_held_open: bool = False
    #: How many files it had to look at, when it began.
    file_count: int | None = None
    #: What it sent though it looked like it holds a key, as the run keeps secrets: path, masked, to why. Said here
    #: because the file's own row keeps the `meta` of its first upload. At most `FILES_LISTED_MAX`.
    kept: dict[str, str] = field(default_factory=dict)
    #: The folder the run wrote to, masked.
    root: str | None = None
    #: What it could not send, masked, at most `FILES_LISTED_MAX`; ``missing_count`` is all of them.
    missing: tuple[str, ...] = ()
    missing_count: int = 0
    #: `NO_LIST`, `SHARED_FOLDER` or `MACHINE_STOPPED`: nobody can say what is missing, so no file sent by hand settles it.
    unlisted_because: str | None = None
    #: A person or agent left out what is not here, whatever it is.
    is_left_out: bool = False

    @property
    def is_open(self) -> bool:
        return not self.is_over and not self.is_left_out

    @property
    def is_short(self) -> bool:
        """Is it over without every file, and nobody settled that?"""
        return self.is_over and not self.is_left_out and (self.missing_count > 0 or self.unlisted_because is not None)

    def to_meta(self) -> dict[str, Any]:
        """The row's `meta`. The empty `ended` files the row with the held ones, out of every file list."""
        said = {
            "file_count": self.file_count, "kept": dict(list(self.kept.items())[:FILES_LISTED_MAX]), "root": self.root,
            "missing": list(self.missing[:FILES_LISTED_MAX]), "missing_count": self.missing_count,
            "unlisted_because": self.unlisted_because,
        }  # fmt: skip
        if self.is_held_open:
            said["is_held_open"] = True
        sweep = {"id": self.id, "is_over": self.is_over, **{key: value for key, value in said.items() if value}}
        return {"ended": {}, "host": self.host, "sweep": sweep}


def make_unswept_rows(hosts: Iterable[str]) -> list[dict[str, Any]]:
    """The row each machine in ``hosts`` could not write any more (the run's `unswept_hosts`; "" when it has no name), to
    read behind the run's own: the server leaves out a host once somebody has settled `outputs/`."""
    return [
        {"meta": OutputSweep(f"{MACHINE_STOPPED}:{host}", host or None, is_over=True, unlisted_because=MACHINE_STOPPED).to_meta()}
        for host in hosts
    ]  # fmt: skip


def fold_sweeps(rows: Iterable[Mapping[str, Any]]) -> list[OutputSweep]:
    """Every sweep of a run, from the same rows, oldest first: over once a row says so, in whichever order its two came.
    ``missing`` without what was sent by hand or left out since."""
    sweeps: dict[str, OutputSweep] = {}
    settled: set[str] = set()
    for row in rows:
        meta = row["meta"]
        if not isinstance(meta, dict):
            continue
        sweep, end = meta.get("sweep"), meta.get("ended")
        if isinstance(sweep, dict) and isinstance(sweep.get("id"), str):
            before = sweeps.get(sweep["id"]) or OutputSweep(sweep["id"])
            sweeps[before.id] = _add_sweep_row(before, sweep, _get_text(meta, "host"))
        elif isinstance(end, dict) and isinstance(end.get("path"), str) and end.get("how") in (ALLOW_FILE, SKIPPED):
            if end["path"] == ALL_OUTPUTS:
                sweeps = {key: replace(sweep, is_left_out=True) for key, sweep in sweeps.items()}
            settled.add(end["path"])
    return [_drop_settled(sweep, settled) for sweep in sweeps.values()]


def find_open_sweeps(rows: Iterable[Mapping[str, Any]]) -> list[OutputSweep]:
    """Those that may still send something, by their own word alone: what became of a stored file later says nothing."""
    return [sweep for sweep in fold_sweeps(rows) if sweep.is_open]


def find_short_sweeps(rows: Iterable[Mapping[str, Any]]) -> list[OutputSweep]:
    """Those that are over and could not send every file."""
    return [sweep for sweep in fold_sweeps(rows) if sweep.is_short]


def _add_sweep_row(before: OutputSweep, sweep: Mapping[str, Any], host: str | None) -> OutputSweep:
    file_count, kept, missing = sweep.get("file_count"), sweep.get("kept"), sweep.get("missing")
    names = tuple(name for name in missing if isinstance(name, str)) if isinstance(missing, list) else ()
    count = sweep.get("missing_count")
    return replace(
        before,
        host=host or before.host,
        is_over=before.is_over or sweep.get("is_over") is True,
        is_held_open=sweep.get("is_held_open") is True,  # as its last row says
        file_count=file_count if isinstance(file_count, int) else before.file_count,
        kept={**before.kept, **(_get_texts(kept) if isinstance(kept, dict) else {})},
        root=_get_text(sweep, "root") or before.root,
        missing=names or before.missing,
        missing_count=max(len(names), count if isinstance(count, int) else 0) or before.missing_count,
        unlisted_because=_get_text(sweep, "unlisted_because") or before.unlisted_because,
    )


def _drop_settled(sweep: OutputSweep, settled: set[str]) -> OutputSweep:
    left = tuple(path for path in sweep.missing if path not in settled)
    return replace(sweep, missing=left, missing_count=sweep.missing_count - len(sweep.missing) + len(left))


def _is_ended_by(hold: OutputHold, end: Mapping[str, Any], meta: Mapping[str, Any]) -> bool:
    how = end.get("how")
    if how == SKIPPED:
        return True
    is_same_content = _get_content(end) == hold.content
    if is_same_content and _get_text(end, "sha256") and how != REPLACED:
        return True  # those bytes went up under this name, from whichever machine
    if (_get_text(meta, "host"), _get_text(meta, "source_path")) != (hold.host, hold.source_path):
        return False
    # The job's own later close speaks for its place whatever was there; `allow-file` only for the bytes it sent.
    return is_same_content or (how != ALLOW_FILE and not hold.is_masked)


def _get_content(record: Mapping[str, Any]) -> str | None:
    size = record.get("size")
    return _get_text(record, "sha256") or (str(size) if isinstance(size, int) else None)


def _get_texts(record: Mapping[str, Any]) -> dict[str, str]:
    return {key: value for key, value in record.items() if isinstance(value, str)}


def _get_text(record: Mapping[str, Any], key: str) -> str | None:
    value = record.get(key)
    return value if isinstance(value, str) else None
