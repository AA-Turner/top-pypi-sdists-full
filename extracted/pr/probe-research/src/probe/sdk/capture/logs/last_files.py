"""The files a job left when it died, listed by the log helper the moment it sees the death: the recovery's plan
(`outputs/plan.py`; `outputs/DESIGN.md`, "What a recovery may send").

STDLIB ONLY, as `logs.py`: the helper runs without the package.
"""

from __future__ import annotations

import contextlib
import hashlib
import json
import os
import time

OPAQUE_POLICY_ENV = "PROBE_ARTIFACT_OPAQUE_POLICY"
#: A list that is not done by then is cut, as a sweep's own is.
LIST_SECONDS_MAX = 600.0
#: A file's proof covers this much of its start and as much of its end: all of a file up to twice that.
PROOF_BYTES = 512 * 1024
#: A file time this little after the death still counts as the job's: the kernel stamps files by a clock of up to 10 ms.
CLOCK_GRAIN_NS = 10_000_000
#: The proofs taken: of the files written last, as a file that still grows is one of them.
PROOF_FILES_MAX = 2_000
PROOF_SECONDS_MAX = 2.0
#: For the first of them, before the plan is on the disk: the launch script's own log may grow at any moment.
FIRST_PROOF_SECONDS_MAX = 0.05


def get_plan_path(baseline: str) -> str:
    return os.path.splitext(baseline)[0] + ".sweep.json"


def make_proof(read, size: int) -> str:
    """What tells that a file still begins with the ``size`` bytes it had: ``read(offset, count)`` gives them."""
    tail_at = max(PROOF_BYTES, size - PROOF_BYTES)
    return hashlib.sha256(read(0, min(size, PROOF_BYTES)) + read(tail_at, max(0, size - tail_at))).hexdigest()


def save_plan(record: dict, ended_at_ns: int, *, should_replace: bool = False) -> bool:
    """Write the dead job's plan: the files of its folder that are new or changed since it opened, each with its size and
    time. ``ended_at_ns``: when nobody of the job was left to write; `late` has the files changed after it, whoever by,
    and `unkept` those changed after the job itself was gone, which its keep reason does not cover. A plan of its own
    sweep stays as it is, and only gets the proofs (``should_replace``: this one was made here, at the death; the job had
    left a process that has ended now). None where a normal close would not sweep, or where files may be another's: a folder shared with another
    run, a program that went on after its close. True: this made it."""
    baseline_path = record.get("baseline")
    if not record.get("sweeps") or not baseline_path or record.get("is_close_over") or record.get("is_swept"):
        return False
    path = get_plan_path(baseline_path)
    is_new, last_ns = should_replace or not os.path.lexists(path), None
    if not is_new:
        plan = _read_json(path)
    elif record.get("shared_with"):
        return False
    else:
        plan, last_ns = _make_plan(record, _read_json(baseline_path), ended_at_ns, _read_json(path) if should_replace else None)
        _add_proofs(record["root"], plan, FIRST_PROOF_SECONDS_MAX, last_ns)
        write_whole(path, json.dumps(plan))  # before the other proofs: they read many files
    if _add_proofs(record["root"], plan, PROOF_SECONDS_MAX, last_ns):
        write_whole(path, json.dumps(plan))
    return is_new


def write_whole(path: str, text: str) -> None:
    """The old file or the new one, whatever is cut: `foundation.durable.write_text_atomic`, which cannot be read here."""
    temporary = f"{path}.{os.getpid()}.tmp"
    try:
        fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w") as fh:
            fh.write(text)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(temporary, path)
    except OSError:
        with contextlib.suppress(OSError):
            os.unlink(temporary)
        raise
    with contextlib.suppress(OSError):
        folder = os.open(os.path.dirname(path), os.O_RDONLY)
        try:
            os.fsync(folder)
        finally:
            os.close(folder)


def _read_json(path: str) -> dict:
    with open(path, encoding="utf-8") as fh:
        body = json.load(fh)
    if not isinstance(body, dict):
        raise ValueError(f"{path} holds no object")
    return body


def _make_plan(record: dict, baseline: dict, ended_at_ns: int, at_death: dict | None) -> tuple[dict, int]:
    """More files than the sweep would list, never fewer: what the package alone can tell (`.probeignore`, Probe's own
    folders) the recovery takes out. ``at_death``: the plan made then. Also the last file time that counts as the job's."""
    listed, is_truncated, ahead_ns = _list_files(record["root"], record["listing"])
    files = {rel: info for rel, info in listed.items() if baseline.get(rel) != _get_facts(info)}
    ended_at_ns += ahead_ns
    last_ns = ended_at_ns + CLOCK_GRAIN_NS
    if at_death is None:
        # By `st_ctime` alone: a copy can bring an old `st_mtime`, and to hold one file too many loses nothing.
        unkept = [rel for rel, info in files.items() if info.st_ctime_ns > ended_at_ns]
    else:
        covered = at_death["files"].keys() - {*at_death["late"], *at_death["unkept"]}
        unkept = [rel for rel, info in files.items() if rel not in covered or at_death["files"][rel] != _get_facts(info)]
    plan = {
        "files": {rel: _get_facts(info) for rel, info in files.items()},
        # None where the clock is ahead: that is known only to the time the list took, and the job's own go first.
        "late": [] if ahead_ns else [rel for rel, info in files.items() if _get_time(info) > last_ns],
        "unkept": unkept,
        "logged": {},
        "keep_reason": record.get("keep_secrets"),
        "is_opaque_blocked": os.environ.get(OPAQUE_POLICY_ENV) == "block",
        "is_truncated": is_truncated,
        "proofs": {},
    }
    return plan, last_ns


def _get_facts(info: os.stat_result) -> list[int]:
    return [info.st_size, info.st_mtime_ns]


def _get_time(info: os.stat_result) -> int:
    """The earlier of its two: a `chmod` moves only `st_ctime`, and a file may have been given any `st_mtime`."""
    return min(info.st_mtime_ns, info.st_ctime_ns)


def _list_files(root: str, listing: dict) -> tuple[dict[str, os.stat_result], bool, int]:
    """`outputs/walk.py` `_walk`, with the rules that ``listing`` spells out. Also how far the folder's clock is known to
    be ahead of this machine's, as a file server's can be: a file there has a time that has not come yet here."""
    skip_names, skip_paths = set(listing["skip_names"]), set(listing["skip_paths"])
    deadline = time.monotonic() + LIST_SECONDS_MAX
    found: dict[str, os.stat_result] = {}
    ahead_ns = 0
    cut = len(root.rstrip(os.sep)) + 1
    stack = [root]
    while stack:
        directory = stack.pop()
        try:
            entries = os.scandir(directory)
        except FileNotFoundError:
            continue
        except OSError:
            if directory == root:
                raise  # nobody can say what is in it
            continue
        with entries:
            for entry in entries:
                if listing["is_home"] and directory == root and entry.name.startswith("."):
                    continue
                try:
                    if entry.is_dir(follow_symlinks=False):
                        if entry.name not in skip_names and entry.path not in skip_paths:
                            stack.append(entry.path)
                        continue
                    if not entry.is_file(follow_symlinks=False):
                        continue
                    info = entry.stat(follow_symlinks=False)
                except OSError:
                    continue
                if len(found) >= listing["max_files"]:
                    return found, True, ahead_ns
                ahead_ns = max(ahead_ns, info.st_ctime_ns - time.time_ns())  # nobody can set this time
                found[entry.path[cut:].replace(os.sep, "/")] = info
        if time.monotonic() > deadline:
            return found, True, ahead_ns
    return found, False, ahead_ns


def _add_proofs(root: str, plan: dict, seconds: float, last_ns: int | None) -> bool:
    """For the files written last. A file that is not as listed gets none, unless that too was by ``last_ns`` (the
    shell's own `Killed`, in the log): then it is listed as it is now. By `st_ctime`: a copy can bring an old `st_mtime`.
    True: it added some."""
    files, proofs = plan["files"], plan["proofs"]
    known, late = len(proofs), set(plan["late"])
    deadline = time.monotonic() + seconds
    for rel in sorted(files, key=lambda rel: files[rel][1], reverse=True)[:PROOF_FILES_MAX]:
        if rel in proofs or rel in late:
            continue
        if time.monotonic() > deadline:
            break
        with contextlib.suppress(OSError, ValueError):
            fd = os.open(os.path.join(root, rel), os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
            try:
                info = os.fstat(fd)
                facts = _get_facts(info)
                if facts != files[rel]:
                    if last_ns is None or info.st_ctime_ns > last_ns:
                        continue
                    plan["unkept"].append(rel)
                proofs[rel], files[rel] = make_proof(lambda at, count: _read_at(fd, at, count), info.st_size), facts
            finally:
                os.close(fd)
    return len(proofs) > known


def _read_at(fd: int, offset: int, count: int) -> bytes:
    pieces = []
    while count > 0 and (piece := os.pread(fd, count, offset)):
        pieces.append(piece)
        offset, count = offset + len(piece), count - len(piece)
    return b"".join(pieces)
