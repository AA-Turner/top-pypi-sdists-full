from __future__ import annotations

import time
from collections.abc import Callable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from typing import Any, Literal

from bitfab.warn_once import warn_once

NO_EXPECTATIONS = "No expectations were given for this call, and its grade is not used."
VERDICT_OF_STATUS: dict[str, Literal["pass", "fail"]] = {
    "STATUS_COMPLETED": "pass",
    "STATUS_FAILED": "fail",
}
NO_FAILURE_REASON = (None, "", 0, "FAILURE_REASON_UNSPECIFIED")
MAX_PARALLEL_TRACES = 8
SAVE_DEADLINE_SECONDS = 30.0
SAVE_RETRY_SECONDS = 2.0


@dataclass(frozen=True)
class LiveKitVerdict:
    original_trace_id: str
    expectations: str
    attempt: int
    verdict: Literal["pass", "fail"]
    reason: str


def scenario_for_livekit(scenario: Mapping[str, Any]) -> dict[str, Any]:
    if scenario["agent_expectations"].strip():
        return dict(scenario)
    return {**scenario, "agent_expectations": NO_EXPECTATIONS}


def given_expectations(expectations: str) -> str:
    return "" if expectations == NO_EXPECTATIONS else expectations


def graded_verdict(job: Mapping[str, Any]) -> Literal["pass", "fail"] | None:
    if job.get("failure_reason") not in NO_FAILURE_REASON:
        return None
    return VERDICT_OF_STATUS.get(str(job.get("status")))


def _expectations_assertion(
    client: Any, trace_id: str, expectations: str
) -> dict[str, Any]:
    for assertion in client.traces.get_assertions(trace_id)["assertions"]:
        if (
            assertion.get("kind") == "external"
            and assertion.get("assertion") == expectations
        ):
            return dict(assertion)
    return dict(client.traces._save_confirmed_external(trace_id, expectations))


def _until_saved(save: Callable[[], Any], deadline: float) -> None:
    while True:
        try:
            save()
            return
        except Exception:
            if time.monotonic() >= deadline:
                raise
            time.sleep(SAVE_RETRY_SECONDS)


def save_livekit_verdicts(
    client: Any, experiment_id: str, verdicts: Sequence[LiveKitVerdict]
) -> None:
    of_assertion: dict[tuple[str, str], list[LiveKitVerdict]] = {}
    for verdict in verdicts:
        key = (verdict.original_trace_id, verdict.expectations)
        of_assertion.setdefault(key, []).append(verdict)
    if not of_assertion:
        return
    deadline = time.monotonic() + SAVE_DEADLINE_SECONDS
    unconfirmed: list[str] = []

    def save_assertion(key: tuple[str, str]) -> str | None:
        trace_id, expectations = key
        try:
            assertion = _expectations_assertion(client, trace_id, expectations)
            if assertion["status"] == "draft":
                unconfirmed.append(trace_id)
            if assertion["status"] != "confirmed":
                return None
            updates = [
                {
                    "assertionId": assertion["id"],
                    "attempt": verdict.attempt,
                    "verdict": verdict.verdict,
                    **({"annotation": verdict.reason} if verdict.reason else {}),
                }
                for verdict in of_assertion[key]
            ]
            _until_saved(
                lambda: client.verdicts.save_external_all(
                    updates, experiment_id=experiment_id
                ),
                deadline,
            )
        except Exception as error:
            return f"{trace_id}: {error}"
        return None

    with ThreadPoolExecutor(max_workers=MAX_PARALLEL_TRACES) as pool:
        failures = [
            failure for failure in pool.map(save_assertion, of_assertion) if failure
        ]
    if unconfirmed:
        warn_once(
            f"livekit-verdicts-unconfirmed:{experiment_id}",
            f"LiveKit graded the calls in experiment {experiment_id}, but on "
            f"{len(unconfirmed)} of {len(of_assertion)} traces the external "
            "assertion holding the scenario's agent_expectations is still a "
            "draft, so the verdict was not saved. Confirm it on those traces in "
            "Bitfab, and later scenario runs save LiveKit's verdict on it. First "
            f"trace: {unconfirmed[0]}",
        )
    if failures:
        warn_once(
            f"livekit-verdicts-unsaved:{experiment_id}",
            f"LiveKit graded the calls in experiment {experiment_id}, but its "
            f"verdicts on {len(failures)} of {len(of_assertion)} traces could not be "
            f"saved to Bitfab. The run itself is complete. First: {failures[0]}",
        )
