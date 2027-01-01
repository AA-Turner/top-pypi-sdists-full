from __future__ import annotations

import time
from typing import Any, TypedDict
from urllib.parse import urlencode

from bitfab.http import HttpClient, retry_transient_failures
from bitfab.warn_once import warn_once

SANDBOX_STORES_PATH = "/api/sdk/sandboxStores"
SAVING_WAIT_SECONDS = 30.0
SAVING_POLL_FIRST_SECONDS = 0.25
SAVING_POLL_MAX_SECONDS = 2.0


class SandboxStore(TypedDict):
    """One sandbox's saved state for one trace.

    A scenario run of that trace starts the sandbox from it.

    Attributes:
        sandbox: The sandbox's name, such as ``"Gmail"``.
        traceId: The trace the state belongs to.
        state: The sandbox's state, in the shape its ``start`` returns.
        createdAt: When it was first saved (ISO 8601).
        updatedAt: When it last changed (ISO 8601).
    """

    sandbox: str
    traceId: str
    state: Any
    createdAt: str
    updatedAt: str


class ScenarioSandboxStore(TypedDict):
    """One sandbox's starting state for one scenario.

    It is the state saved on the scenario, else the state saved for the trace
    the scenario was made from. A scenario run of that scenario starts the
    sandbox from it.

    Attributes:
        sandbox: The sandbox's name, such as ``"Gmail"``.
        scenarioId: The scenario the state belongs to.
        traceId: The trace the state comes from, or ``None`` when it was saved
            on the scenario itself.
        state: The sandbox's state, in the shape its ``start`` returns.
        createdAt: When it was first saved (ISO 8601).
        updatedAt: When it last changed (ISO 8601).
    """

    sandbox: str
    scenarioId: str
    traceId: str | None
    state: Any
    createdAt: str
    updatedAt: str


class SandboxStoresClient:
    """Sandbox state saved per trace or per scenario, one row per sandbox and owner.

    When a scenario runs with a sandbox on, that sandbox starts from the state
    saved for that scenario, else the state saved for the original
    trace, else from the trace as usual, and its state is saved to the new
    run's trace after each write and when the item finishes. Sandboxes that
    are off are neither read nor saved.
    """

    def __init__(self, http_client: HttpClient) -> None:
        self._http_client = http_client

    def get(self, sandbox: str, trace_id: str) -> SandboxStore | None:
        """The state saved for one sandbox and trace, or ``None`` when there is none.

        Args:
            sandbox: The sandbox's name, such as ``"Gmail"``.
            trace_id: The trace the state belongs to.
        """
        query = urlencode({"sandbox": sandbox, "traceId": trace_id})
        return self._http_client.get(f"{SANDBOX_STORES_PATH}?{query}")["sandboxStore"]

    def list_for_trace(self, trace_id: str) -> list[SandboxStore]:
        """Every sandbox's saved state for a trace, by sandbox name."""
        query = urlencode({"traceId": trace_id})
        return self._http_client.get(f"{SANDBOX_STORES_PATH}?{query}")["sandboxStores"]

    def seed(self, sandbox: str, trace_id: str, state: Any) -> SandboxStore:
        """Save the state one sandbox starts from when this trace is run again.

        Replaces any state saved for that sandbox and trace. Other sandboxes'
        state for the trace is untouched.

        Args:
            sandbox: The sandbox's name, such as ``"Gmail"``.
            trace_id: The trace whose scenario runs start from it.
            state: The starting state, in the shape that sandbox's ``start``
                returns (for Gmail, a list of messages, one mailbox, or
                ``{"mailboxes": [...]}``; for GitHub, a snapshot). It must be
                JSON.
        """
        written = write_sandbox_stores(self._http_client, trace_id, {sandbox: state})
        if not written:
            raise RuntimeError(
                f"The server did not return the {sandbox} state it saved for "
                f"trace {trace_id}."
            )
        return written[0]

    def seed_scenario(
        self, sandbox: str, scenario_id: str, state: Any
    ) -> ScenarioSandboxStore:
        """Save the state one sandbox starts from when this scenario is run again.

        It wins over any state saved for the scenario's trace. Replaces any
        state saved for that sandbox and scenario; other sandboxes' state for
        the scenario is untouched.

        Args:
            sandbox: The sandbox's name, such as ``"Gmail"``.
            scenario_id: The scenario whose runs start from it.
            state: The starting state, in the shape that sandbox's ``start``
                returns. It must be JSON.
        """
        written = write_scenario_sandbox_stores(
            self._http_client, scenario_id, {sandbox: state}
        )
        if not written:
            raise RuntimeError(
                f"The server did not return the {sandbox} state it saved for "
                f"scenario {scenario_id}."
            )
        return written[0]

    def get_for_scenario(
        self, sandbox: str, scenario_id: str
    ) -> ScenarioSandboxStore | None:
        """The state one sandbox starts from when this scenario runs.

        It is the state saved on the scenario, else the state saved for the
        trace the scenario was made from (``traceId`` then names that trace).
        ``None`` when there is neither.

        Args:
            sandbox: The sandbox's name, such as ``"Gmail"``.
            scenario_id: The scenario the state belongs to.
        """
        query = urlencode({"sandbox": sandbox, "scenarioId": scenario_id})
        return self._http_client.get(f"{SANDBOX_STORES_PATH}?{query}")["sandboxStore"]

    def list_for_scenario(self, scenario_id: str) -> list[ScenarioSandboxStore]:
        """Every sandbox's starting state for a scenario, by sandbox name.

        The ones saved on the scenario, and for every other sandbox the one
        saved for the trace the scenario was made from.
        """
        query = urlencode({"scenarioId": scenario_id})
        return self._http_client.get(f"{SANDBOX_STORES_PATH}?{query}")["sandboxStores"]

    def reset(self, sandbox: str, trace_id: str) -> bool:
        """Delete the state saved for one sandbox and trace.

        A scenario run of the trace then starts that sandbox from the trace again.
        Returns whether there was state to delete. Other sandboxes' state is
        untouched.
        """
        return self._http_client.request(
            f"{SANDBOX_STORES_PATH}/reset", {"sandbox": sandbox, "traceId": trace_id}
        )["deleted"]

    def reset_scenario(self, sandbox: str, scenario_id: str) -> bool:
        """Delete the state saved for one sandbox and scenario.

        A run of the scenario then starts that sandbox from the state saved
        for its trace, else from the trace. Returns whether there was state to
        delete. Other sandboxes' state is untouched.
        """
        return self._http_client.request(
            f"{SANDBOX_STORES_PATH}/reset",
            {"sandbox": sandbox, "scenarioId": scenario_id},
        )["deleted"]


def _replay_query(sandbox: str, trace_id: str | None, scenario_id: str | None) -> str:
    params = {"sandbox": sandbox}
    if scenario_id is not None:
        params["scenarioId"] = scenario_id
    if trace_id is not None:
        params["traceId"] = trace_id
    return urlencode(params)


def read_saved_sandbox_state(
    http_client: HttpClient,
    sandbox: str,
    trace_id: str | None,
    scenario_id: str | None,
) -> dict[str, Any] | None:
    query = _replay_query(sandbox, trace_id, scenario_id)
    found = retry_transient_failures(
        lambda: http_client.get(f"{SANDBOX_STORES_PATH}?{query}"),
        f"reading the {sandbox} sandbox state of trace {trace_id}",
    ).get("sandboxStore")
    return None if found is None else {"state": found.get("state")}


def read_sandbox_store_state(
    http_client: HttpClient,
    sandbox: str,
    trace_id: str | None,
    wait_seconds: float = SAVING_WAIT_SECONDS,
    *,
    scenario_id: str | None = None,
) -> dict[str, Any] | None:
    query = _replay_query(sandbox, trace_id, scenario_id)
    deadline = time.monotonic() + wait_seconds
    poll = SAVING_POLL_FIRST_SECONDS
    while True:
        response = http_client.get(f"{SANDBOX_STORES_PATH}?{query}")
        saving = response.get("saving") is True
        if not saving or time.monotonic() >= deadline:
            if saving:
                warn_once(
                    f"sandbox-store-still-saving:{sandbox}",
                    f"the {sandbox} sandbox state of trace {trace_id} was still "
                    f"being saved after {wait_seconds} s; the run starts from "
                    "what was saved so far.",
                )
            found = response.get("sandboxStore")
            if found is None:
                return None
            of_scenario = (
                scenario_id is not None and found.get("scenarioId") is not None
            )
            return {
                "state": found.get("state"),
                "savedStateOf": "scenario" if of_scenario else "trace",
            }
        time.sleep(min(poll, max(0.0, deadline - time.monotonic())))
        poll = min(poll * 2, SAVING_POLL_MAX_SECONDS)


def write_sandbox_stores(
    http_client: HttpClient, trace_id: str, sandboxes: dict[str, Any]
) -> list[SandboxStore]:
    return http_client.request(
        f"{SANDBOX_STORES_PATH}/write", {"traceId": trace_id, "sandboxes": sandboxes}
    ).get("sandboxStores", [])


def write_scenario_sandbox_stores(
    http_client: HttpClient, scenario_id: str, sandboxes: dict[str, Any]
) -> list[ScenarioSandboxStore]:
    return http_client.request(
        f"{SANDBOX_STORES_PATH}/write",
        {"scenarioId": scenario_id, "sandboxes": sandboxes},
    ).get("sandboxStores", [])
