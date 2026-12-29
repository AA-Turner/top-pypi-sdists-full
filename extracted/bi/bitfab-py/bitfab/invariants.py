# TODO: Ankur => rename invariants to behaviors here and on the route when the product does
from __future__ import annotations

from typing import TypedDict
from urllib.parse import urlencode

from bitfab.http import HttpClient

INVARIANTS_PATH = "/api/sdk/invariants"


class Invariant(TypedDict):
    """An expected behavior of one trace function, in two parts.

    ``input`` is the situation a run is in, and ``expectedOutcome`` is what
    should or should not happen in it. ``input`` is ``None`` only on an
    invariant saved before invariants had two parts.
    """

    id: str
    traceFunctionKey: str
    input: str | None
    expectedOutcome: str
    createdAt: str
    updatedAt: str


class InvariantsClient:
    """Expected behaviors of a trace function, each saved as an input and an expected outcome."""

    def __init__(self, http_client: HttpClient) -> None:
        self._http_client = http_client

    def save(
        self,
        trace_function_key: str,
        *,
        id: str | None = None,
        input: str | None = None,
        expected_outcome: str | None = None,
    ) -> Invariant:
        """Create an invariant, or edit one by ``id``.

        ``input`` is the situation a run is in, such as "A client asks to move
        a scheduled call." ``expected_outcome`` is what should or should not
        happen in it, such as "Proposes two new times."

        Creating needs both parts. Editing changes the parts passed and keeps
        the other. Creating without both parts, or editing with neither, raises
        ``ValueError`` without sending a request. A save the server refuses is
        a 400 and raises ``requests.HTTPError``. Returns the invariant as
        stored after the save.
        """
        if id is None and (input is None or expected_outcome is None):
            raise ValueError(
                "Provide both input and expected_outcome to create an invariant, "
                "or id to edit one."
            )
        if input is None and expected_outcome is None:
            raise ValueError(
                "Provide input and/or expected_outcome to edit an invariant."
            )
        payload: dict[str, object] = {"traceFunctionKey": trace_function_key}
        if id is not None:
            payload["id"] = id
        if input is not None:
            payload["input"] = input
        if expected_outcome is not None:
            payload["expectedOutcome"] = expected_outcome
        return self._http_client.request(INVARIANTS_PATH, payload)["invariant"]

    def list(self, trace_function_key: str) -> list[Invariant]:
        """List one trace function's invariants, newest first and at most the newest 200. Archived ones are left out."""
        query = urlencode({"traceFunctionKey": trace_function_key})
        return self._http_client.get(f"{INVARIANTS_PATH}?{query}")["invariants"]
