"""people reads: the team roster (`GET /v1/people`) and the person and time filters every authored listing takes."""

from __future__ import annotations
import json
import time
from typing import Any
from dataclasses import dataclass, fields

from probe.generated.api_paths import PEOPLE
from probe.generated.member_order import BROWSE_NAME_HEADER

from ...sdk import errors
from ...sdk.client import PEOPLE_FILTERS_FEATURE, SEARCH_PEOPLE_FILTERS_FEATURE
from ...sdk.delivery.transport.transport import get_query_note
from ...shared.reads.search_contract import BrowseOrder

#: How long a server's "no such feature" answer is believed before asking again. The SDK caches its answer
#: for the client's life, and a hosted client lives as long as its pod: without this, a feature switched on
#: after the MCP started (`search_people_filters`, D12) stayed refused until the next MCP deploy.
_FEATURE_RECHECK_SECONDS = 60.0


@dataclass(frozen=True)
class PeopleFilters:
    """`owner`, `since`, `until` and `order="recent"` on one listing, passed to its route as given: the server
    matches the person and reads the dates (people and time filters D2). Empty fields are not sent."""

    owner: str | None = None
    since: str | None = None
    until: str | None = None
    order: str | None = None

    @property
    def is_set(self) -> bool:
        return any(getattr(self, field.name) for field in fields(self))

    @property
    def is_recent(self) -> bool:
        """Newest activity first: the listing's own keyset order no longer holds."""
        return self.order == BrowseOrder.RECENT

    def to_query(self) -> dict[str, str]:
        """The route's query params: only the filters given."""
        return {field.name: value for field in fields(self) if (value := getattr(self, field.name))}


#: The headers a route whose body is a bare list answers its owner echo in (`app/accounts/people` S1).
OWNER_MATCHED_HEADER = "X-Probe-Owner-Matched"
UNOWNED_COUNT_HEADER = "X-Probe-Unowned-Count"


def read_query_note_header(headers: Any) -> dict[str, str]:
    """`{query_note}` from a bare-list route's headers; an absent or malformed one is left out."""
    note = get_query_note(headers)
    return {"query_note": note} if note else {}


def read_owner_headers(headers: Any) -> dict[str, Any]:
    """`{owner_matched, unowned_count}` from a bare-list route's headers; a malformed one is left out."""
    echo: dict[str, Any] = {}
    try:
        matched = json.loads(headers.get(OWNER_MATCHED_HEADER) or "null")
    except ValueError:
        matched = None
    if isinstance(matched, list):
        echo["owner_matched"] = matched
    count = headers.get(UNOWNED_COUNT_HEADER)
    if isinstance(count, str) and count.isdigit():
        echo["unowned_count"] = int(count)
    return echo


def get_directory_page(
    transport, path: str, limit: int, after: tuple[str, str] | None, query: str | None = None,
) -> Any:
    """Keep names and fallback emails out of URLs and access logs. Old servers ignore the window."""
    parameters: dict[str, Any] = {"browse_limit": limit + (2 if after else 1)}
    if query:
        parameters["query"] = query
    if after is None:
        return transport.get(path, params=parameters)
    name, parameters["browse_id"] = after
    return transport.request(
        "GET", path, params=parameters, idempotent=True, extra_headers={BROWSE_NAME_HEADER: json.dumps(name)},
    ).json()


class PeopleReadsMixin:
    """Part of ResearchOSSource: its methods run with `self` the ResearchOSSource; compose() folds them into ResearchOSSource."""

    def fetch_people(self, query: str | None, *, limit: int, after: tuple[str, str] | None) -> list[dict]:
        """One name or ranked window. An old server ignores the window and returns the complete answer."""
        answer = get_directory_page(self.client.transport, PEOPLE, limit, after, query)
        return [row for row in (answer or {}).get("people") or [] if isinstance(row, dict) and row.get("user_id")]

    def has_feature(self, name: str) -> bool:
        """Whether the server declares `name` in `GET /v1/server/features`. A "no" is asked again after
        `_FEATURE_RECHECK_SECONDS`; a "yes" is kept (a server does not lose a feature mid-deploy)."""
        cached = getattr(self.client, "_server_features_cache", None)
        now = time.monotonic()
        if cached is not None and name not in cached:
            if now - getattr(self, "_features_read_at", float("-inf")) >= _FEATURE_RECHECK_SECONDS:
                self.client._server_features_cache = None
                cached = None
        if cached is None:
            self._features_read_at = now
        return self.client.supports_feature(name)

    def require_people_filters(self, asked: list[str], *, is_search: bool = False) -> None:
        """Refuse `asked` (argument or mode names) when the server does not declare the feature behind them:
        an older server drops an unknown filter and answers everything, which reads as that person's work."""
        if not asked:
            return
        feature = SEARCH_PEOPLE_FILTERS_FEATURE if is_search else PEOPLE_FILTERS_FEATURE
        if self.has_feature(feature):
            return
        tool = "search" if is_search else "browse"
        raise errors.CapabilityUnavailable(
            feature,
            f"{tool}: {', '.join(asked)} is not available on this server yet. Leave "
            f"{'it' if len(asked) == 1 else 'them'} out; the rest of {tool} works.",
        )
