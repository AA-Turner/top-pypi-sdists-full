"""How the policy's link of one launch turned out (D7), told twice: an echo at the top of the task's `run` (so `sky
exec` and recoveries show it) and a status file the queue reader forwards with its report (policy health, unlinked).

Status file: `~/.sky/probe-status/policy.json` of the user the SkyPilot API server runs as: `/root/.sky/...` on the
chart (the state volume's `.sky` subPath, so `.sky/probe-status` mounts alone, read-only), `<HOME>/.sky/...` on a VM:
    {"version": 1, "updated_at": "<UTC ISO>",
     "outcomes": {"<outcome>": {"count": <int, since the file was made>, "last_at": "<UTC ISO>",
                                "last_request": "jobs.launch", "last_detail": "<= 200 chars>"}, ...},
     "last": {"outcome": ..., "at": ..., "request": ..., "detail": ...},
     "chain": {"wrapper": "active" | "unavailable", "team_policy": "<the team's admin policy, '' for none>",
               "updated_at": ...}}
Outcomes not seen yet are absent; `chain` is the admin-policy chain's state (D6 of skypilot-policy-chaining). Every API server process writes it under an flock, read-merge-replace; a launch waits
0.5 s at most for it (a count held up by a stuck writer lands late, never on the launch).
"""

from __future__ import annotations

import enum
import json
import os
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path

STATUS_VERSION = 1
STATUS_FOLDER = "probe-status"
STATUS_FILE = "policy.json"
_DETAIL_CHARS = 200
_CONTROL = re.compile(r"[\x00-\x1f\x7f]+")


class LinkOutcome(str, enum.Enum):
    """One launch's link; the value is what the status file and the reader carry. `str, Enum`, not `compat`:
    the server installs this package without its dependencies (3.10's `compat` needs `tomli`)."""

    LINKED = "linked"
    NO_PROJECT = "no_project"
    UNKNOWN_PROJECT = "unknown_project"
    FOREIGN_RUN = "foreign_run"
    PROBE_UNREACHABLE = "probe_unreachable"
    KEY_REFUSED = "key_refused"

    @property
    def is_probe_failure(self) -> bool:
        """Probe did not give an answer the job can use: later tasks of the request need not ask again."""
        return self in (LinkOutcome.PROBE_UNREACHABLE, LinkOutcome.KEY_REFUSED)


class ChainState(str, enum.Enum):
    """Whether Probe's plugin wrapped SkyPilot's policy loader, so a team's own `admin_policy` runs before Probe's
    link (D1); `unavailable`: Probe links only while `admin_policy` is its own."""

    ACTIVE = "active"
    UNAVAILABLE = "unavailable"


def describe_outcome(outcome: LinkOutcome, detail: str = "") -> str:
    """The job-log line: one line, no control characters."""
    detail = clean_detail(detail)
    if outcome is LinkOutcome.LINKED:
        text = f"probe: this job records to Probe run {detail}"
    elif outcome is LinkOutcome.NO_PROJECT:
        text = "probe: not recorded in Probe: the job sets no PROBE_PROJECT or PROBE_RUN_ID"
    elif outcome is LinkOutcome.UNKNOWN_PROJECT:
        text = (
            f'probe: not recorded in Probe: PROBE_PROJECT "{detail}" names no project of this team'
        )
    elif outcome is LinkOutcome.FOREIGN_RUN:
        text = f"probe: not recorded in Probe: PROBE_RUN_ID {detail} is not a run of this team"
    elif outcome is LinkOutcome.KEY_REFUSED:
        text = (f"probe: not recorded in Probe: Probe refused the key of this SkyPilot server ({detail}); "
                "an admin re-runs probe compute connect")  # fmt: skip
    else:
        text = f"probe: not recorded in Probe: Probe did not answer when the job was submitted ({detail})"
    return text


def clean_detail(text: str) -> str:
    return _CONTROL.sub(" ", text or "").strip()[:_DETAIL_CHARS]


def get_status_path() -> Path:
    return Path.home() / ".sky" / STATUS_FOLDER / STATUS_FILE


def save_outcome(
    outcome: LinkOutcome, *, request_name: str, detail: str = "", path: Path | None = None,
    now: datetime | None = None,
) -> None:  # fmt: skip
    """Count `outcome` in the status file. Raises OSError/ValueError; the caller fails open."""

    def count(status: dict, at: str) -> None:
        entry = {"last_at": at, "last_request": request_name, "last_detail": clean_detail(detail)}
        seen = status["outcomes"].get(outcome.value)
        seen = seen if isinstance(seen, dict) else {}
        number = seen.get("count") if isinstance(seen.get("count"), int) else 0
        status["outcomes"][outcome.value] = {"count": number + 1, **entry}
        status["last"] = {"outcome": outcome.value, "at": at, "request": request_name,
                          "detail": entry["last_detail"]}  # fmt: skip

    _update_status(count, path, now)


def get_chain_state(path: Path | None = None) -> dict:
    """The chain's state as the status file holds it now ({} when none)."""
    chain = _load_status(get_status_path() if path is None else path).get("chain")
    return chain if isinstance(chain, dict) else {}


def save_chain_state(
    wrapper: ChainState | None = None, *, team_policy: str | None = None, path: Path | None = None,
    now: datetime | None = None,
) -> None:  # fmt: skip
    """Merge the chain's state into the status file (D6): `wrapper` when given, `team_policy` when given ("" for
    none). Raises OSError/ValueError; the caller fails open."""

    def merge(status: dict, at: str) -> None:
        chain = status.get("chain") if isinstance(status.get("chain"), dict) else {}
        if wrapper is not None:
            chain["wrapper"] = wrapper.value
        if team_policy is not None:
            chain["team_policy"] = clean_detail(team_policy)
        status["chain"] = {**chain, "updated_at": at}

    _update_status(merge, path, now)


def _update_status(change, path: Path | None, now: datetime | None) -> None:
    """Read-merge-replace under the file's flock: every API server process writes it."""
    path = get_status_path() if path is None else path
    at = (now or datetime.now(timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ")
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path.with_name(path.name + ".lock"), "a") as lock:
        import fcntl  # POSIX only (the API server's): this module stays importable elsewhere

        fcntl.flock(lock, fcntl.LOCK_EX)  # the caller bounds the wait (`skypilot._save_outcome`)
        status = _load_status(path)
        change(status, at)
        status["updated_at"] = at
        _replace_file(path, json.dumps(status, sort_keys=True))


def _load_status(path: Path) -> dict:
    try:
        found = json.loads(path.read_text())
    except (OSError, ValueError):
        found = None
    if not isinstance(found, dict) or not isinstance(found.get("outcomes"), dict):
        return {"version": STATUS_VERSION, "outcomes": {}}
    found["version"] = STATUS_VERSION
    return found


def _replace_file(path: Path, text: str) -> None:
    """Readers never see half a file: write beside it, then rename over it."""
    fd, temporary = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.")
    try:
        with os.fdopen(fd, "w") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(temporary, 0o644)
        os.replace(temporary, path)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise
