from __future__ import annotations

from typing import TypedDict
from urllib.parse import quote

from bitfab.http import HttpClient
from bitfab.traces import (
    ReadTraceAssertion,
    SaveAssertion,
    SavedTraceAssertion,
    TraceAssertionSource,
    _fill_status_fields,
    _save_assertions_payload,
)

SCENARIO_ASSERTIONS_PATH = "/api/sdk/scenarios/assertions"


class ScenarioAssertionsUpdate(TypedDict):
    """The assertions to save on one scenario, as one entry of ``assertions.save_all``."""

    scenarioId: str
    assertions: list[SaveAssertion]


class ScenarioAssertionsResult(TypedDict):
    """A scenario's assertions. ``traceId`` is the run they are written against, or ``None`` when the scenario has not run yet."""

    scenarioId: str
    traceId: str | None
    assertions: list[ReadTraceAssertion]


def _scenario_assertions_path(scenario_id: str, suffix: str = "") -> str:
    return f"/api/sdk/scenarios/{quote(scenario_id, safe='')}/assertions{suffix}"


class AssertionsClient:
    """Assertions saved on scenarios: what should happen each time a scenario runs."""

    def __init__(self, http_client: HttpClient) -> None:
        self._http_client = http_client

    def save(
        self,
        scenario_id: str,
        assertions: list[SaveAssertion],
        source: TraceAssertionSource = "agent",
        *,
        skip_guided_rewrite: bool = False,
    ) -> list[SavedTraceAssertion]:
        """Save assertions on one scenario. Works like ``save_all`` for a single scenario.

        A new assertion needs the ``invariantId`` of the invariant it checks.
        Pass an assertion's ``id`` to edit it. A scenario that has not run yet
        is refused, because it has no run to check an assertion against.

        Returns once the text is saved. Each entry with assertion text comes
        back with ``rewrite["status"] == "pending"`` while Bitfab checks it
        against the writing rules in the background and, when it breaks one,
        rewrites it in place, usually within a minute. Read the result later
        with ``get``, whose assertions carry ``rewrite``. Pass
        ``skip_guided_rewrite=True`` to save the text exactly as sent with no
        check.

        Saving assertions yourself will be deprecated soon: Bitfab will create
        them from your invariants and scenarios.
        """
        return self.save_all(
            [{"scenarioId": scenario_id, "assertions": assertions}],
            source=source,
            skip_guided_rewrite=skip_guided_rewrite,
        )

    def save_all(
        self,
        updates: list[ScenarioAssertionsUpdate],
        source: TraceAssertionSource = "agent",
        *,
        skip_guided_rewrite: bool = False,
    ) -> list[SavedTraceAssertion]:
        """Save assertions on several scenarios in one request.

        A new assertion needs the ``invariantId`` of the invariant it checks.
        Pass an assertion's ``id`` to edit it. The request is refused with
        ``requests.HTTPError`` when a scenario is unknown, when a scenario has
        not run yet (it has no run to check an assertion against), or when an
        ``id`` belongs to another scenario. An empty list sends nothing and
        returns an empty list.

        A request carries up to 500 scenarios, 50 assertions per scenario, and
        1000 assertions in all.

        Returns once the text is saved as sent. Bitfab then checks each entry's
        assertion text against the writing rules in the background and, when it
        breaks one (two claims in one, a condition, a value pointed at
        instead of stated, an id from the recorded run, or wording that cannot
        be measured), rewrites it in place into one well-formed assertion,
        usually within a minute.

        The returned assertions line up one to one with the entries sent. Each
        one's ``rewrite`` reads ``pending`` when its text is being checked, and
        ``not_checked`` when the rewrite was skipped or the entry sent no text.
        Read the result later with ``get``: each assertion's ``rewrite`` says
        whether the text was rewritten, left unchanged, or could not be
        checked. Save every text in ``rewrite["separateAssertions"]`` as its
        own assertion, and act on anything in ``rewrite["unresolved"]``.
        An entry's ``code`` is run on the scenario's run before anything is
        saved, and code that throws, runs out of time, or returns something
        other than a result refuses the save. Pass ``skip_guided_rewrite=True``
        to save the text exactly as sent with no check.

        Saving assertions yourself will be deprecated soon: Bitfab will create
        them from your invariants and scenarios.
        """
        if not updates:
            return []
        result = self._http_client.request(
            SCENARIO_ASSERTIONS_PATH,
            _save_assertions_payload(updates, source, skip_guided_rewrite),
        )
        return _fill_status_fields(list(result["assertions"]))

    def get(self, scenario_id: str) -> ScenarioAssertionsResult:
        """Read the assertions saved on one scenario, each with its latest guided rewrite.

        ``traceId`` in the result is the run the assertions are written
        against, or ``None`` when the scenario has not run yet.
        """
        result = self._http_client.get(_scenario_assertions_path(scenario_id))
        if isinstance(result, dict) and "assertions" in result:
            result = {
                **result,
                "assertions": _fill_status_fields(result["assertions"]),
            }
        return result  # type: ignore[return-value]

    def archive(self, scenario_id: str, assertion_ids: list[str]) -> list[str]:
        """Archive assertions on one scenario and return the archived ids.

        An id that belongs to another scenario is refused.
        """
        result = self._http_client.request(
            _scenario_assertions_path(scenario_id, "/archive"),
            {"assertionIds": assertion_ids},
        )
        return result["archived"]
