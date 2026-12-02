"""Live samples for ART, SkyRL, verl and TRL (rl-next W37): each rollout's start, progress and end through
`run.samples`, bounded and fail-open. None of them takes a live command (the W30 spike): their plan says why.
A live end's outcome is provisional: the rollout's recorded result is `derive_result` on its settled row, under the
run's mark as it stands then (a person's `set_pass_mark`, a task's, the plan's)."""

from __future__ import annotations

import math
import threading
from collections.abc import Iterable, Mapping
from typing import Any

from probe.generated.samples import AttemptOutcome, SampleResult
from probe.generated.samples.result import derive_result, to_verdict
from probe.sdk.run.samples.samples import read_env_pass_mark

#: Open samples one adapter remembers; past it a new start is skipped and counted, so memory stays bounded.
MAX_OPEN = 100_000
#: The live sample commands (`CommandKind`'s sample kinds); none of the four adapters does one safely.
SAMPLE_COMMANDS = ("cancel", "retry", "watch")


def refuse_commands(samples: Any, why: str) -> None:
    """``samples``' producer takes no live command: each kind is refused at once in ``why``, the W30 spike's words
    (`run.samples.refuse`, the plan's `refusals`); it declares no capability. Never raises."""
    for kind in SAMPLE_COMMANDS:
        samples.refuse(kind, why)


def get_outcome(reward: Any, *, reward_max: float | None = None, passed: Any = None,
                is_error: bool = False) -> AttemptOutcome:
    """How a rollout ended, by the recorded rule (`derive_result`, D14): `passed` / `failed` by its own check
    (``passed``), else its valid reward against the run's pass mark (``reward_max``, else `PROBE_PASS_MARK`), whatever
    broke around it; else `error` when it broke; else `ungraded` (no check and no mark, or no reward yet). Never a
    guessed mark."""
    number = None if isinstance(reward, bool) or not isinstance(reward, (int, float)) else float(reward)
    mark = read_env_pass_mark()[0] if reward_max is None else reward_max
    result = derive_result(number, pass_mark=mark, passed=to_verdict(passed), has_error=is_error)
    if result is None and is_error:
        return AttemptOutcome.ERROR
    return _OUTCOMES.get(result, AttemptOutcome.UNGRADED)


def get_pass_mark(samples: Any, reward_max: float | None = None) -> float | None:
    """The mark a live end judges by: the adapter's own (``reward_max``), else the one this process's code sent
    (`run.samples.plan(reward_max=)`), else None (`get_outcome` then reads `PROBE_PASS_MARK`). Each only as a finite
    number: a NaN mark would fail every rollout."""
    if (mark := to_pass_mark(reward_max)) is not None:
        return mark
    try:
        return to_pass_mark(samples.get_code_pass_mark())
    except Exception:  # noqa: BLE001 -- not a `RunSamples` (a stand-in, Miles' writer before it opens): no code mark
        return None


def to_pass_mark(value: Any) -> float | None:
    """A stated pass mark as a float: a finite real number, else None (a flag's NaN, inf or 10**309 states no mark).
    Never raises: a Harbor plugin that cannot be built fails its job."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        number = float(value)
    except OverflowError:
        return None
    return number if math.isfinite(number) else None


class LiveAttempts:
    """One producer's running samples: which keys are open, their start, progress and end. Starts and ends of one
    batch go in one write (`attempt_start_many`). Never raises; ``failures`` and ``skipped`` count what was lost."""

    def __init__(self, samples: Any, *, reward_max: float | None = None) -> None:
        self.samples = samples
        self.reward_max = reward_max
        self.failures = 0
        self.skipped = 0
        self._open: dict[str, None] = {}
        self._lock = threading.Lock()

    def start(self, starts: Iterable[Mapping[str, Any]]) -> list[str]:
        """These samples began (each `key`, `task_key` and its `attempt_start` fields). Returns the keys started."""
        try:
            fresh: list[dict] = []
            with self._lock:
                for start in starts:
                    key = str(start["key"])
                    if key in self._open:
                        continue
                    if len(self._open) >= MAX_OPEN:
                        self.skipped += 1
                        continue
                    self._open[key] = None
                    fresh.append(dict(start))
            if fresh:
                self.samples.attempt_start_many(fresh)
            return [start["key"] for start in fresh]
        except Exception:  # noqa: BLE001 -- fail open: a rollout Probe cannot start still trains
            self.failures += 1
            return []

    def send_progress(self, keys: Iterable[str], **snapshot: Any) -> None:
        """How these open samples are going (`phase`, `turns`, `tokens`, `activity`): a change is real progress."""
        try:
            with self._lock:
                found = [key for key in keys if key in self._open]
            for key in found:
                self.samples.attempt_progress(key, **snapshot)
        except Exception:  # noqa: BLE001 -- fail open
            self.failures += 1

    def end(self, ends: Iterable[Mapping[str, Any]]) -> list[str]:
        """These samples ended (each `key`, `outcome` and its `attempt_end` fields); a key not open is skipped.
        Returns the keys ended."""
        try:
            found: list[dict] = []
            with self._lock:
                for end in ends:
                    if self._open.pop(str(end["key"]), _GONE) is not _GONE:
                        found.append(dict(end))
            if found:
                self.samples.attempt_end_many(found)
            return [end["key"] for end in found]
        except Exception:  # noqa: BLE001 -- fail open: the sample then reads hung, then abandoned
            self.failures += 1
            return []

    def end_error(self, keys: Iterable[str], error: BaseException) -> list[str]:
        """These samples broke with ``error`` (the framework raised)."""
        message = f"{type(error).__name__}: {error}"[:1024]
        return self.end({"key": key, "outcome": AttemptOutcome.ERROR, "error_reason": "unknown",
                         "error_message": message} for key in keys)

    def is_open(self, key: str) -> bool:
        with self._lock:
            return key in self._open

    def get_outcome(self, reward: Any, *, passed: Any = None, is_error: bool = False) -> AttemptOutcome:
        return get_outcome(reward, reward_max=get_pass_mark(self.samples, self.reward_max), passed=passed,
                           is_error=is_error)


_GONE = object()
#: A recorded result as the live outcome it ends with; no result (no check, no mark) ends `ungraded`.
_OUTCOMES = {SampleResult.PASSED: AttemptOutcome.PASSED, SampleResult.FAILED: AttemptOutcome.FAILED,
             SampleResult.ERROR: AttemptOutcome.ERROR}
