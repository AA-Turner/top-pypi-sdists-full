# Generated - do not edit. Regenerate with: pnpm generate
"""Generated namespace module for the twitter platform."""

from __future__ import annotations

from typing import Literal, TYPE_CHECKING

from pydantic import BaseModel, ConfigDict, Field
from typing_extensions import NotRequired, Required, TypedDict, Unpack

from .._hydrate import parse_run_result
from ..types import RequestOptions, RunResult
from .._pagination import (
    AsyncPaginator,
    Paginator,
    apaginate,
    paginate,
)

if TYPE_CHECKING:
    from .._async_client import AsyncAnyAPI
    from .._client import AnyAPI


class TwitterAccountStatusInput(TypedDict, total=False):
    """Input for X / Twitter Account Status."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[list[Literal["id", "protected"] | str]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `protected`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    username: Required[str]
    """The X (Twitter) username, without the @ prefix (e.g. nasa)."""


class TwitterAffiliatesInput(TypedDict, total=False):
    """Input for X / Twitter Affiliates."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Opaque pagination cursor from a previous response's nextCursor. Omit for the first page."""
    handle: Required[str]
    """Handle of the organization account, without the leading @ (e.g. X)."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[
        list[Literal["bio", "createdUtc", "location", "verified"] | str]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `bio`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on an account that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge. On a paginated walk it applies to the first page only; later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class TwitterArticleInput(TypedDict, total=False):
    """Input for X / Twitter Article."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[list[Literal["entities", "height", "width"] | str]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `entities` or `height`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on an article that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    url: Required[str]
    """Canonical x.com or twitter.com URL of the public wrapper post for an X Article."""


class TwitterCommunityInput(TypedDict, total=False):
    """Input for Twitter Community."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[list[Literal["createdUtc"] | str]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `createdUtc`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a community that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge. On a paginated walk it applies to the first page only; later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    url: Required[str]
    """Community URL (e.g. https://x.com/i/communities/1926186499399139650)."""


class TwitterCommunityMediaInput(TypedDict, total=False):
    """Input for X / Twitter Community Media."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Opaque pagination cursor from a previous response's nextCursor. Omit for the first page."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    url: Required[str]
    """Community URL (e.g. https://x.com/i/communities/1926186499399139650)."""


class TwitterCommunityMembersInput(TypedDict, total=False):
    """Input for X / Twitter Community Members."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Opaque pagination cursor from a previous response's nextCursor. Omit for the first page."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[
        list[Literal["bio", "followers", "following", "location"] | str]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `followers`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on an account that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge. On a paginated walk it applies to the first page only; later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    url: Required[str]
    """Community URL (e.g. https://x.com/i/communities/1926186499399139650)."""


class TwitterCommunityModeratorsInput(TypedDict, total=False):
    """Input for X / Twitter Community Moderators."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Opaque pagination cursor from a previous response's nextCursor. Omit for the first page."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[
        list[Literal["bio", "followers", "following", "location"] | str]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `followers`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on an account that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge. On a paginated walk it applies to the first page only; later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    url: Required[str]
    """Community URL (e.g. https://x.com/i/communities/1926186499399139650)."""


class TwitterCommunityNotesInput(TypedDict, total=False):
    """Input for X / Twitter Community Note."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    url: Required[str]
    """Full URL of the X (Twitter) post to read the community note of (e.g. https://x.com/Polymarket/status/2127786720607265240)."""


class TwitterCommunityTweetsInput(TypedDict, total=False):
    """Input for Twitter Community Tweets."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    sort: NotRequired[Literal["top", "latest"]]
    """top returns ranked tweets chosen by the source; the time window they cover varies by source. latest returns the newest tweets first; fewer sources serve it and it can cost more. Default: top."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    url: Required[str]
    """Community URL (e.g. https://x.com/i/communities/1926186499399139650)."""


class TwitterFollowRelationshipInput(TypedDict, total=False):
    """Input for X / Twitter Follow Relationship."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    sourceUsername: Required[str]
    """The first account's X username, without the @ prefix (e.g. elonmusk)."""
    targetUsername: Required[str]
    """The second account's X username, without the @ prefix (e.g. nasa)."""


class TwitterFollowerIdsInput(TypedDict, total=False):
    """Input for X / Twitter Follower IDs."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Opaque pagination cursor from a previous response's nextCursor. Omit for the first page."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    username: Required[str]
    """The X (Twitter) username, without the @ prefix (e.g. nasa)."""


class TwitterFollowersInput(TypedDict, total=False):
    """Input for X / Twitter Followers."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Opaque pagination cursor from a previous response's nextCursor. Omit for the first page; pass it to fetch the next page of followers."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    limit: NotRequired[int]
    """Accepted but does not change the page: every call returns one full native page of followers (up to 200, depending on the source), never trimmed, so follow nextCursor to continue exactly where this response ended. Range: 1 to 100000. Default: 200."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[
        list[Literal["bio", "following", "listedCount", "tweets"] | str]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `bio`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a profile that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge. On a paginated walk it applies to the first page only; later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    username: Required[str]
    """The X (Twitter) username to fetch followers for, without the @ prefix (e.g. elonmusk)."""
    verifiedOnly: NotRequired[bool]
    """Set true to list only followers with a verified badge, from X's Verified followers tab. Default false lists every follower. Default: false."""


class TwitterFollowingInput(TypedDict, total=False):
    """Input for X / Twitter Following."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Opaque pagination cursor from a previous response's nextCursor. Omit for the first page; pass it to fetch the next page of followed accounts."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    limit: NotRequired[int]
    """Accepted but does not change the page: every call returns one full native page of followed accounts (about 50), never trimmed, so follow nextCursor to continue exactly where this response ended. Range: 1 to 100000. Default: 200."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[list[Literal["createdUtc", "location"] | str]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `location`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a profile that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge. On a paginated walk it applies to the first page only; later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    username: Required[str]
    """The X (Twitter) username to fetch the following list for, without the @ prefix (e.g. elonmusk)."""


class TwitterFollowingIdsInput(TypedDict, total=False):
    """Input for X / Twitter Following IDs."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Opaque pagination cursor from a previous response's nextCursor. Omit for the first page."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    username: Required[str]
    """The X (Twitter) username, without the @ prefix (e.g. nasa)."""


class TwitterHashflagsInput(TypedDict, total=False):
    """Input for X / Twitter Hashflags."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class TwitterHiddenRepliesInput(TypedDict, total=False):
    """Input for X / Twitter Hidden Replies."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Opaque pagination cursor from a previous response's nextCursor. Omit for the first page; pass it to fetch the next page of hidden replies."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    url: Required[str]
    """Full URL of the X (Twitter) post whose hidden replies to list (e.g. https://x.com/Starbucks/status/1887644358511321371)."""


class TwitterHighlightsInput(TypedDict, total=False):
    """Input for X / Twitter Highlights."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Opaque pagination cursor from a previous response's nextCursor. Omit for the first page."""
    handle: Required[str]
    """Twitter/X handle without the leading @."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class TwitterJobInput(TypedDict, total=False):
    """Input for X / Twitter Job."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    url: Required[str]
    """Job URL (e.g. https://x.com/i/jobs/1914529810732474369) or the bare numeric job id."""


class TwitterListInput(TypedDict, total=False):
    """Input for X / Twitter List."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    listId: Required[str]
    """Numeric X list id, the number at the end of https://x.com/i/lists/<id> (e.g. 1585430245762441216)."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class TwitterListFollowersInput(TypedDict, total=False):
    """Input for X / Twitter List Followers."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Opaque pagination cursor from a previous response's nextCursor. Omit for the first page."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    listId: Required[str]
    """Numeric X list id, the number at the end of https://x.com/i/lists/<id> (e.g. 1585430245762441216)."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class TwitterListMembersInput(TypedDict, total=False):
    """Input for X / Twitter List Members."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Opaque pagination cursor from a previous response's nextCursor. Omit for the first page."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    listId: Required[str]
    """Numeric X list id, the number at the end of https://x.com/i/lists/<id> (e.g. 1585430245762441216)."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[list[Literal["createdUtc"] | str]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `createdUtc`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on an account that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge. On a paginated walk it applies to the first page only; later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class TwitterListTweetsInput(TypedDict, total=False):
    """Input for X / Twitter List Tweets."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Opaque pagination cursor from a previous response's nextCursor. Omit for the first page."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    listId: Required[str]
    """Numeric X list id, the number at the end of https://x.com/i/lists/<id> (e.g. 1585430245762441216)."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class TwitterLiveStatusInput(TypedDict, total=False):
    """Input for X / Twitter Live Status."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    username: Required[str]
    """The X (Twitter) username, without the @ prefix (e.g. nasa)."""


class TwitterPlaceInput(TypedDict, total=False):
    """Input for X / Twitter Place."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    placeId: Required[str]
    """X place id, a 16-character hex string as returned by twitter.places or found on a geotagged post."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class TwitterPlacesInput(TypedDict, total=False):
    """Input for X / Twitter Place Search."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: Required[str]
    """Place name to search for, e.g. a city, region or landmark."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class TwitterProfileInput(TypedDict, total=False):
    """Input for Twitter Profile."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    handle: Required[str]
    """Twitter/X handle without the leading @."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[
        list[
            Literal["affiliatesCount", "likesCount", "listedCount", "verificationType"]
            | str
        ]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `likesCount`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be null on a profile that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class TwitterProfileAboutInput(TypedDict, total=False):
    """Input for X / Twitter Profile About."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    handle: Required[str]
    """Twitter/X handle without the leading @."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[
        list[
            Literal[
                "accountBasedInAccurate",
                "createdUtc",
                "identityVerified",
                "private",
                "verifiedSinceUtc",
            ]
            | str
        ]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `accountBasedInAccurate`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on an account that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class TwitterQuotesInput(TypedDict, total=False):
    """Input for X / Twitter Post Quotes."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Opaque pagination cursor from a previous response's nextCursor. Omit for the first page; pass it to fetch the next page of quote posts."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    url: Required[str]
    """Full URL of the X (Twitter) post whose quote posts to list (e.g. https://x.com/NASA/status/2128596701346767117)."""


class TwitterRepliesInput(TypedDict, total=False):
    """Input for X / Twitter Post Replies."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Opaque pagination cursor from a previous response's nextCursor. Omit for the first page; pass it to fetch the next page of replies."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    limit: NotRequired[int]
    """Most replies to return (1-40, default 40). Ignored on sources that page: each call returns one full page of up to about 36 replies, never trimmed; follow nextCursor for more. Sources that cannot page return up to `limit` replies in one call with no nextCursor, and per-result ones cost less at lower limits; a source that bills its native page may cost up to the advertised request price. Range: 1 to 40."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[
        list[
            Literal[
                "authorId",
                "authorImage",
                "authorVerified",
                "bookmarkCount",
                "lang",
                "nextCursor",
                "place",
            ]
            | str
        ]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `nextCursor`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. Naming a combination that no single source returns together is refused as invalid input, with no charge. On a paginated walk it applies to the first page only; later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    url: Required[str]
    """Full URL of the X (Twitter) post to fetch replies for (e.g. https://x.com/nasa/status/1846987139428634858)."""


class TwitterRetweetersInput(TypedDict, total=False):
    """Input for X / Twitter Post Reposters."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Opaque pagination cursor from a previous response's nextCursor. Omit for the first page; pass it to fetch the next page of reposters."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[
        list[Literal["avatarUrl", "createdUtc", "location", "verified"] | str]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `avatarUrl`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be empty on an account that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge. On a paginated walk it applies to the first page only; later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    url: Required[str]
    """Full URL of the X (Twitter) post whose reposters to list (e.g. https://x.com/NASA/status/2128596701346767117)."""


class TwitterSearchInput(TypedDict, total=False):
    """Input for X / Twitter Search."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Opaque pagination cursor from a previous response's nextCursor. Omit for the first page; pass it to fetch the next page of search results."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: Required[str]
    """Search query using X (Twitter) advanced-search syntax. IMPORTANT: bare terms are ANDed - a tweet must contain EVERY word, so a list of loosely related keywords matches nothing; use one short phrase or OR between alternatives (e.g. 'anyapi OR getanyapi'). When an operator follows an OR list, put the list in parentheses, e.g. '(anyapi OR getanyapi) -filter:replies': without them X applies the operator to the last alternative only, so such a query still runs as X reads it and the response's hint carries the corrected query. You can embed X advanced-search operators directly in the query to filter results: from:username and to:username (author or recipient), since:YYYY-MM-DD and until:YYYY-MM-DD (date range), min_faves:N, min_retweets:N, min_replies:N (engagement floors), "exact phrase", -term to exclude, filter:media and filter:links and -filter:replies (content filters), lang:en, near:city, and geocode:lat,long,radius. Examples: 'from:OpenAI', 'AI agents min_faves:500 -filter:replies', 'nvidia since:2026-01-01 until:2026-03-01'. since:YYYY-MM-DD starts at 00:00 UTC of that day; for another time zone, send since_time: with a Unix time in seconds instead. until:YYYY-MM-DD usually includes the whole day you name, as on X, in the time zone of the searching account, so posts can reach into the next day in UTC; for an exact end, send until_time: with a Unix time in seconds. Only some sources honor max_id:, until_time:, until: with a time (until:2026-01-31_12:00:00_UTC), filter:media, filter:quote and filter:nativeretweets, so a search with one of them can cost more, and is refused with no charge when those sources are busy; to page back through results, follow nextCursor instead of sending max_id:. A query with no matches returns an empty items array; prefer the fewest words that identify the topic."""
    queryType: NotRequired[Literal["Latest", "Top", "Photos", "Videos"]]
    """Which posts to return: 'Latest' (newest first, the default), 'Top' (most popular), 'Photos' (newest posts with images), or 'Videos' (newest posts with video). Photos and Videos search your query as written with filter:images or filter:videos added after it, so they cost the same as a Latest search. Default: Latest."""
    requireFields: NotRequired[
        list[
            Literal[
                "authorBio",
                "authorCreatedUtc",
                "authorFollowing",
                "authorLocation",
                "authorTweetCount",
                "authorVerificationType",
                "inReplyToId",
                "inReplyToUserId",
                "inReplyToUsername",
                "media",
                "quotedPost",
                "retweetedPost",
                "source",
                "viewCount",
            ]
            | str
        ]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `quotedPost`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a post that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge. On a paginated walk it applies to the first page only; later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class TwitterSearchCommunitiesInput(TypedDict, total=False):
    """Input for X / Twitter Community Search."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Opaque pagination cursor from a previous response's nextCursor. Omit for the first page; pass it to fetch the next page of communities."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: Required[str]
    """Keyword to match against X (Twitter) community names and topics (e.g. artificial intelligence)."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class TwitterSearchListsInput(TypedDict, total=False):
    """Input for X / Twitter Search Lists."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Opaque pagination cursor from a previous response's nextCursor. Omit for the first page."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: Required[str]
    """Keyword to match against list names and descriptions."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class TwitterSearchUsersInput(TypedDict, total=False):
    """Input for X / Twitter User Search."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Opaque pagination cursor from a previous response's nextCursor. Omit for the first page; pass it to fetch the next page of accounts."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: Required[str]
    """Keyword to match against X (Twitter) handles, display names, and profile bios. This is the People tab of X search: pass a topic ('ai agents'), a name ('Elon Musk'), or a handle ('openai') and get back accounts, not posts. Use twitter.search for posts."""
    requireFields: NotRequired[list[Literal["canDm", "listedCount"] | str]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `listedCount`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a profile that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge. On a paginated walk it applies to the first page only; later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class TwitterSimilarAccountsInput(TypedDict, total=False):
    """Input for X / Twitter Similar Accounts."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    username: Required[str]
    """The X (Twitter) username, without the @ prefix (e.g. nasa)."""


class TwitterSpaceInput(TypedDict, total=False):
    """Input for X / Twitter Space."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[
        list[
            Literal[
                "admins",
                "avatarUrl",
                "createdUtc",
                "hostId",
                "name",
                "scheduledStartUtc",
                "speakers",
                "streamUrl",
                "username",
            ]
            | str
        ]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `speakers`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a Space that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    url: Required[str]
    """Space URL (e.g. https://x.com/i/spaces/1OyKAVveDNnGb) or the bare Space id."""


class TwitterThreadInput(TypedDict, total=False):
    """Input for X / Twitter Tweet Thread."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    url: Required[str]
    """Canonical x.com or twitter.com status URL with a numeric tweet ID. Any tweet in the self-thread can be supplied; the provider resolves the thread root."""


class TwitterTrendLocationsInput(TypedDict, total=False):
    """Input for X / Twitter Trend Locations."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[list[Literal["parentId"] | str]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `parentId`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a location that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class TwitterTrendsInput(TypedDict, total=False):
    """Input for X / Twitter Trends."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    limit: NotRequired[int]
    """Maximum number of ranked trends to return (1-50, default 50). Range: 1 to 50. Default: 50."""
    location: NotRequired[str]
    """Country name, city name, or ISO country code. Omit for worldwide trends."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[list[Literal["isHashtag", "promoted"] | str]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `promoted`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a trend that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class TwitterTweetInput(TypedDict, total=False):
    """Input for Twitter Tweet."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[
        list[
            Literal[
                "authorFollowers",
                "authorVerificationType",
                "durationMs",
                "height",
                "inReplyToId",
                "inReplyToUserId",
                "inReplyToUsername",
                "quotedPost",
                "retweetedPost",
                "videoUrl",
                "width",
            ]
            | str
        ]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `videoUrl` or `width`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a tweet that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    url: Required[str]
    """Canonical x.com or twitter.com status URL with a numeric tweet ID, including /i/web/status and media-share variants."""


class TwitterTweetTranscriptInput(TypedDict, total=False):
    """Input for Twitter Tweet Transcript."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    url: Required[str]
    """Tweet URL of the video to transcribe (e.g. https://x.com/TheoVon/status/1916982720317821050)."""


class TwitterUserArticlesInput(TypedDict, total=False):
    """Input for X / Twitter User Articles."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Opaque pagination cursor from a previous response's nextCursor. Omit for the first page."""
    handle: Required[str]
    """Twitter/X handle without the leading @."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[
        list[Literal["conversationId", "isPinned", "source"] | str]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `conversationId`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a post that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge. On a paginated walk it applies to the first page only; later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class TwitterUserListsInput(TypedDict, total=False):
    """Input for X / Twitter User Lists."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Opaque pagination cursor from a previous response's nextCursor. Omit for the first page."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    type: NotRequired[Literal["owned", "memberships"]]
    """owned returns the lists the account created; memberships returns the lists other accounts have added it to. Default: owned."""
    username: Required[str]
    """The X (Twitter) username, without the @ prefix (e.g. swyx)."""


class TwitterUserMediaInput(TypedDict, total=False):
    """Input for X / Twitter User Media."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Opaque pagination cursor from a previous response's nextCursor. Omit for the first page."""
    handle: Required[str]
    """Twitter/X handle without the leading @."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[
        list[Literal["conversationId", "isPinned", "isReply", "source"] | str]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `conversationId`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a post that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge. On a paginated walk it applies to the first page only; later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class TwitterUserPostsInput(TypedDict, total=False):
    """Input for X / Twitter User Posts."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Opaque pagination cursor from a previous response's nextCursor. Omit for the first page."""
    handle: Required[str]
    """Twitter/X handle without the leading @."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[
        list[
            Literal[
                "inReplyToId",
                "inReplyToUserId",
                "inReplyToUsername",
                "isPinned",
                "quotedPost",
                "retweetedPost",
            ]
            | str
        ]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `isPinned`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a tweet that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge. On a paginated walk it applies to the first page only; later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class TwitterUserRepliesInput(TypedDict, total=False):
    """Input for X / Twitter User Replies."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Opaque pagination cursor from a previous response's nextCursor. Omit for the first page."""
    handle: Required[str]
    """Twitter/X handle without the leading @."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[list[Literal["isPinned", "source"] | str]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `isPinned`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a post that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge. On a paginated walk it applies to the first page only; later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class TwitterUserRepostsInput(TypedDict, total=False):
    """Input for X / Twitter User Reposts."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Opaque pagination cursor from a previous response's nextCursor. Omit for the first page."""
    handle: Required[str]
    """Twitter/X handle without the leading @."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class TwitterUserSubscriptionsInput(TypedDict, total=False):
    """Input for X / Twitter User Subscriptions."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Opaque pagination cursor from a previous response's nextCursor. Omit for the first page."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    username: Required[str]
    """The X (Twitter) username, without the @ prefix (e.g. nasa)."""


class TwitterUserTweetsInput(TypedDict, total=False):
    """Input for X / Twitter User Tweets and Replies."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Opaque pagination cursor from a previous response's nextCursor. Omit for the first page."""
    handle: Required[str]
    """Twitter/X handle without the leading @."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[
        list[
            Literal[
                "inReplyToId",
                "inReplyToUserId",
                "inReplyToUsername",
                "isPinned",
                "media",
                "quotedPost",
                "retweetedPost",
                "views",
            ]
            | str
        ]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `isPinned`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a post that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge. On a paginated walk it applies to the first page only; later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class TwitterAccountStatusData(BaseModel):
    model_config = ConfigDict(extra="allow")

    id: str | None = Field(
        default=None,
        description="Numeric X user id of the account, as a string; null when the serving source does not report it or there is no account.",
    )
    protected: bool | None = Field(
        default=None,
        description="For an active account, whether its posts are protected (visible only to approved followers); null when the serving source does not report it.",
    )
    status: Literal["active", "suspended", "not_found"] | str = Field(
        description="active: the account exists and can be viewed or followed. suspended: X has suspended it. not_found: no account uses this username now (never created, deactivated, or renamed). Populated whenever the provider has data for the entity."
    )
    username: str = Field(description="The username that was checked, as sent.")


class TwitterAffiliatesData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    items: list[TwitterAffiliatesItem] = Field(
        description="Accounts affiliated with the organization, as listed on its Affiliates tab. Empty when the account has no affiliates. Populated whenever the provider has data for the entity."
    )
    next_cursor: str | None = Field(
        default=None,
        alias="nextCursor",
        description="Opaque cursor for the next page of affiliates, or null when there are no more. Pass it back as cursor to continue.",
    )


class TwitterAffiliatesItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    avatar_url: str | None = Field(
        default=None,
        alias="avatarUrl",
        description="URL of the affiliated account's profile image, or null when the serving source does not report it.",
    )
    bio: str | None = Field(
        default=None,
        description="The affiliated account's profile bio (some sources leave links in it shortened to t.co), or null when the serving source does not report it.",
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time) the affiliated account was created. Multiply by 1000 for a JS Date in milliseconds. Null when the serving source does not report it.",
    )
    followers: int | None = Field(
        default=None,
        description="How many followers the affiliated account has, or null when the serving source does not report it.",
    )
    following: int | None = Field(
        default=None,
        description="How many accounts the affiliated account follows, or null when the serving source does not report it.",
    )
    id: str = Field(
        description="Numeric X user id of the affiliated account, as a string. Populated whenever the provider has data for the entity."
    )
    location: str | None = Field(
        default=None,
        description="The affiliated account's self-reported location, or null when the serving source does not report it.",
    )
    name: str = Field(
        description="The affiliated account's display name. Populated whenever the provider has data for the entity."
    )
    tweets: int | None = Field(
        default=None,
        description="How many posts the affiliated account has made, or null when the serving source does not report it.",
    )
    username: str = Field(
        description="The affiliated account's handle, without the @. Populated whenever the provider has data for the entity."
    )
    verified: bool | None = Field(
        default=None,
        description="Whether the affiliated account has a blue (paid) verification checkmark, or null when the serving source does not report it.",
    )


class TwitterArticleData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    author: TwitterArticleAuthor = Field(
        description="Article author profile at retrieval time. Populated whenever the provider has data for the entity."
    )
    content_blocks: list[TwitterArticleContentBlock] = Field(
        alias="contentBlocks",
        description="Ordered, explicitly normalized article blocks. Unknown future block types remain representable through type and optional fields. Populated whenever the provider has data for the entity.",
    )
    cover_image: str | None = Field(
        default=None,
        alias="coverImage",
        description="Canonical article cover image URL when available.",
    )
    created_utc: float = Field(
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity.",
    )
    id: str = Field(
        description="Stable X Article entity ID. Populated whenever the provider has data for the entity."
    )
    likes: int | None = Field(
        default=None,
        description="Wrapper post like count at retrieval time. Minimum: 0.",
    )
    preview_text: str | None = Field(
        default=None, alias="previewText", description="Preview text supplied by X."
    )
    quotes: int | None = Field(
        default=None,
        description="Wrapper post quote count at retrieval time. Minimum: 0.",
    )
    replies: int | None = Field(
        default=None,
        description="Wrapper post reply count at retrieval time. Minimum: 0.",
    )
    title: str = Field(
        description="Article title. Populated whenever the provider has data for the entity."
    )
    views: int | None = Field(
        default=None,
        description="Wrapper post view count at retrieval time. Minimum: 0.",
    )


class TwitterArticleAuthor(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    avatar_url: str | None = Field(
        default=None, alias="avatarUrl", description="Profile avatar image URL."
    )
    bio: str | None = Field(default=None, description="Profile biography.")
    blue_verified: bool | None = Field(
        default=None,
        alias="blueVerified",
        description="Whether the account has X blue verification.",
    )
    cover_url: str | None = Field(
        default=None,
        alias="coverUrl",
        description="Profile cover image URL when available.",
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds.",
    )
    followers: int | None = Field(
        default=None, description="Follower count at retrieval time. Minimum: 0."
    )
    following: int | None = Field(
        default=None, description="Following count at retrieval time. Minimum: 0."
    )
    handle: str = Field(
        description="Current X handle without @. Populated whenever the provider has data for the entity."
    )
    id: str = Field(
        description="Stable numeric X user ID. Populated whenever the provider has data for the entity."
    )
    location: str | None = Field(
        default=None, description="Self-reported profile location."
    )
    media_count: int | None = Field(
        default=None,
        alias="mediaCount",
        description="Number of media items the author has published.",
    )
    name: str | None = Field(default=None, description="Profile display name.")
    posts: int | None = Field(
        default=None, description="Number of posts the author has published."
    )
    url: str = Field(
        description="Canonical public X profile URL. Populated whenever the provider has data for the entity."
    )
    verified: bool | None = Field(
        default=None, description="Whether the account has legacy verification."
    )


class TwitterArticleContentBlock(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    entities: list[TwitterArticleEntitie] | None = Field(
        default=None, description="Entity references within the block text."
    )
    height: int | None = Field(
        default=None, description="Image height in pixels when supplied. Minimum: 0."
    )
    image: str | None = Field(
        default=None, description="Canonical image URL for an image block."
    )
    inline_styles: list[TwitterArticleInlineStyle] | None = Field(
        default=None,
        alias="inlineStyles",
        description="Formatting ranges within the block text.",
    )
    text: str | None = Field(
        default=None, description="Text content for a text-bearing block."
    )
    type_: str = Field(
        alias="type",
        description="Block type reported by X, such as unstyled, header-two, image, divider, blockquote, or list item. Populated whenever the provider has data for the entity.",
    )
    width: int | None = Field(
        default=None, description="Image width in pixels when supplied. Minimum: 0."
    )


class TwitterArticleEntitie(BaseModel):
    model_config = ConfigDict(extra="allow")

    key: int = Field(description="Upstream entity table key. Minimum: 0.")
    length: int = Field(description="Entity character length. Minimum: 0.")
    offset: int = Field(description="Zero-based character offset. Minimum: 0.")


class TwitterArticleInlineStyle(BaseModel):
    model_config = ConfigDict(extra="allow")

    length: int = Field(description="Formatted character length. Minimum: 0.")
    offset: int = Field(description="Zero-based character offset. Minimum: 0.")
    style: str = Field(description="Inline style name reported by X.")


class TwitterCommunityData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    created_utc: float = Field(
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Some sources give only the day, then it is midnight UTC of that day.",
    )
    creator_handle: str = Field(
        alias="creatorHandle",
        description="Handle of the account that created the community. Populated whenever the provider has data for the entity.",
    )
    description: str = Field(
        description="Community description text. Populated whenever the provider has data for the entity."
    )
    id: str = Field(
        description="Community identifier. Populated whenever the provider has data for the entity."
    )
    join_policy: str = Field(
        alias="joinPolicy",
        description='How members join, e.g. "open" or "restricted". Populated whenever the provider has data for the entity.',
    )
    member_count: int = Field(
        alias="memberCount", description="Number of members in the community."
    )
    name: str = Field(
        description="Community name. Populated whenever the provider has data for the entity."
    )
    nsfw: bool | None = Field(
        default=None, description="Whether the community is marked not-safe-for-work."
    )
    rules: list[TwitterCommunityRule] | None = Field(
        default=None, description="Rules the community publishes."
    )


class TwitterCommunityRule(BaseModel):
    model_config = ConfigDict(extra="allow")

    name: str | None = Field(default=None, description="Name of the rule.")


class TwitterCommunityMediaData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    next_cursor: str | None = Field(
        default=None,
        alias="nextCursor",
        description="Opaque cursor for the next page, or null when there are no more. Pass it back as cursor to continue.",
    )
    tweets: list[TwitterCommunityMediaTweet] = Field(
        description="Posts on the community's Media tab, newest first. A post whose only media is a link preview card is included with an empty media list. Populated whenever the provider has data for the entity."
    )


class TwitterCommunityMediaTweet(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author_handle: str = Field(
        alias="authorHandle",
        description="Handle of the account that posted, without the @ prefix. Populated whenever the provider has data for the entity.",
    )
    author_id: str | None = Field(
        default=None,
        alias="authorId",
        description="Numeric X user id of the account that posted, as a string.",
    )
    author_name: str | None = Field(
        default=None,
        alias="authorName",
        description="Display name of the account that posted.",
    )
    bookmarks: int | None = Field(default=None, description="Bookmark count.")
    created_utc: float = Field(
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity.",
    )
    id: str = Field(
        description="Numeric post id, as a string. Populated whenever the provider has data for the entity."
    )
    lang: str | None = Field(
        default=None, description="Language code X detected for the post."
    )
    likes: int | None = Field(default=None, description="Like count.")
    media: list[TwitterCommunityMediaMedia] | None = Field(
        default=None,
        description="Photo, video, and GIF attachments on the post; empty for a post whose only media is a link preview card. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    quotes: int | None = Field(default=None, description="Quote count.")
    replies: int | None = Field(default=None, description="Reply count.")
    retweets: int | None = Field(default=None, description="Repost count.")
    text: str = Field(
        description="Text of the post. Populated whenever the provider has data for the entity."
    )
    url: str = Field(
        description="Link to the post on x.com. Populated whenever the provider has data for the entity."
    )
    views: int | None = Field(default=None, description="View count.")


class TwitterCommunityMediaMedia(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    height: int | None = Field(
        default=None,
        description="Pixel height of the media item, when the source reports it.",
    )
    type_: str = Field(alias="type", description="One of photo, video, or gif.")
    url: str = Field(
        description="Image URL. For a video or GIF this is the poster frame."
    )
    video_url: str | None = Field(
        default=None,
        alias="videoUrl",
        description="Playable video file URL. Present only for video and gif items.",
    )
    width: int | None = Field(
        default=None,
        description="Pixel width of the media item, when the source reports it.",
    )


class TwitterCommunityMembersData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    items: list[TwitterCommunityMembersItem] = Field(
        description="The community's members. Populated whenever the provider has data for the entity."
    )
    next_cursor: str | None = Field(
        default=None,
        alias="nextCursor",
        description="Opaque cursor for the next page, or null when there are no more. Pass it back as cursor to continue.",
    )


class TwitterCommunityMembersItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    avatar_url: str | None = Field(
        default=None,
        alias="avatarUrl",
        description="URL of the account's profile image.",
    )
    bio: str | None = Field(
        default=None,
        description="The account's profile bio. Null when the serving source does not report it.",
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="When the account was created. UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Some sources give only the day, then it is midnight UTC of that day. Null when the serving source does not report it.",
    )
    followers: int | None = Field(
        default=None,
        description="How many followers this account has. Null when the serving source does not report it.",
    )
    following: int | None = Field(
        default=None,
        description="How many accounts this account follows. Null when the serving source does not report it.",
    )
    id: str | None = Field(
        default=None, description="Numeric X user id of the account, as a string."
    )
    location: str | None = Field(
        default=None,
        description="The account's self-reported location. Null when the serving source does not report it.",
    )
    name: str = Field(
        description="The account's display name. Populated whenever the provider has data for the entity."
    )
    username: str = Field(
        description="The account's @ handle, without the @ prefix. Populated whenever the provider has data for the entity."
    )


class TwitterCommunityModeratorsData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    items: list[TwitterCommunityModeratorsItem] = Field(
        description="The community's moderators. Populated whenever the provider has data for the entity."
    )
    next_cursor: str | None = Field(
        default=None,
        alias="nextCursor",
        description="Opaque cursor for the next page, or null when there are no more. Pass it back as cursor to continue.",
    )


class TwitterCommunityModeratorsItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    avatar_url: str | None = Field(
        default=None,
        alias="avatarUrl",
        description="URL of the account's profile image.",
    )
    bio: str | None = Field(
        default=None,
        description="The account's profile bio. Null when the serving source does not report it.",
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="When the account was created. UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Some sources give only the day, then it is midnight UTC of that day. Null when the serving source does not report it.",
    )
    followers: int | None = Field(
        default=None,
        description="How many followers this account has. Null when the serving source does not report it.",
    )
    following: int | None = Field(
        default=None,
        description="How many accounts this account follows. Null when the serving source does not report it.",
    )
    id: str | None = Field(
        default=None, description="Numeric X user id of the account, as a string."
    )
    location: str | None = Field(
        default=None,
        description="The account's self-reported location. Null when the serving source does not report it.",
    )
    name: str = Field(
        description="The account's display name. Populated whenever the provider has data for the entity."
    )
    username: str = Field(
        description="The account's @ handle, without the @ prefix. Populated whenever the provider has data for the entity."
    )


class TwitterCommunityNotesData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    has_note: bool = Field(
        alias="hasNote", description="Whether X shows a community note on the post."
    )
    links: list[str] | None = Field(
        default=None,
        description="Full URLs of the links the note cites, in the order they appear. Empty when the post has no note or the note cites none.",
    )
    post_id: str = Field(
        alias="postId",
        description="The post's numeric id, as a string. Populated whenever the provider has data for the entity.",
    )
    text: str | None = Field(
        default=None,
        description="The note's text as X shows it, with long links shortened. Null when the post has no note.",
    )


class TwitterCommunityTweetsData(BaseModel):
    tweets: list[TwitterCommunityTweetsTweet] = Field(
        description="Populated whenever the provider has data for the entity."
    )


class TwitterCommunityTweetsTweet(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author_handle: str = Field(
        alias="authorHandle",
        description="Populated whenever the provider has data for the entity.",
    )
    author_name: str | None = Field(
        default=None,
        alias="authorName",
        description="Display name of the account that posted.",
    )
    author_verified: bool | None = Field(
        default=None,
        alias="authorVerified",
        description="Whether the posting account carries an X blue verification badge.",
    )
    created_utc: float = Field(
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity.",
    )
    favorite_count: int = Field(alias="favoriteCount")
    id: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    lang: str | None = Field(
        default=None, description="Two-letter language code X detected for the post."
    )
    quote_count: int = Field(alias="quoteCount")
    reply_count: int = Field(alias="replyCount")
    retweet_count: int = Field(alias="retweetCount")
    text: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    views: int | None = Field(default=None, description="View count of the post.")


class TwitterFollowRelationshipData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    source_follows_target: bool = Field(
        alias="sourceFollowsTarget",
        description="Whether the source account follows the target account.",
    )
    source_username: str = Field(
        alias="sourceUsername",
        description="The first account's username as X spells it. Populated whenever the provider has data for the entity.",
    )
    target_follows_source: bool = Field(
        alias="targetFollowsSource",
        description="Whether the target account follows the source account.",
    )
    target_username: str = Field(
        alias="targetUsername",
        description="The second account's username as X spells it. Populated whenever the provider has data for the entity.",
    )


class TwitterFollowerIdsData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    ids: list[str] = Field(
        description="Numeric X user ids of the accounts that follow the account, as strings, newest first; up to 5,000 per page. Populated whenever the provider has data for the entity."
    )
    next_cursor: str | None = Field(
        default=None,
        alias="nextCursor",
        description="Opaque cursor for the next page, or null when there are no more. Pass it back as cursor to continue.",
    )


class TwitterFollowersData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    items: list[TwitterFollowersItem] = Field(
        description="Follower records, normalized to a compact shape. Populated whenever the provider has data for the entity."
    )
    next_cursor: str | None = Field(
        default=None,
        alias="nextCursor",
        description="Opaque cursor for the next page of followers, or null when there are no more. Pass it back as cursor to continue.",
    )


class TwitterFollowersItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    avatar_url: str = Field(
        alias="avatarUrl",
        description="URL of the account's profile image (may be empty). Populated whenever the provider has data for the entity.",
    )
    bio: str | None = Field(
        default=None, description="The account's profile bio/description."
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time) the account was created. Multiply by 1000 for a JS Date in milliseconds.",
    )
    followers: int = Field(description="How many followers this account has.")
    following: int | None = Field(
        default=None, description="How many accounts this account follows."
    )
    id: str | None = Field(
        default=None, description="Numeric X user id of the account, as a string."
    )
    listed_count: int | None = Field(
        default=None,
        alias="listedCount",
        description="Number of public lists the account appears on. Null when the serving source does not report it.",
    )
    location: str = Field(
        description="The account's self-reported location (may be empty)."
    )
    name: str = Field(
        description="The account's display name. Populated whenever the provider has data for the entity."
    )
    tweets: int | None = Field(
        default=None,
        description="How many posts this account has published. Null when the serving source does not report it.",
    )
    username: str = Field(
        description="The account's @ handle, without the @ prefix. Populated whenever the provider has data for the entity."
    )
    verified: bool = Field(description="Whether the account is verified.")


class TwitterFollowingData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    items: list[TwitterFollowingItem] = Field(
        description="Followed-account records, normalized to a compact shape. Populated whenever the provider has data for the entity."
    )
    next_cursor: str | None = Field(
        default=None,
        alias="nextCursor",
        description="Opaque cursor for the next page of followed accounts, or null when there are no more. Pass it back as cursor to continue.",
    )


class TwitterFollowingItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    avatar_url: str = Field(
        alias="avatarUrl",
        description="URL of the account's profile image (may be empty). Populated whenever the provider has data for the entity.",
    )
    bio: str = Field(description="The account's profile bio/description.")
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time) the account was created. Multiply by 1000 for a JS Date in milliseconds. Some sources give only the day, then it is midnight UTC of that day.",
    )
    followers: int = Field(description="How many followers this account has.")
    following: int = Field(description="How many accounts this account follows.")
    id: str | None = Field(
        default=None, description="Numeric X user id of the account, as a string."
    )
    location: str | None = Field(
        default=None, description="The account's self-reported location (may be empty)."
    )
    name: str = Field(
        description="The account's display name. Populated whenever the provider has data for the entity."
    )
    posts: int | None = Field(
        default=None, description="Number of posts the account has published."
    )
    username: str = Field(
        description="The account's @ handle, without the @ prefix. Populated whenever the provider has data for the entity."
    )


class TwitterFollowingIdsData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    ids: list[str] = Field(
        description="Numeric X user ids of the accounts followed by the account, as strings, newest first; up to 5,000 per page. Populated whenever the provider has data for the entity."
    )
    next_cursor: str | None = Field(
        default=None,
        alias="nextCursor",
        description="Opaque cursor for the next page, or null when there are no more. Pass it back as cursor to continue.",
    )


class TwitterHashflagsData(BaseModel):
    hashflags: list[TwitterHashflagsHashflag] = Field(
        description="Every hashflag X currently publishes. Populated whenever the provider has data for the entity."
    )


class TwitterHashflagsHashflag(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    ends_utc: float | None = Field(
        default=None,
        alias="endsUtc",
        description="UTC epoch timestamp in seconds (Unix time) the hashflag stops showing. Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    hashtag: str = Field(
        description="The hashtag text, without the #. Populated whenever the provider has data for the entity."
    )
    image: str = Field(
        description="URL of the custom emoji image shown beside the hashtag. Populated whenever the provider has data for the entity."
    )
    starts_utc: float | None = Field(
        default=None,
        alias="startsUtc",
        description="UTC epoch timestamp in seconds (Unix time) the hashflag becomes active. Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )


class TwitterHiddenRepliesData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    items: list[TwitterHiddenRepliesItem] = Field(
        description="Replies the post's author has hidden, one page at a time. Populated whenever the provider has data for the entity."
    )
    next_cursor: str | None = Field(
        default=None,
        alias="nextCursor",
        description="Opaque cursor for the next page of hidden replies, or null when there are no more. Pass it back as cursor to continue.",
    )


class TwitterHiddenRepliesItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author_handle: str | None = Field(
        default=None,
        alias="authorHandle",
        description="Handle of the post's author, without the @ prefix. Empty when the source omits it.",
    )
    author_name: str | None = Field(
        default=None,
        alias="authorName",
        description="Display name of the post's author. Empty when the source omits it.",
    )
    created_utc: float = Field(
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds.",
    )
    id: str = Field(
        description="The post's numeric id, as a string. Populated whenever the provider has data for the entity."
    )
    like_count: int | None = Field(
        default=None,
        alias="likeCount",
        description="Number of likes on the post. Null when the source does not report it.",
    )
    quote_count: int | None = Field(
        default=None,
        alias="quoteCount",
        description="Number of quote posts of the post. Null when the source does not report it.",
    )
    reply_count: int | None = Field(
        default=None,
        alias="replyCount",
        description="Number of replies to the post. Null when the source does not report it.",
    )
    repost_count: int | None = Field(
        default=None,
        alias="repostCount",
        description="Number of reposts of the post. Null when the source does not report it.",
    )
    text: str = Field(
        description="The post's text. Empty for a media-only post with no text."
    )
    url: str = Field(
        description="Canonical x.com URL of the post, with tracking query params stripped. Populated whenever the provider has data for the entity."
    )
    view_count: int | None = Field(
        default=None,
        alias="viewCount",
        description="Number of views of the post. Null when the source does not report it.",
    )


class TwitterHighlightsData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    next_cursor: str | None = Field(
        alias="nextCursor",
        description="Opaque cursor for the next page, or null when there are no more. Pass it back as cursor to continue.",
    )
    tweets: list[TwitterHighlightsTweet] = Field(
        description="Posts on the account's Highlights tab, newest first. Empty when the account has highlighted nothing. Populated whenever the provider has data for the entity."
    )


class TwitterHighlightsTweet(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author_handle: str | None = Field(
        default=None,
        alias="authorHandle",
        description="Handle of the account that posted, or null when the serving source does not report it.",
    )
    author_id: str | None = Field(
        default=None,
        alias="authorId",
        description="Numeric X user id of the account that posted, as a string, or null when the serving source does not report it.",
    )
    author_image: str | None = Field(
        default=None,
        alias="authorImage",
        description="Avatar image URL of the account that posted, or null when the serving source does not report it.",
    )
    author_name: str | None = Field(
        default=None,
        alias="authorName",
        description="Display name of the account that posted, or null when the serving source does not report it.",
    )
    bookmarks: int | None = Field(
        default=None,
        description="Number of bookmarks, or null when the serving source does not report it.",
    )
    conversation_id: str | None = Field(
        default=None,
        alias="conversationId",
        description="Id of the conversation the post belongs to, as a string, or null when the serving source does not report it.",
    )
    created_utc: float = Field(
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity.",
    )
    id: str = Field(
        description="The post's numeric tweet ID, represented as a string. Populated whenever the provider has data for the entity."
    )
    is_pinned: bool | None = Field(
        default=None,
        alias="isPinned",
        description="Whether X marks the post as pinned on the profile, or null when the serving source does not publish it.",
    )
    is_reply: bool | None = Field(
        default=None,
        alias="isReply",
        description="Whether X marks the record as a reply. Certified Posts-tab captures use this for self-thread continuations, or null when the serving source does not report it.",
    )
    lang: str | None = Field(
        default=None,
        description="Language code reported for the post, when available, or null when the serving source does not report it.",
    )
    likes: int | None = Field(
        default=None,
        description="Number of likes, or null when the serving source does not report it.",
    )
    media: list[TwitterHighlightsMedia] | None = Field(
        default=None,
        description="Photo, video, and GIF attachments on the post. Empty when the post has none. An attachment the serving source returns with no image or video address is left out.",
    )
    quotes: int | None = Field(
        default=None,
        description="Number of quote posts, or null when the serving source does not report it.",
    )
    replies: int | None = Field(
        default=None,
        description="Number of replies, or null when the serving source does not report it.",
    )
    retweets: int | None = Field(
        default=None,
        description="Number of reposts or retweets, or null when the serving source does not report it.",
    )
    source: str | None = Field(
        default=None,
        description='Client the post was sent from, e.g. "Twitter Web App", or null when the serving source does not report it.',
    )
    text: str = Field(
        description="The post text. Empty for media-only posts. Populated whenever the provider has data for the entity."
    )
    url: str = Field(
        description="Canonical x.com URL of the post. Populated whenever the provider has data for the entity."
    )
    views: int | None = Field(
        default=None,
        description="Number of views, or null when the serving source does not report it.",
    )


class TwitterHighlightsMedia(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    height: int | None = Field(
        default=None,
        description="Pixel height of the media item, when the source reports it.",
    )
    type_: str = Field(alias="type", description="One of photo, video, or gif.")
    url: str = Field(
        description="Image URL. For a video or GIF this is the poster frame when the serving source gives one, otherwise the video file. X media URLs on pbs.twimg.com are publicly fetchable without authentication."
    )
    video_url: str | None = Field(
        default=None,
        alias="videoUrl",
        description="Playable video file URL. Present only for video and gif items.",
    )
    width: int | None = Field(
        default=None,
        description="Pixel width of the media item, when the source reports it.",
    )


class TwitterJobData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    apply_url: str | None = Field(
        default=None,
        alias="applyUrl",
        description="The employer's own application page. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    company_id: str | None = Field(
        default=None, alias="companyId", description="X's id for the hiring company."
    )
    company_logo: str | None = Field(
        default=None, alias="companyLogo", description="Company logo image URL."
    )
    company_name: str | None = Field(
        default=None,
        alias="companyName",
        description="Name of the hiring company. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    description: str | None = Field(
        default=None,
        description="Full job description as plain text, one paragraph per line. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    id: str = Field(
        description="Numeric job id. Populated whenever the provider has data for the entity."
    )
    location: str | None = Field(
        default=None,
        description="Where the job is based, as the employer wrote it; several places are separated by semicolons. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    location_type: str | None = Field(
        default=None,
        alias="locationType",
        description='Work arrangement as X reports it, e.g. "onsite", "remote" or "hybrid".',
    )
    posted_by_handle: str | None = Field(
        default=None,
        alias="postedByHandle",
        description="Handle of the account that posted the job, without the @.",
    )
    posted_by_id: str | None = Field(
        default=None,
        alias="postedById",
        description="Numeric X user id of the account that posted the job.",
    )
    team: str | None = Field(
        default=None, description="Team or department the job belongs to."
    )
    title: str = Field(
        description="Job title. Populated whenever the provider has data for the entity."
    )
    url: str = Field(
        description="Canonical x.com URL of the job listing. Populated whenever the provider has data for the entity."
    )


class TwitterListData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="When the list was created. UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds.",
    )
    description: str | None = Field(
        default=None, description="The list's description (may be empty)."
    )
    follower_count: int | None = Field(
        default=None,
        alias="followerCount",
        description="How many accounts follow the list.",
    )
    id: str = Field(
        description="Numeric X list id, as a string. The list lives at https://x.com/i/lists/<id>. Populated whenever the provider has data for the entity."
    )
    member_count: int | None = Field(
        default=None,
        alias="memberCount",
        description="How many accounts are members of the list.",
    )
    name: str = Field(
        description="The list's name. Populated whenever the provider has data for the entity."
    )
    owner_id: str | None = Field(
        default=None,
        alias="ownerId",
        description="Numeric X user id of the list's owner, as a string.",
    )
    owner_username: str | None = Field(
        default=None,
        alias="ownerUsername",
        description="Handle of the list's owner, without the @ prefix.",
    )
    private: bool | None = Field(
        default=None, description="Whether the list is private."
    )


class TwitterListFollowersData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    items: list[TwitterListFollowersItem] = Field(
        description="The list's followers. Populated whenever the provider has data for the entity."
    )
    next_cursor: str | None = Field(
        default=None,
        alias="nextCursor",
        description="Opaque cursor for the next page, or null when there are no more. Pass it back as cursor to continue.",
    )


class TwitterListFollowersItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    avatar_url: str | None = Field(
        default=None,
        alias="avatarUrl",
        description="URL of the account's profile image.",
    )
    bio: str | None = Field(default=None, description="The account's profile bio.")
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="When the account was created. UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds.",
    )
    followers: int | None = Field(
        default=None, description="How many followers this account has."
    )
    following: int | None = Field(
        default=None, description="How many accounts this account follows."
    )
    id: str | None = Field(
        default=None, description="Numeric X user id of the account, as a string."
    )
    location: str | None = Field(
        default=None, description="The account's self-reported location."
    )
    name: str = Field(
        description="The account's display name. Populated whenever the provider has data for the entity."
    )
    username: str = Field(
        description="The account's @ handle, without the @ prefix. Populated whenever the provider has data for the entity."
    )


class TwitterListMembersData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    items: list[TwitterListMembersItem] = Field(
        description="The list's members. Populated whenever the provider has data for the entity."
    )
    next_cursor: str | None = Field(
        default=None,
        alias="nextCursor",
        description="Opaque cursor for the next page, or null when there are no more. Pass it back as cursor to continue.",
    )


class TwitterListMembersItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    avatar_url: str | None = Field(
        default=None,
        alias="avatarUrl",
        description="URL of the account's profile image.",
    )
    bio: str | None = Field(default=None, description="The account's profile bio.")
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="When the account was created. UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Some sources give only the day, then it is midnight UTC of that day.",
    )
    followers: int | None = Field(
        default=None, description="How many followers this account has."
    )
    following: int | None = Field(
        default=None, description="How many accounts this account follows."
    )
    id: str | None = Field(
        default=None, description="Numeric X user id of the account, as a string."
    )
    location: str | None = Field(
        default=None, description="The account's self-reported location."
    )
    name: str = Field(
        description="The account's display name. Populated whenever the provider has data for the entity."
    )
    username: str = Field(
        description="The account's @ handle, without the @ prefix. Populated whenever the provider has data for the entity."
    )


class TwitterListTweetsData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    next_cursor: str | None = Field(
        default=None,
        alias="nextCursor",
        description="Opaque cursor for the next page, or null when there are no more. Pass it back as cursor to continue.",
    )
    tweets: list[TwitterListTweetsTweet] = Field(
        description="Posts on the list's timeline in the order X shows them there, which is recent first but not strictly by post time. Populated whenever the provider has data for the entity."
    )


class TwitterListTweetsTweet(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author_handle: str = Field(
        alias="authorHandle",
        description="Handle of the account that posted, without the @ prefix. Populated whenever the provider has data for the entity.",
    )
    author_id: str | None = Field(
        default=None,
        alias="authorId",
        description="Numeric X user id of the account that posted, as a string.",
    )
    author_name: str | None = Field(
        default=None,
        alias="authorName",
        description="Display name of the account that posted.",
    )
    bookmarks: int | None = Field(default=None, description="Bookmark count.")
    created_utc: float = Field(
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity.",
    )
    id: str = Field(
        description="Numeric post id, as a string. Populated whenever the provider has data for the entity."
    )
    lang: str | None = Field(
        default=None, description="Language code X detected for the post."
    )
    likes: int | None = Field(default=None, description="Like count.")
    quotes: int | None = Field(default=None, description="Quote count.")
    replies: int | None = Field(default=None, description="Reply count.")
    retweets: int | None = Field(default=None, description="Repost count.")
    text: str = Field(
        description="Text of the post. Populated whenever the provider has data for the entity."
    )
    url: str = Field(
        description="Link to the post on x.com. Populated whenever the provider has data for the entity."
    )
    views: int | None = Field(default=None, description="View count.")


class TwitterLiveStatusData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    broadcast_id: str | None = Field(
        default=None,
        alias="broadcastId",
        description="Id of the live broadcast; null when the account is not live.",
    )
    live: bool = Field(
        description="Whether the account is broadcasting live on X right now."
    )
    started_utc: float | None = Field(
        default=None,
        alias="startedUtc",
        description="UTC epoch timestamp in seconds (Unix time) the live broadcast started. Multiply by 1000 for a JS Date in milliseconds. Null when not live.",
    )
    username: str = Field(description="The username that was checked, as sent.")
    viewers: int | None = Field(
        default=None,
        description="How many people are watching the live broadcast; null when not live.",
    )


class TwitterPlaceData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    country: str | None = Field(
        default=None,
        description="Country name. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    country_code: str | None = Field(
        default=None,
        alias="countryCode",
        description="ISO 3166-1 alpha-2 country code. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    full_name: str | None = Field(
        default=None,
        alias="fullName",
        description='Full place name with its region or country, e.g. "Paris, France". Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.',
    )
    id: str = Field(
        description="X place id (a 16-character hex string). Populated whenever the provider has data for the entity."
    )
    latitude: float | None = Field(
        default=None,
        description="Latitude of the place's center. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    longitude: float | None = Field(
        default=None,
        description="Longitude of the place's center. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    name: str = Field(
        description="Short place name. Populated whenever the provider has data for the entity."
    )
    place_type: str | None = Field(
        default=None,
        alias="placeType",
        description='Kind of place as X reports it, e.g. "city", "admin", "country" or "poi". Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.',
    )


class TwitterPlacesData(BaseModel):
    places: list[TwitterPlacesPlace] = Field(
        description="Places matching the query, in X's order (up to 20). Populated whenever the provider has data for the entity."
    )


class TwitterPlacesPlace(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    country: str | None = Field(
        default=None,
        description="Country name. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    country_code: str | None = Field(
        default=None,
        alias="countryCode",
        description="ISO 3166-1 alpha-2 country code. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    full_name: str | None = Field(
        default=None,
        alias="fullName",
        description='Full place name with its region or country, e.g. "Paris, France". Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.',
    )
    id: str = Field(
        description="X place id (a 16-character hex string). Populated whenever the provider has data for the entity."
    )
    latitude: float | None = Field(
        default=None,
        description="Latitude of the place's center. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    longitude: float | None = Field(
        default=None,
        description="Longitude of the place's center. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    name: str = Field(
        description="Short place name. Populated whenever the provider has data for the entity."
    )
    place_type: str | None = Field(
        default=None,
        alias="placeType",
        description='Kind of place as X reports it, e.g. "city", "admin", "country" or "poi". Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.',
    )


class TwitterProfileData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    affiliates_count: int | None = Field(
        default=None,
        alias="affiliatesCount",
        description="Number of affiliated accounts an organization account lists. Null for an account without affiliates, or when the serving source does not report it.",
    )
    avatar_url: str = Field(
        alias="avatarUrl",
        description="Populated whenever the provider has data for the entity.",
    )
    bio: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    cover_url: str | None = Field(
        default=None,
        alias="coverUrl",
        description="Profile banner image URL of the account.",
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time) the account was created. Multiply by 1000 for a JS Date in milliseconds.",
    )
    display_name: str = Field(
        alias="displayName",
        description="Populated whenever the provider has data for the entity.",
    )
    followers: int
    following: int
    handle: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    id: str | None = Field(
        default=None, description="Numeric X user id of the account, as a string."
    )
    likes_count: int | None = Field(
        default=None,
        alias="likesCount",
        description="Number of posts the account has liked. Null when the serving source does not report it.",
    )
    listed_count: int | None = Field(
        default=None,
        alias="listedCount",
        description="Number of public lists the account appears on. Null when the serving source does not report it.",
    )
    location: str | None = Field(
        default=None, description="Location text on the account's profile."
    )
    media_count: int | None = Field(
        default=None,
        alias="mediaCount",
        description="Number of media items the account has posted.",
    )
    pinned_post_ids: list[str] | None = Field(
        default=None,
        alias="pinnedPostIds",
        description="Ids of the posts pinned to the account's profile.",
    )
    private: bool | None = Field(
        default=None, description="Whether the account is protected (private)."
    )
    tweets: int
    verification_type: str | None = Field(
        default=None,
        alias="verificationType",
        description="Organization verification X shows on the account, such as Business or Government. Null when the account has none, or when the serving source does not report it.",
    )
    verified: bool
    website: str


class TwitterProfileAboutData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    account_based_in: str | None = Field(
        default=None,
        alias="accountBasedIn",
        description='The country or region X shows the account as based in on its About this account page, e.g. "Europe" or "United States". Null when X shows none. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.',
    )
    account_based_in_accurate: bool | None = Field(
        default=None,
        alias="accountBasedInAccurate",
        description="Whether X marks the based-in location as accurate (false when X notes it may be affected by a VPN or travel), or null when the serving source does not report it.",
    )
    avatar_url: str | None = Field(
        default=None,
        alias="avatarUrl",
        description="URL of the account's profile image, or null when the serving source does not report it.",
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time) the account was created. Multiply by 1000 for a JS Date in milliseconds. Some sources give only the day, then it is midnight UTC of that day. Null when the serving source does not report it.",
    )
    display_name: str | None = Field(
        default=None,
        alias="displayName",
        description="The account's display name, or null when the serving source does not report it.",
    )
    handle: str = Field(
        description="The account's handle, without the @. Populated whenever the provider has data for the entity."
    )
    id: str = Field(
        description="Numeric X user id of the account, as a string. Populated whenever the provider has data for the entity."
    )
    identity_verified: bool | None = Field(
        default=None,
        alias="identityVerified",
        description="Whether the account holder verified their government ID with X, or null when the serving source does not report it.",
    )
    private: bool | None = Field(
        default=None,
        description="Whether the account is protected (private), or null when the serving source does not report it.",
    )
    signup_source: str | None = Field(
        default=None,
        alias="signupSource",
        description='Where X says the account was created, e.g. "Europe App Store" or "Web", or null when the serving source does not report it.',
    )
    username_changes: int | None = Field(
        default=None,
        alias="usernameChanges",
        description="How many times the account has changed its username, or null when the serving source does not report it.",
    )
    username_last_changed_utc: float | None = Field(
        default=None,
        alias="usernameLastChangedUtc",
        description="UTC epoch timestamp in seconds (Unix time) of the last username change. Multiply by 1000 for a JS Date in milliseconds. Null when the account never changed it or the serving source does not report it.",
    )
    verified: bool | None = Field(
        default=None,
        description="Whether the account has a blue (paid) verification checkmark, or null when the serving source does not report it.",
    )
    verified_since_utc: float | None = Field(
        default=None,
        alias="verifiedSinceUtc",
        description="UTC epoch timestamp in seconds (Unix time) the account has been verified since. Multiply by 1000 for a JS Date in milliseconds. Null when it is not verified or the serving source does not report it.",
    )


class TwitterQuotesData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    items: list[TwitterQuotesItem] = Field(
        description="Posts that quote the requested post, one page at a time. Populated whenever the provider has data for the entity."
    )
    next_cursor: str | None = Field(
        default=None,
        alias="nextCursor",
        description="Opaque cursor for the next page of quote posts, or null when there are no more. Pass it back as cursor to continue.",
    )


class TwitterQuotesItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author_handle: str | None = Field(
        default=None,
        alias="authorHandle",
        description="Handle of the post's author, without the @ prefix. Empty when the source omits it.",
    )
    author_name: str | None = Field(
        default=None,
        alias="authorName",
        description="Display name of the post's author. Empty when the source omits it.",
    )
    created_utc: float = Field(
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds.",
    )
    id: str = Field(
        description="The post's numeric id, as a string. Populated whenever the provider has data for the entity."
    )
    like_count: int | None = Field(
        default=None,
        alias="likeCount",
        description="Number of likes on the post. Null when the source does not report it.",
    )
    quote_count: int | None = Field(
        default=None,
        alias="quoteCount",
        description="Number of quote posts of the post. Null when the source does not report it.",
    )
    reply_count: int | None = Field(
        default=None,
        alias="replyCount",
        description="Number of replies to the post. Null when the source does not report it.",
    )
    repost_count: int | None = Field(
        default=None,
        alias="repostCount",
        description="Number of reposts of the post. Null when the source does not report it.",
    )
    text: str = Field(
        description="The post's text. Empty for a media-only post with no text."
    )
    url: str = Field(
        description="Canonical x.com URL of the post, with tracking query params stripped. Populated whenever the provider has data for the entity."
    )
    view_count: int | None = Field(
        default=None,
        alias="viewCount",
        description="Number of views of the post. Null when the source does not report it.",
    )


class TwitterRepliesData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    items: list[TwitterRepliesItem] = Field(
        description="Reply records for the requested post. Populated whenever the provider has data for the entity."
    )
    next_cursor: str | None = Field(
        default=None,
        alias="nextCursor",
        description="Opaque cursor for the next page of replies, or null when there are no more. Pass it back as cursor to continue.",
    )


class TwitterRepliesItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author_handle: str | None = Field(
        default=None,
        alias="authorHandle",
        description="Screen name / handle of the reply's author, without the @ prefix.",
    )
    author_id: str | None = Field(
        default=None,
        alias="authorId",
        description="Numeric X user id of the reply's author, as a string. Null when the serving source does not report it.",
    )
    author_image: str | None = Field(
        default=None,
        alias="authorImage",
        description="Avatar image URL of the reply's author. Null when the serving source does not report it.",
    )
    author_name: str | None = Field(
        default=None,
        alias="authorName",
        description="Display name of the reply's author. Empty when the upstream omits it.",
    )
    author_verified: bool | None = Field(
        default=None,
        alias="authorVerified",
        description="Whether the reply's author carries an X blue verification badge. Null when the serving source does not report it.",
    )
    bookmark_count: int | None = Field(
        default=None,
        alias="bookmarkCount",
        description="Number of bookmarks of this reply. Null when the serving source does not report it.",
    )
    conversation_id: str | None = Field(
        default=None,
        alias="conversationId",
        description="Id of the conversation the reply belongs to, as a string.",
    )
    created_utc: float = Field(
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds.",
    )
    id: str = Field(
        description="The reply's numeric tweet ID, as a string. Populated whenever the provider has data for the entity."
    )
    lang: str | None = Field(
        default=None,
        description="Language code X detected for the reply. Null when the serving source does not report it.",
    )
    like_count: int | None = Field(
        default=None, alias="likeCount", description="Number of likes on this reply."
    )
    media: list[TwitterRepliesMedia] | None = Field(
        default=None,
        description="Photo, video, and GIF attachments on the post. Empty when the post has none. An attachment the serving source returns with no image or video address is left out.",
    )
    place: TwitterRepliesPlace | None = Field(
        default=None,
        description="Place the author tagged on the reply. Null when the reply has no tagged place, or when the serving source does not report it.",
    )
    quote_count: int | None = Field(
        default=None,
        alias="quoteCount",
        description="Number of quote tweets of this reply.",
    )
    reply_count: int | None = Field(
        default=None, alias="replyCount", description="Number of replies to this reply."
    )
    repost_count: int | None = Field(
        default=None,
        alias="repostCount",
        description="Number of reposts/retweets of this reply.",
    )
    text: str = Field(
        description="The reply's text. Empty for media-only replies with no text."
    )
    url: str = Field(
        description="Canonical x.com URL of the reply, with tracking query params stripped. Populated whenever the provider has data for the entity."
    )
    view_count: int | None = Field(
        default=None,
        alias="viewCount",
        description="Number of views of this reply. Null when the source does not report it, as for posts older than X view counts.",
    )


class TwitterRepliesMedia(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    duration_ms: int | None = Field(
        default=None,
        alias="durationMs",
        description="Length of a video in milliseconds. Absent when the serving source does not report it.",
    )
    height: int | None = Field(
        default=None,
        description="Pixel height of the media item, when the lane reports it.",
    )
    type_: str = Field(alias="type", description="One of photo, video, or gif.")
    url: str = Field(
        description="Image URL. For a video or GIF this is the poster/thumbnail frame. X media URLs on pbs.twimg.com are publicly fetchable without authentication; append ?name=orig for the full-resolution original."
    )
    video_url: str | None = Field(
        default=None,
        alias="videoUrl",
        description="Playable video file URL. Present only for video and gif items.",
    )
    width: int | None = Field(
        default=None,
        description="Pixel width of the media item, when the lane reports it.",
    )


class TwitterRepliesPlace(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    country: str | None = Field(default=None, description="Country name.")
    country_code: str | None = Field(
        default=None, alias="countryCode", description="Two-letter country code."
    )
    full_name: str | None = Field(
        default=None,
        alias="fullName",
        description="Full name of the place, such as Stockholm, Sweden.",
    )
    name: str | None = Field(
        default=None, description="Short name of the place, such as a city."
    )
    place_type: str | None = Field(
        default=None,
        alias="placeType",
        description="Kind of place X reports, such as city or country.",
    )


class TwitterRetweetersData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    items: list[TwitterRetweetersItem] = Field(
        description="Accounts that reposted the post, one page at a time. Populated whenever the provider has data for the entity."
    )
    next_cursor: str | None = Field(
        default=None,
        alias="nextCursor",
        description="Opaque cursor for the next page of reposters, or null when there are no more. Pass it back as cursor to continue.",
    )


class TwitterRetweetersItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    avatar_url: str | None = Field(
        default=None,
        alias="avatarUrl",
        description="URL of the account's profile image. Null when the source does not report it.",
    )
    bio: str | None = Field(
        default=None, description="The account's profile bio. Empty when it has none."
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time) the account was created. Multiply by 1000 for a JS Date in milliseconds. Some sources give only the day, then it is midnight UTC of that day. Null when the source does not report it.",
    )
    followers: int | None = Field(
        default=None,
        description="How many followers the account has. Null when the source does not report it.",
    )
    following: int | None = Field(
        default=None,
        description="How many accounts the account follows. Null when the source does not report it.",
    )
    id: str = Field(
        description="Numeric X user id of the account, as a string. Populated whenever the provider has data for the entity."
    )
    location: str | None = Field(
        default=None,
        description="The account's self-reported location. Null when the source does not report it.",
    )
    name: str = Field(
        description="The account's display name. Populated whenever the provider has data for the entity."
    )
    username: str = Field(
        description="The account's @ handle, without the @ prefix. Populated whenever the provider has data for the entity."
    )
    verified: bool | None = Field(
        default=None,
        description="Whether the account shows X's blue verified check. Null when the source does not report it.",
    )


class TwitterSearchData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    items: list[TwitterSearchItem] = Field(
        description="Tweet records: text, author profile, timestamp, and engagement metrics (likes, retweets, replies, views). Populated whenever the provider has data for the entity."
    )
    next_cursor: str | None = Field(
        default=None,
        alias="nextCursor",
        description="Opaque cursor for the next page of search results, or null when there are no more. Pass it back as cursor to continue.",
    )


class TwitterSearchItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author_bio: str | None = Field(
        default=None,
        alias="authorBio",
        description="Profile bio of the account that posted. Null when the account shows none or the serving source does not report it.",
    )
    author_created_utc: float | None = Field(
        default=None,
        alias="authorCreatedUtc",
        description="UTC epoch timestamp in seconds (Unix time) the posting account was created. Multiply by 1000 for a JS Date in milliseconds. Null when the serving source does not report it.",
    )
    author_followers: int | None = Field(
        default=None,
        alias="authorFollowers",
        description="Follower count of the account that posted.",
    )
    author_following: int | None = Field(
        default=None,
        alias="authorFollowing",
        description="How many accounts the posting account follows. Null when the serving source does not report it.",
    )
    author_id: str | None = Field(
        default=None,
        alias="authorId",
        description="Numeric X user id of the account that posted, as a string.",
    )
    author_image: str | None = Field(
        default=None,
        alias="authorImage",
        description="Avatar image URL of the account that posted.",
    )
    author_location: str | None = Field(
        default=None,
        alias="authorLocation",
        description="Location text on the posting account's profile. Null when the account shows none or the serving source does not report it.",
    )
    author_name: str | None = Field(
        default=None,
        alias="authorName",
        description="Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    author_tweet_count: int | None = Field(
        default=None,
        alias="authorTweetCount",
        description="How many posts the posting account has made. Null when the serving source does not report it.",
    )
    author_username: str | None = Field(
        default=None,
        alias="authorUsername",
        description="Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    author_verification_type: str | None = Field(
        default=None,
        alias="authorVerificationType",
        description="Kind of verification the posting account holds, such as Business or Government. Null when it holds none of these or the serving source does not report it.",
    )
    author_verified: bool | None = Field(default=None, alias="authorVerified")
    bookmark_count: int | None = Field(default=None, alias="bookmarkCount")
    conversation_id: str | None = Field(default=None, alias="conversationId")
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    id: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    in_reply_to_id: str | None = Field(
        default=None,
        alias="inReplyToId",
        description="Id of the post this post directly replies to, as a string, or null when the post is not a reply or the serving source does not report it.",
    )
    in_reply_to_user_id: str | None = Field(
        default=None,
        alias="inReplyToUserId",
        description="Numeric X user id of the account this post directly replies to, as a string, or null when the post is not a reply or the serving source does not report it.",
    )
    in_reply_to_username: str | None = Field(
        default=None,
        alias="inReplyToUsername",
        description="Username of the account this post directly replies to, without the @, or null when the post is not a reply or the serving source does not report it.",
    )
    is_reply: bool | None = Field(default=None, alias="isReply")
    lang: str | None = None
    like_count: int | None = Field(default=None, alias="likeCount")
    media: list[TwitterSearchMedia] | None = Field(
        default=None,
        description="Photo, video, and GIF attachments on the post. Empty when the post has none, and left out of the post when it has some but the serving source does not report them. An attachment the serving source returns with no image or video address is left out.",
    )
    quote_count: int | None = Field(default=None, alias="quoteCount")
    quoted_post: TwitterSearchQuotedPost | None = Field(
        default=None,
        alias="quotedPost",
        description="The post this post quotes, with its id, url, text and author username, and where the serving source reports them its author name, creation time, engagement counts and media. Null when the post quotes nothing, when it is a retweet (the retweeted post's own quote is not repeated here), or when the serving source does not report the quoted post. Some sources report only its id and url, without its text or author; name quotedPost in requireFields to be served only by a source that reports all four.",
    )
    reply_count: int | None = Field(default=None, alias="replyCount")
    retweet_count: int | None = Field(default=None, alias="retweetCount")
    retweeted_post: TwitterSearchRetweetedPost | None = Field(
        default=None,
        alias="retweetedPost",
        description='The post this post retweets, with its id, url, text and author username, and where the serving source reports them its author name, creation time, engagement counts and media. Null when the post is not a retweet or the serving source does not report the retweeted post. Some sources report only its id and url, without its text or author; name retweetedPost in requireFields to be served only by a source that reports all four. The post\'s own text is unchanged: on a retweet some sources give it as "RT @user: ...".',
    )
    source: str | None = Field(
        default=None,
        description='Client the post was sent from, e.g. "Twitter Web App". Null when the serving source does not report it.',
    )
    text: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    url: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    view_count: int | None = Field(
        default=None,
        alias="viewCount",
        description="Number of views. Null when the source does not report it, as for posts older than X view counts.",
    )


class TwitterSearchMedia(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    duration_ms: int | None = Field(
        default=None,
        alias="durationMs",
        description="Length of the video in milliseconds. Present only for videos whose source reports it.",
    )
    height: int | None = Field(
        default=None,
        description="Pixel height of the media item, when the lane reports it.",
    )
    type_: str = Field(alias="type", description="One of photo, video, or gif.")
    url: str = Field(
        description="Image URL. For a video or GIF this is the poster/thumbnail frame. X media URLs on pbs.twimg.com are publicly fetchable without authentication; append ?name=orig for the full-resolution original."
    )
    video_url: str | None = Field(
        default=None,
        alias="videoUrl",
        description="Playable video file URL. Present only for video and gif items.",
    )
    width: int | None = Field(
        default=None,
        description="Pixel width of the media item, when the lane reports it.",
    )


class TwitterSearchQuotedPost(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author_name: str | None = Field(
        default=None,
        alias="authorName",
        description="Display name of the account that posted the quoted post.",
    )
    author_username: str | None = Field(
        default=None,
        alias="authorUsername",
        description="Username of the account that posted the quoted post, without the @.",
    )
    bookmark_count: int | None = Field(
        default=None,
        alias="bookmarkCount",
        description="Bookmark count of the quoted post.",
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time) the quoted post was created. Multiply by 1000 for a JS Date in milliseconds.",
    )
    id: str | None = Field(
        default=None, description="Id of the quoted post, as a string."
    )
    like_count: int | None = Field(
        default=None, alias="likeCount", description="Like count of the quoted post."
    )
    media: list[TwitterSearchMedia] | None = Field(
        default=None,
        description="Photo, video, and GIF attachments on the quoted post.",
    )
    quote_count: int | None = Field(
        default=None, alias="quoteCount", description="Quote count of the quoted post."
    )
    reply_count: int | None = Field(
        default=None, alias="replyCount", description="Reply count of the quoted post."
    )
    retweet_count: int | None = Field(
        default=None,
        alias="retweetCount",
        description="Retweet count of the quoted post.",
    )
    text: str | None = Field(default=None, description="Text of the quoted post.")
    url: str | None = Field(default=None, description="Link to the quoted post on X.")
    view_count: int | None = Field(
        default=None, alias="viewCount", description="View count of the quoted post."
    )


class TwitterSearchRetweetedPost(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author_name: str | None = Field(
        default=None,
        alias="authorName",
        description="Display name of the account that posted the retweeted post.",
    )
    author_username: str | None = Field(
        default=None,
        alias="authorUsername",
        description="Username of the account that posted the retweeted post, without the @.",
    )
    bookmark_count: int | None = Field(
        default=None,
        alias="bookmarkCount",
        description="Bookmark count of the retweeted post.",
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time) the retweeted post was created. Multiply by 1000 for a JS Date in milliseconds.",
    )
    id: str | None = Field(
        default=None, description="Id of the retweeted post, as a string."
    )
    like_count: int | None = Field(
        default=None, alias="likeCount", description="Like count of the retweeted post."
    )
    media: list[TwitterSearchMedia] | None = Field(
        default=None,
        description="Photo, video, and GIF attachments on the retweeted post.",
    )
    quote_count: int | None = Field(
        default=None,
        alias="quoteCount",
        description="Quote count of the retweeted post.",
    )
    reply_count: int | None = Field(
        default=None,
        alias="replyCount",
        description="Reply count of the retweeted post.",
    )
    retweet_count: int | None = Field(
        default=None,
        alias="retweetCount",
        description="Retweet count of the retweeted post.",
    )
    text: str | None = Field(default=None, description="Text of the retweeted post.")
    url: str | None = Field(
        default=None, description="Link to the retweeted post on X."
    )
    view_count: int | None = Field(
        default=None, alias="viewCount", description="View count of the retweeted post."
    )


class TwitterSearchCommunitiesData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    communities: list[TwitterSearchCommunitiesCommunitie] = Field(
        description="Matching X (Twitter) communities. Search returns a summary record; pass url to twitter.community for the full detail, or to twitter.community_tweets for its posts. Populated whenever the provider has data for the entity."
    )
    next_cursor: str | None = Field(
        alias="nextCursor",
        description="Opaque cursor for the next page of communities, or null when this lane has no more. Pass it back as cursor to continue.",
    )


class TwitterSearchCommunitiesCommunitie(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    id: str = Field(
        description="Community identifier. Populated whenever the provider has data for the entity."
    )
    member_count: int = Field(
        alias="memberCount", description="Number of members in the community."
    )
    name: str = Field(
        description="Community name. Populated whenever the provider has data for the entity."
    )
    nsfw: bool = Field(
        description="Whether the community is flagged as not safe for work."
    )
    topic: str = Field(
        description="The community's primary topic label (may be empty)."
    )
    url: str = Field(
        description="Canonical URL of the community on X. Pass it to twitter.community or twitter.community_tweets. Populated whenever the provider has data for the entity."
    )


class TwitterSearchListsData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    items: list[TwitterSearchListsItem] = Field(
        description="Lists matching the keyword. Populated whenever the provider has data for the entity."
    )
    next_cursor: str | None = Field(
        default=None,
        alias="nextCursor",
        description="Opaque cursor for the next page, or null when there are no more. Pass it back as cursor to continue.",
    )


class TwitterSearchListsItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="When the list was created. UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds.",
    )
    description: str | None = Field(
        default=None, description="The list's description (may be empty)."
    )
    follower_count: int | None = Field(
        default=None,
        alias="followerCount",
        description="How many accounts follow the list.",
    )
    id: str = Field(
        description="Numeric X list id, as a string. The list lives at https://x.com/i/lists/<id>. Populated whenever the provider has data for the entity."
    )
    member_count: int | None = Field(
        default=None,
        alias="memberCount",
        description="How many accounts are members of the list.",
    )
    name: str = Field(
        description="The list's name. Populated whenever the provider has data for the entity."
    )
    owner_id: str | None = Field(
        default=None,
        alias="ownerId",
        description="Numeric X user id of the list's owner, as a string.",
    )
    owner_username: str | None = Field(
        default=None,
        alias="ownerUsername",
        description="Handle of the list's owner, without the @ prefix.",
    )
    private: bool | None = Field(
        default=None, description="Whether the list is private."
    )


class TwitterSearchUsersData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    next_cursor: str | None = Field(
        alias="nextCursor",
        description="Opaque cursor for the next page of accounts, or null when this lane has no more. Pass it back as cursor to continue.",
    )
    users: list[TwitterSearchUsersUser] = Field(
        description="Matching X (Twitter) accounts, normalized to a compact profile record. Populated whenever the provider has data for the entity."
    )


class TwitterSearchUsersUser(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    avatar_url: str = Field(
        alias="avatarUrl",
        description="URL of the account's profile image. Populated whenever the provider has data for the entity.",
    )
    bio: str = Field(
        description="The account's profile bio/description (may be empty)."
    )
    can_dm: bool | None = Field(
        default=None,
        alias="canDm",
        description="Whether the account accepts direct messages; null when the serving source does not return it. Name it in requireFields to be served by a source that does.",
    )
    cover_url: str | None = Field(
        default=None,
        alias="coverUrl",
        description="Profile banner image URL of the account.",
    )
    created_utc: float = Field(
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds.",
    )
    followers: int = Field(description="How many followers this account has.")
    following: int = Field(description="How many accounts this account follows.")
    id: str = Field(
        description="The account's numeric X user id. Populated whenever the provider has data for the entity."
    )
    listed_count: int | None = Field(
        default=None,
        alias="listedCount",
        description="Number of public lists the account appears on; null when the serving source does not return it. Name it in requireFields to be served by a source that does.",
    )
    location: str | None = Field(
        description="The account's self-reported location (may be empty); null when the serving source does not return locations. Name it in requireFields to be served by a source that does."
    )
    name: str = Field(
        description="The account's display name. Populated whenever the provider has data for the entity."
    )
    posts: int = Field(description="How many posts this account has published.")
    profile_url: str = Field(
        alias="profileUrl",
        description="Canonical URL of the account's X profile. Populated whenever the provider has data for the entity.",
    )
    username: str = Field(
        description="The account's @ handle, without the @ prefix. Populated whenever the provider has data for the entity."
    )
    verified: bool = Field(
        description="Whether the account carries the blue verification check."
    )


class TwitterSimilarAccountsData(BaseModel):
    items: list[TwitterSimilarAccountsItem] = Field(
        description="Accounts X recommends as similar, in X's order. Empty when X lists none."
    )


class TwitterSimilarAccountsItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    avatar_url: str | None = Field(
        default=None,
        alias="avatarUrl",
        description="URL of the account's profile image.",
    )
    bio: str | None = Field(default=None, description="The account's profile bio.")
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time) the account was created. Multiply by 1000 for a JS Date in milliseconds.",
    )
    followers: int | None = Field(
        default=None, description="How many followers this account has."
    )
    following: int | None = Field(
        default=None, description="How many accounts this account follows."
    )
    id: str | None = Field(
        default=None, description="Numeric X user id of the account, as a string."
    )
    location: str | None = Field(
        default=None, description="The account's self-reported location (may be empty)."
    )
    name: str = Field(
        description="The account's display name. Populated whenever the provider has data for the entity."
    )
    username: str = Field(
        description="The account's @ handle, without the @ prefix. Populated whenever the provider has data for the entity."
    )
    verified: bool | None = Field(
        default=None, description="Whether the account has a verified badge."
    )


class TwitterSpaceData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    admins: list[TwitterSpaceAdmin] | None = Field(
        default=None, description="Host and co-hosts of the Space."
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds.",
    )
    ended_utc: float | None = Field(
        default=None,
        alias="endedUtc",
        description="UTC epoch timestamp in seconds (Unix time) the Space ended, or null while it runs. Multiply by 1000 for a JS Date in milliseconds.",
    )
    host_handle: str | None = Field(
        default=None,
        alias="hostHandle",
        description="Handle of the host, without the @. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    host_id: str | None = Field(
        default=None, alias="hostId", description="Numeric X user id of the host."
    )
    host_name: str | None = Field(
        default=None,
        alias="hostName",
        description="Display name of the host. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    id: str = Field(
        description="Space id. Populated whenever the provider has data for the entity."
    )
    live_listener_count: int | None = Field(
        default=None,
        alias="liveListenerCount",
        description="Total listeners who joined while the Space was live.",
    )
    replay_available: bool | None = Field(
        default=None,
        alias="replayAvailable",
        description="Whether the host kept a replay of the Space.",
    )
    replay_view_count: int | None = Field(
        default=None,
        alias="replayViewCount",
        description="Number of times the replay was played.",
    )
    scheduled_start_utc: float | None = Field(
        default=None,
        alias="scheduledStartUtc",
        description="UTC epoch timestamp in seconds (Unix time) the Space was scheduled to start, or null when it was not scheduled. Multiply by 1000 for a JS Date in milliseconds.",
    )
    speakers: list[TwitterSpaceSpeaker] | None = Field(
        default=None, description="Accounts on stage as speakers (not the hosts)."
    )
    started_utc: float | None = Field(
        default=None,
        alias="startedUtc",
        description="UTC epoch timestamp in seconds (Unix time) the Space started, or null before it starts. Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    state: str = Field(
        description='Space state as X reports it, e.g. "Running", "Ended" or "NotStarted". Populated whenever the provider has data for the entity.'
    )
    stream_url: str | None = Field(
        default=None,
        alias="streamUrl",
        description="The live HLS playlist (.m3u8) URL of the Space's audio while the Space is live, else null. Null also when the serving source does not report it; name streamUrl in requireFields to be served by a source that does.",
    )
    title: str | None = Field(
        default=None,
        description="Space title; empty or null when the host set none. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    url: str = Field(
        description="Canonical x.com URL of the Space. Populated whenever the provider has data for the entity."
    )


class TwitterSpaceAdmin(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    avatar_url: str | None = Field(
        default=None, alias="avatarUrl", description="Profile image URL."
    )
    id: str | None = Field(default=None, description="Numeric X user id.")
    name: str | None = Field(default=None, description="Display name.")
    username: str = Field(description="Handle, without the @.")


class TwitterSpaceSpeaker(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    avatar_url: str | None = Field(
        default=None, alias="avatarUrl", description="Profile image URL."
    )
    id: str | None = Field(default=None, description="Numeric X user id.")
    name: str | None = Field(default=None, description="Display name.")
    username: str = Field(description="Handle, without the @.")


class TwitterThreadData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    author: TwitterThreadAuthor
    complete: bool = Field(
        description="Whether the provider reached the end of the self-thread without hitting its internal cap."
    )
    conversation_id: str = Field(
        alias="conversationId",
        description="Conversation ID shared by the self-thread tweets. Populated whenever the provider has data for the entity.",
    )
    thread_length: int = Field(
        alias="threadLength",
        description="Number of tweets returned in the self-thread.",
    )
    tweets: list[TwitterThreadTweet] = Field(
        description="Ordered self-thread tweets. Replies from other users are excluded. Populated whenever the provider has data for the entity."
    )


class TwitterThreadAuthor(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    avatar_url: str | None = Field(
        default=None, alias="avatarUrl", description="Avatar image URL of the author."
    )
    bio: str | None = Field(
        default=None, description="Bio text on the author's profile."
    )
    blue_verified: bool | None = Field(
        default=None,
        alias="blueVerified",
        description="Whether the author carries an X blue verification badge.",
    )
    cover_url: str | None = Field(
        default=None,
        alias="coverUrl",
        description="Profile banner image URL of the author.",
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time) the author's account was created. Multiply by 1000 for a JS Date in milliseconds.",
    )
    followers: int | None = Field(
        default=None, description="Follower count of the author."
    )
    following: int | None = Field(
        default=None, description="Number of accounts the author follows."
    )
    handle: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    id: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    location: str | None = Field(
        default=None, description="Location text on the author's profile."
    )
    name: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    url: str | None = Field(
        default=None, description="Canonical X profile URL of the thread's author."
    )
    verified: bool | None = Field(
        default=None,
        description="Whether the author carries a legacy X verification badge.",
    )


class TwitterThreadTweet(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author_handle: str = Field(
        alias="authorHandle",
        description="Populated whenever the provider has data for the entity.",
    )
    author_id: str = Field(
        alias="authorId",
        description="Populated whenever the provider has data for the entity.",
    )
    author_name: str = Field(
        alias="authorName",
        description="Populated whenever the provider has data for the entity.",
    )
    bookmark_count: int | None = Field(
        default=None, alias="bookmarkCount", description="Bookmark count of the post."
    )
    conversation_id: str = Field(alias="conversationId")
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds.",
    )
    id: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    in_reply_to_id: str | None = Field(alias="inReplyToId")
    is_reply: bool | None = Field(
        default=None,
        alias="isReply",
        description="Whether the post is a reply to another post.",
    )
    lang: str | None = Field(
        default=None, description="Two-letter language code X detected for the post."
    )
    like_count: int | None = Field(
        default=None, alias="likeCount", description="Like count of the post."
    )
    media: list[TwitterThreadMedia] | None = Field(
        default=None,
        description="Photo, video, and GIF attachments on the post. Empty when the post has none. An attachment the serving source returns with no image or video address is left out.",
    )
    quote_count: int | None = Field(
        default=None, alias="quoteCount", description="Quote count of the post."
    )
    reply_count: int | None = Field(
        default=None, alias="replyCount", description="Reply count of the post."
    )
    repost_count: int | None = Field(
        default=None, alias="repostCount", description="Repost count of the post."
    )
    source: str | None = Field(
        default=None,
        description='Client the post was sent from, e.g. "Twitter Web App".',
    )
    text: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    url: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    view_count: int | None = Field(
        default=None, alias="viewCount", description="View count of the post."
    )


class TwitterThreadMedia(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    height: int | None = Field(
        default=None,
        description="Pixel height of the media item, when the lane reports it.",
    )
    type_: str = Field(alias="type", description="One of photo, video, or gif.")
    url: str = Field(
        description="Image URL. For a video or GIF this is the poster/thumbnail frame. X media URLs on pbs.twimg.com are publicly fetchable without authentication; append ?name=orig for the full-resolution original."
    )
    video_url: str | None = Field(
        default=None,
        alias="videoUrl",
        description="Playable video file URL. Present only for video and gif items.",
    )
    width: int | None = Field(
        default=None,
        description="Pixel width of the media item, when the lane reports it.",
    )


class TwitterTrendLocationsData(BaseModel):
    locations: list[TwitterTrendLocationsLocation] = Field(
        description="Every place X publishes trends for, worldwide first. Populated whenever the provider has data for the entity."
    )


class TwitterTrendLocationsLocation(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    country: str | None = Field(
        default=None,
        description="Country name; empty or null for worldwide. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    country_code: str | None = Field(
        default=None,
        alias="countryCode",
        description="ISO 3166-1 alpha-2 country code; null for worldwide. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    id: str = Field(
        description="Location id (Yahoo WOEID) X files this location under. Populated whenever the provider has data for the entity."
    )
    name: str = Field(
        description="Location name; pass it to twitter.trends as its location. Populated whenever the provider has data for the entity."
    )
    parent_id: str | None = Field(
        default=None,
        alias="parentId",
        description="Location id of the enclosing location (a town's country).",
    )
    place_type: str | None = Field(
        default=None,
        alias="placeType",
        description='Kind of location, e.g. "Supername" (worldwide), "Country" or "Town". Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.',
    )


class TwitterTrendsData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    as_of_utc: float = Field(
        alias="asOfUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity.",
    )
    items: list[TwitterTrendsItem] = Field(
        description="Current trends in X's own ranking order. Distinct ranks may carry the same trend name. Populated whenever the provider has data for the entity."
    )
    location: str = Field(
        description="Resolved X trend-location name. Populated whenever the provider has data for the entity."
    )
    location_id: str = Field(
        alias="locationId",
        description="Resolved Yahoo WOEID used by X, exposed as a stable location identifier. Populated whenever the provider has data for the entity.",
    )


class TwitterTrendsItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    is_hashtag: bool | None = Field(
        default=None,
        alias="isHashtag",
        description="Whether the trend text is a hashtag.",
    )
    name: str = Field(
        description="Trend text displayed by X. Populated whenever the provider has data for the entity."
    )
    promoted: bool | None = Field(
        default=None, description="Whether X marks the trend as promoted."
    )
    query: str = Field(
        description="Search query corresponding to the trend. Populated whenever the provider has data for the entity."
    )
    rank: int = Field(
        description="One-based position in X's trend ranking. Populated whenever the provider has data for the entity. Minimum: 1."
    )
    url: str | None = Field(default=None, description="X search URL for the trend.")


class TwitterTweetData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author_followers: int | None = Field(
        default=None,
        alias="authorFollowers",
        description="Follower count of the account that posted, or null when the serving source does not report it.",
    )
    author_handle: str | None = Field(
        default=None,
        alias="authorHandle",
        description="Handle of the account that posted.",
    )
    author_id: str = Field(
        alias="authorId",
        description="Populated whenever the provider has data for the entity.",
    )
    author_image: str | None = Field(
        default=None,
        alias="authorImage",
        description="Avatar image URL of the account that posted.",
    )
    author_name: str | None = Field(
        default=None,
        alias="authorName",
        description="Display name of the account that posted.",
    )
    author_verification_type: str | None = Field(
        default=None,
        alias="authorVerificationType",
        description="Organization verification X shows on the posting account, Business or Government, or null when the account has none or the serving source does not report it.",
    )
    author_verified: bool | None = Field(
        default=None,
        alias="authorVerified",
        description="Whether the posting account carries an X blue verification badge.",
    )
    bookmarks: int
    conversation_id: str | None = Field(
        default=None,
        alias="conversationId",
        description="Id of the conversation the post belongs to, as a string: on a reply, the id of the post the conversation started with. Null when the serving source does not report it.",
    )
    created_utc: float = Field(
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity.",
    )
    id: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    in_reply_to_id: str | None = Field(
        default=None,
        alias="inReplyToId",
        description="Id of the post this post directly replies to, as a string, or null when the post is not a reply.",
    )
    in_reply_to_user_id: str | None = Field(
        default=None,
        alias="inReplyToUserId",
        description="Numeric X user id of the account this post directly replies to, as a string, or null when the post is not a reply or the serving source does not report it.",
    )
    in_reply_to_username: str | None = Field(
        default=None,
        alias="inReplyToUsername",
        description="Username of the account this post directly replies to, without the @, or null when the post is not a reply or the serving source does not report it.",
    )
    lang: str | None = Field(
        default=None, description="Two-letter language code X detected for the post."
    )
    likes: int
    media: list[TwitterTweetMedia] | None = Field(
        default=None,
        description="Photo, video, and GIF attachments on the post. Empty when the post has none. An attachment the serving source returns with no image or video address is left out.",
    )
    quoted_post: TwitterTweetQuotedPost | None = Field(
        default=None,
        alias="quotedPost",
        description="The post this post quotes, with its id, url, text and author username, and, where the serving source reports them, its author's display name, creation time, engagement counts and media. Null when the post quotes nothing, when it is a retweet (the retweeted post's own quote is not repeated here), or when the serving source does not report the quoted post. Some sources report only its id and url, without its text or author; name quotedPost in requireFields to be served only by a source that reports all four.",
    )
    quotes: int
    replies: int
    retweeted_post: TwitterTweetRetweetedPost | None = Field(
        default=None,
        alias="retweetedPost",
        description="The post this post retweets, with its id, url, text and author username, and, where the serving source reports them, its author's display name, creation time, engagement counts and media. Null when the post is not a retweet or the serving source does not report the retweeted post. Some sources report only its id and url, without its text or author; name retweetedPost in requireFields to be served only by a source that reports all four. The post's own text is unchanged: on a retweet some sources give it as \"RT @user: ...\".",
    )
    retweets: int
    text: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    views: int | None = Field(
        description="View count, or null when X does not report one for this tweet. Distinct from 0, which means the tweet has no views."
    )


class TwitterTweetMedia(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    duration_ms: int | None = Field(
        default=None,
        alias="durationMs",
        description="Length of a video in milliseconds. Absent on photos and GIFs, and when the serving source does not report it.",
    )
    height: int | None = Field(
        default=None,
        description="Pixel height of the media item. Absent when the serving source does not report it.",
    )
    type_: str = Field(alias="type", description="One of photo, video, or gif.")
    url: str = Field(
        description="Image URL. For a video or GIF this is the poster/thumbnail frame. X media URLs on pbs.twimg.com are publicly fetchable without authentication; append ?name=orig for the full-resolution original."
    )
    video_url: str | None = Field(
        default=None,
        alias="videoUrl",
        description="Playable video file URL. Present only for video and gif items.",
    )
    width: int | None = Field(
        default=None,
        description="Pixel width of the media item. Absent when the serving source does not report it.",
    )


class TwitterTweetQuotedPost(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author_name: str | None = Field(
        default=None,
        alias="authorName",
        description="Display name of the account that posted the quoted post.",
    )
    author_username: str | None = Field(
        default=None,
        alias="authorUsername",
        description="Username of the account that posted the quoted post, without the @.",
    )
    bookmarks: int | None = Field(
        default=None, description="Number of bookmarks of the quoted post."
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds.",
    )
    id: str | None = Field(
        default=None, description="Id of the quoted post, as a string."
    )
    likes: int | None = Field(
        default=None, description="Number of likes on the quoted post."
    )
    media: list[TwitterTweetMedia2] | None = Field(
        default=None,
        description="Photo, video, and GIF attachments on the quoted post. Empty when it has none.",
    )
    quotes: int | None = Field(
        default=None, description="Number of quote posts of the quoted post."
    )
    replies: int | None = Field(
        default=None, description="Number of replies to the quoted post."
    )
    retweets: int | None = Field(
        default=None, description="Number of reposts of the quoted post."
    )
    text: str | None = Field(default=None, description="Text of the quoted post.")
    url: str | None = Field(default=None, description="Link to the quoted post on X.")
    views: int | None = Field(
        default=None, description="Number of views of the quoted post."
    )


class TwitterTweetMedia2(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    height: int | None = Field(
        default=None,
        description="Pixel height of the media item, when the source reports it.",
    )
    type_: str = Field(alias="type", description="One of photo, video, or gif.")
    url: str = Field(
        description="Image URL. For a video or GIF this is the poster/thumbnail frame."
    )
    video_url: str | None = Field(
        default=None,
        alias="videoUrl",
        description="Playable video file URL. Present only for video and gif items.",
    )
    width: int | None = Field(
        default=None,
        description="Pixel width of the media item, when the source reports it.",
    )


class TwitterTweetRetweetedPost(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author_name: str | None = Field(
        default=None,
        alias="authorName",
        description="Display name of the account that posted the retweeted post.",
    )
    author_username: str | None = Field(
        default=None,
        alias="authorUsername",
        description="Username of the account that posted the retweeted post, without the @.",
    )
    bookmarks: int | None = Field(
        default=None, description="Number of bookmarks of the retweeted post."
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds.",
    )
    id: str | None = Field(
        default=None, description="Id of the retweeted post, as a string."
    )
    likes: int | None = Field(
        default=None, description="Number of likes on the retweeted post."
    )
    media: list[TwitterTweetMedia2] | None = Field(
        default=None,
        description="Photo, video, and GIF attachments on the retweeted post. Empty when it has none.",
    )
    quotes: int | None = Field(
        default=None, description="Number of quote posts of the retweeted post."
    )
    replies: int | None = Field(
        default=None, description="Number of replies to the retweeted post."
    )
    retweets: int | None = Field(
        default=None, description="Number of reposts of the retweeted post."
    )
    text: str | None = Field(default=None, description="Text of the retweeted post.")
    url: str | None = Field(
        default=None, description="Link to the retweeted post on X."
    )
    views: int | None = Field(
        default=None, description="Number of views of the retweeted post."
    )


class TwitterTweetTranscriptData(BaseModel):
    model_config = ConfigDict(extra="allow")

    transcript: str


class TwitterUserArticlesData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    next_cursor: str | None = Field(
        alias="nextCursor",
        description="Opaque cursor for the next page, or null when there are no more. Pass it back as cursor to continue.",
    )
    tweets: list[TwitterUserArticlesTweet] = Field(
        description="Articles the account published, newest first, each as the post that published it with the article's title and preview. Populated whenever the provider has data for the entity."
    )


class TwitterUserArticlesTweet(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    article_id: str | None = Field(
        default=None,
        alias="articleId",
        description="Id of the X Article, as a string. The article reads at https://x.com/i/article/<articleId>. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    author_handle: str | None = Field(
        default=None,
        alias="authorHandle",
        description="Handle of the account that posted, or null when the serving source does not report it.",
    )
    author_id: str | None = Field(
        default=None,
        alias="authorId",
        description="Numeric X user id of the account that posted, as a string, or null when the serving source does not report it.",
    )
    author_image: str | None = Field(
        default=None,
        alias="authorImage",
        description="Avatar image URL of the account that posted, or null when the serving source does not report it.",
    )
    author_name: str | None = Field(
        default=None,
        alias="authorName",
        description="Display name of the account that posted, or null when the serving source does not report it.",
    )
    bookmarks: int | None = Field(
        default=None,
        description="Number of bookmarks, or null when the serving source does not report it.",
    )
    conversation_id: str | None = Field(
        default=None,
        alias="conversationId",
        description="Id of the conversation the post belongs to, as a string, or null when the serving source does not report it.",
    )
    created_utc: float = Field(
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity.",
    )
    id: str = Field(
        description="The post's numeric tweet ID, represented as a string. Populated whenever the provider has data for the entity."
    )
    is_pinned: bool | None = Field(
        default=None,
        alias="isPinned",
        description="Whether X marks the post as pinned on the profile, or null when the serving source does not publish it.",
    )
    is_reply: bool | None = Field(
        default=None,
        alias="isReply",
        description="Whether X marks the record as a reply. Certified Posts-tab captures use this for self-thread continuations, or null when the serving source does not report it.",
    )
    lang: str | None = Field(
        default=None,
        description="Language code reported for the post, when available, or null when the serving source does not report it.",
    )
    likes: int | None = Field(
        default=None,
        description="Number of likes, or null when the serving source does not report it.",
    )
    media: list[TwitterUserArticlesMedia] | None = Field(
        default=None,
        description="Photo, video, and GIF attachments on the post. Empty when the post has none.",
    )
    preview_text: str | None = Field(
        default=None,
        alias="previewText",
        description="The opening text of the article as X previews it, or null when the serving source does not report it.",
    )
    quotes: int | None = Field(
        default=None,
        description="Number of quote posts, or null when the serving source does not report it.",
    )
    replies: int | None = Field(
        default=None,
        description="Number of replies, or null when the serving source does not report it.",
    )
    retweets: int | None = Field(
        default=None,
        description="Number of reposts or retweets, or null when the serving source does not report it.",
    )
    source: str | None = Field(
        default=None,
        description='Client the post was sent from, e.g. "Twitter Web App", or null when the serving source does not report it.',
    )
    text: str = Field(
        description="The post text. Empty for media-only posts. Populated whenever the provider has data for the entity."
    )
    title: str | None = Field(
        default=None,
        description="The article's title, or null when the serving source does not report it. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    url: str = Field(
        description="Canonical x.com URL of the post. Populated whenever the provider has data for the entity."
    )
    views: int | None = Field(
        default=None,
        description="Number of views, or null when the serving source does not report it.",
    )


class TwitterUserArticlesMedia(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    height: int | None = Field(
        default=None,
        description="Pixel height of the media item, when the source reports it.",
    )
    type_: str = Field(alias="type", description="One of photo, video, or gif.")
    url: str = Field(
        description="Image URL. For a video or GIF this is the poster frame when the serving source gives one, otherwise the video file. X media URLs on pbs.twimg.com are publicly fetchable without authentication."
    )
    video_url: str | None = Field(
        default=None,
        alias="videoUrl",
        description="Playable video file URL. Present only for video and gif items.",
    )
    width: int | None = Field(
        default=None,
        description="Pixel width of the media item, when the source reports it.",
    )


class TwitterUserListsData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    items: list[TwitterUserListsItem] = Field(
        description="The account's lists. Populated whenever the provider has data for the entity."
    )
    next_cursor: str | None = Field(
        default=None,
        alias="nextCursor",
        description="Opaque cursor for the next page, or null when there are no more. Pass it back as cursor to continue.",
    )


class TwitterUserListsItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="When the list was created. UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds.",
    )
    description: str | None = Field(
        default=None, description="The list's description (may be empty)."
    )
    follower_count: int | None = Field(
        default=None,
        alias="followerCount",
        description="How many accounts follow the list.",
    )
    id: str = Field(
        description="Numeric X list id, as a string. The list lives at https://x.com/i/lists/<id>. Populated whenever the provider has data for the entity."
    )
    member_count: int | None = Field(
        default=None,
        alias="memberCount",
        description="How many accounts are members of the list.",
    )
    name: str = Field(
        description="The list's name. Populated whenever the provider has data for the entity."
    )
    owner_id: str | None = Field(
        default=None,
        alias="ownerId",
        description="Numeric X user id of the list's owner, as a string.",
    )
    owner_username: str | None = Field(
        default=None,
        alias="ownerUsername",
        description="Handle of the list's owner, without the @ prefix.",
    )
    private: bool | None = Field(
        default=None, description="Whether the list is private."
    )


class TwitterUserMediaData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    next_cursor: str | None = Field(
        alias="nextCursor",
        description="Opaque cursor for the next page, or null when there are no more. Pass it back as cursor to continue.",
    )
    tweets: list[TwitterUserMediaTweet] = Field(
        description="Posts from the account's Media tab, newest first, each with its photo, video, or GIF attachments in media. Populated whenever the provider has data for the entity."
    )


class TwitterUserMediaTweet(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author_handle: str | None = Field(
        default=None,
        alias="authorHandle",
        description="Handle of the account that posted, or null when the serving source does not report it.",
    )
    author_id: str | None = Field(
        default=None,
        alias="authorId",
        description="Numeric X user id of the account that posted, as a string, or null when the serving source does not report it.",
    )
    author_image: str | None = Field(
        default=None,
        alias="authorImage",
        description="Avatar image URL of the account that posted, or null when the serving source does not report it.",
    )
    author_name: str | None = Field(
        default=None,
        alias="authorName",
        description="Display name of the account that posted, or null when the serving source does not report it.",
    )
    bookmarks: int | None = Field(
        default=None,
        description="Number of bookmarks, or null when the serving source does not report it.",
    )
    conversation_id: str | None = Field(
        default=None,
        alias="conversationId",
        description="Id of the conversation the post belongs to, as a string, or null when the serving source does not report it.",
    )
    created_utc: float = Field(
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity.",
    )
    id: str = Field(
        description="The post's numeric tweet ID, represented as a string. Populated whenever the provider has data for the entity."
    )
    is_pinned: bool | None = Field(
        default=None,
        alias="isPinned",
        description="Whether X marks the post as pinned on the profile, or null when the serving source does not publish it.",
    )
    is_reply: bool | None = Field(
        default=None,
        alias="isReply",
        description="Whether X marks the record as a reply. Certified Posts-tab captures use this for self-thread continuations, or null when the serving source does not report it.",
    )
    lang: str | None = Field(
        default=None,
        description="Language code reported for the post, when available, or null when the serving source does not report it.",
    )
    likes: int | None = Field(
        default=None,
        description="Number of likes, or null when the serving source does not report it.",
    )
    media: list[TwitterUserMediaMedia] | None = Field(
        default=None,
        description="Photo, video, and GIF attachments on the post. Empty when the post has none. An attachment the serving source returns with no image or video address is left out.",
    )
    quotes: int | None = Field(
        default=None,
        description="Number of quote posts, or null when the serving source does not report it.",
    )
    replies: int | None = Field(
        default=None,
        description="Number of replies, or null when the serving source does not report it.",
    )
    retweets: int | None = Field(
        default=None,
        description="Number of reposts or retweets, or null when the serving source does not report it.",
    )
    source: str | None = Field(
        default=None,
        description='Client the post was sent from, e.g. "Twitter Web App", or null when the serving source does not report it.',
    )
    text: str = Field(
        description="The post text. Empty for media-only posts. Populated whenever the provider has data for the entity."
    )
    url: str = Field(
        description="Canonical x.com URL of the post. Populated whenever the provider has data for the entity."
    )
    views: int | None = Field(
        default=None,
        description="Number of views, or null when the serving source does not report it.",
    )


class TwitterUserMediaMedia(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    height: int | None = Field(
        default=None,
        description="Pixel height of the media item, when the source reports it.",
    )
    type_: str = Field(alias="type", description="One of photo, video, or gif.")
    url: str = Field(
        description="Image URL. For a video or GIF this is the poster frame when the serving source gives one, otherwise the video file. X media URLs on pbs.twimg.com are publicly fetchable without authentication."
    )
    video_url: str | None = Field(
        default=None,
        alias="videoUrl",
        description="Playable video file URL. Present only for video and gif items.",
    )
    width: int | None = Field(
        default=None,
        description="Pixel width of the media item, when the source reports it.",
    )


class TwitterUserPostsData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    next_cursor: str | None = Field(
        alias="nextCursor",
        description="Opaque cursor for the next native Posts-tab page, or null when no more pages are available.",
    )
    tweets: list[TwitterUserPostsTweet] = Field(
        description="Posts in profile order. A pinned post may appear before otherwise reverse-chronological results. Populated whenever the provider has data for the entity."
    )


class TwitterUserPostsTweet(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author_handle: str | None = Field(
        default=None,
        alias="authorHandle",
        description="Handle of the account that posted.",
    )
    author_id: str | None = Field(
        default=None,
        alias="authorId",
        description="Numeric X user id of the account that posted, as a string.",
    )
    author_image: str | None = Field(
        default=None,
        alias="authorImage",
        description="Avatar image URL of the account that posted.",
    )
    author_name: str | None = Field(
        default=None,
        alias="authorName",
        description="Display name of the account that posted.",
    )
    bookmarks: int = Field(description="Number of bookmarks.")
    conversation_id: str | None = Field(
        default=None,
        alias="conversationId",
        description="Id of the conversation the post belongs to, as a string.",
    )
    created_utc: float = Field(
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity.",
    )
    id: str = Field(
        description="The post's numeric tweet ID, represented as a string. Populated whenever the provider has data for the entity."
    )
    in_reply_to_id: str | None = Field(
        default=None,
        alias="inReplyToId",
        description="Id of the post this post directly replies to, as a string, or null when the post is not a reply or the serving source does not report it.",
    )
    in_reply_to_user_id: str | None = Field(
        default=None,
        alias="inReplyToUserId",
        description="Numeric X user id of the account this post directly replies to, as a string, or null when the post is not a reply or the serving source does not report it.",
    )
    in_reply_to_username: str | None = Field(
        default=None,
        alias="inReplyToUsername",
        description="Username of the account this post directly replies to, without the @, or null when the post is not a reply or the serving source does not report it.",
    )
    is_pinned: bool | None = Field(
        alias="isPinned",
        description="Whether X marks the post as pinned on the profile, or null when the serving source does not publish it.",
    )
    is_reply: bool | None = Field(
        default=None,
        alias="isReply",
        description="Whether X marks the record as a reply. Certified Posts-tab captures use this for self-thread continuations.",
    )
    lang: str | None = Field(
        default=None, description="Language code reported for the post, when available."
    )
    likes: int = Field(description="Number of likes.")
    media: list[TwitterUserPostsMedia] | None = Field(
        default=None,
        description="Photo, video, and GIF attachments on the post. Empty when the post has none. An attachment the serving source returns with no image or video address is left out.",
    )
    quoted_post: TwitterUserPostsQuotedPost | None = Field(
        default=None,
        alias="quotedPost",
        description="The post this post quotes, with its id, url, text and author username, and, where the serving source reports them, its author's display name, creation time, engagement counts and media. Null when the post quotes nothing, when it is a retweet (the retweeted post's own quote is not repeated here), or when the serving source does not report the quoted post. Some sources report only its id and url, without its text or author; name quotedPost in requireFields to be served only by a source that reports all four.",
    )
    quotes: int | None = Field(default=None, description="Number of quote posts.")
    replies: int = Field(description="Number of replies.")
    retweeted_post: TwitterUserPostsRetweetedPost | None = Field(
        default=None,
        alias="retweetedPost",
        description="The post this post retweets, with its id, url, text and author username, and, where the serving source reports them, its author's display name, creation time, engagement counts and media. Null when the post is not a retweet or the serving source does not report the retweeted post. Some sources report only its id and url, without its text or author; name retweetedPost in requireFields to be served only by a source that reports all four. The post's own text is unchanged: on a retweet some sources give it as \"RT @user: ...\".",
    )
    retweets: int = Field(description="Number of reposts or retweets.")
    source: str | None = Field(
        default=None,
        description='Client the post was sent from, e.g. "Twitter Web App".',
    )
    text: str = Field(
        description="The post text. Empty for media-only posts. Populated whenever the provider has data for the entity."
    )
    url: str = Field(
        description="Canonical x.com URL of the post. Populated whenever the provider has data for the entity."
    )
    views: int = Field(description="Number of views.")


class TwitterUserPostsMedia(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    height: int | None = None
    type_: str = Field(alias="type", description="One of photo, video, or gif.")
    url: str = Field(
        description="Image URL. For a video or GIF this is the poster/thumbnail frame. X media URLs on pbs.twimg.com are publicly fetchable without authentication; append ?name=orig for the full-resolution original."
    )
    video_url: str | None = Field(
        default=None,
        alias="videoUrl",
        description="Playable video file URL. Present only for video and gif items.",
    )
    width: int | None = None


class TwitterUserPostsQuotedPost(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author_name: str | None = Field(
        default=None,
        alias="authorName",
        description="Display name of the account that posted the quoted post.",
    )
    author_username: str | None = Field(
        default=None,
        alias="authorUsername",
        description="Username of the account that posted the quoted post, without the @.",
    )
    bookmarks: int | None = Field(
        default=None, description="Number of bookmarks of the quoted post."
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds.",
    )
    id: str | None = Field(
        default=None, description="Id of the quoted post, as a string."
    )
    likes: int | None = Field(
        default=None, description="Number of likes on the quoted post."
    )
    media: list[TwitterUserPostsMedia] | None = Field(
        default=None,
        description="Photo, video, and GIF attachments on the quoted post. Empty when it has none.",
    )
    quotes: int | None = Field(
        default=None, description="Number of quote posts of the quoted post."
    )
    replies: int | None = Field(
        default=None, description="Number of replies to the quoted post."
    )
    retweets: int | None = Field(
        default=None, description="Number of reposts of the quoted post."
    )
    text: str | None = Field(default=None, description="Text of the quoted post.")
    url: str | None = Field(default=None, description="Link to the quoted post on X.")
    views: int | None = Field(
        default=None, description="Number of views of the quoted post."
    )


class TwitterUserPostsRetweetedPost(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author_name: str | None = Field(
        default=None,
        alias="authorName",
        description="Display name of the account that posted the retweeted post.",
    )
    author_username: str | None = Field(
        default=None,
        alias="authorUsername",
        description="Username of the account that posted the retweeted post, without the @.",
    )
    bookmarks: int | None = Field(
        default=None, description="Number of bookmarks of the retweeted post."
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds.",
    )
    id: str | None = Field(
        default=None, description="Id of the retweeted post, as a string."
    )
    likes: int | None = Field(
        default=None, description="Number of likes on the retweeted post."
    )
    media: list[TwitterUserPostsMedia] | None = Field(
        default=None,
        description="Photo, video, and GIF attachments on the retweeted post. Empty when it has none.",
    )
    quotes: int | None = Field(
        default=None, description="Number of quote posts of the retweeted post."
    )
    replies: int | None = Field(
        default=None, description="Number of replies to the retweeted post."
    )
    retweets: int | None = Field(
        default=None, description="Number of reposts of the retweeted post."
    )
    text: str | None = Field(default=None, description="Text of the retweeted post.")
    url: str | None = Field(
        default=None, description="Link to the retweeted post on X."
    )
    views: int | None = Field(
        default=None, description="Number of views of the retweeted post."
    )


class TwitterUserRepliesData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    next_cursor: str | None = Field(
        alias="nextCursor",
        description="Opaque cursor for the next page, or null when there are no more. Pass it back as cursor to continue.",
    )
    tweets: list[TwitterUserRepliesTweet] = Field(
        description="Replies the account wrote, newest first. Each is a reply by the account; a page can hold fewer posts than the source's page size when the source mixes in other posts, which are left out. Populated whenever the provider has data for the entity."
    )


class TwitterUserRepliesTweet(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author_handle: str | None = Field(
        default=None,
        alias="authorHandle",
        description="Handle of the account that posted, or null when the serving source does not report it.",
    )
    author_id: str | None = Field(
        default=None,
        alias="authorId",
        description="Numeric X user id of the account that posted, as a string, or null when the serving source does not report it.",
    )
    author_image: str | None = Field(
        default=None,
        alias="authorImage",
        description="Avatar image URL of the account that posted, or null when the serving source does not report it.",
    )
    author_name: str | None = Field(
        default=None,
        alias="authorName",
        description="Display name of the account that posted, or null when the serving source does not report it.",
    )
    bookmarks: int | None = Field(
        default=None,
        description="Number of bookmarks, or null when the serving source does not report it.",
    )
    conversation_id: str | None = Field(
        default=None,
        alias="conversationId",
        description="Id of the conversation the post belongs to, as a string, or null when the serving source does not report it.",
    )
    created_utc: float = Field(
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity.",
    )
    id: str = Field(
        description="The post's numeric tweet ID, represented as a string. Populated whenever the provider has data for the entity."
    )
    is_pinned: bool | None = Field(
        default=None,
        alias="isPinned",
        description="Whether X marks the post as pinned on the profile, or null when the serving source does not publish it.",
    )
    is_reply: bool | None = Field(
        default=None,
        alias="isReply",
        description="Whether X marks the record as a reply. Certified Posts-tab captures use this for self-thread continuations, or null when the serving source does not report it.",
    )
    lang: str | None = Field(
        default=None,
        description="Language code reported for the post, when available, or null when the serving source does not report it.",
    )
    likes: int | None = Field(
        default=None,
        description="Number of likes, or null when the serving source does not report it.",
    )
    media: list[TwitterUserRepliesMedia] | None = Field(
        default=None,
        description="Photo, video, and GIF attachments on the post. Empty when the post has none. An attachment the serving source returns with no image or video address is left out.",
    )
    quotes: int | None = Field(
        default=None,
        description="Number of quote posts, or null when the serving source does not report it.",
    )
    replies: int | None = Field(
        default=None,
        description="Number of replies, or null when the serving source does not report it.",
    )
    retweets: int | None = Field(
        default=None,
        description="Number of reposts or retweets, or null when the serving source does not report it.",
    )
    source: str | None = Field(
        default=None,
        description='Client the post was sent from, e.g. "Twitter Web App", or null when the serving source does not report it.',
    )
    text: str = Field(
        description="The post text. Empty for media-only posts. Populated whenever the provider has data for the entity."
    )
    url: str = Field(
        description="Canonical x.com URL of the post. Populated whenever the provider has data for the entity."
    )
    views: int | None = Field(
        default=None,
        description="Number of views, or null when the serving source does not report it.",
    )


class TwitterUserRepliesMedia(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    height: int | None = Field(
        default=None,
        description="Pixel height of the media item, when the source reports it.",
    )
    type_: str = Field(alias="type", description="One of photo, video, or gif.")
    url: str = Field(
        description="Image URL. For a video or GIF this is the poster frame when the serving source gives one, otherwise the video file. X media URLs on pbs.twimg.com are publicly fetchable without authentication."
    )
    video_url: str | None = Field(
        default=None,
        alias="videoUrl",
        description="Playable video file URL. Present only for video and gif items.",
    )
    width: int | None = Field(
        default=None,
        description="Pixel width of the media item, when the source reports it.",
    )


class TwitterUserRepostsData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    next_cursor: str | None = Field(
        alias="nextCursor",
        description="Opaque cursor for the next page, or null when there are no more. Pass it back as cursor to continue.",
    )
    tweets: list[TwitterUserRepostsTweet] = Field(
        description="Posts the account reposted, newest repost first. Each record is the original post; repostedUtc says when the account reposted it. Populated whenever the provider has data for the entity."
    )


class TwitterUserRepostsTweet(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author_handle: str | None = Field(
        default=None,
        alias="authorHandle",
        description="Handle of the account that posted, or null when the serving source does not report it.",
    )
    author_id: str | None = Field(
        default=None,
        alias="authorId",
        description="Numeric X user id of the account that posted, as a string, or null when the serving source does not report it.",
    )
    author_image: str | None = Field(
        default=None,
        alias="authorImage",
        description="Avatar image URL of the account that posted, or null when the serving source does not report it.",
    )
    author_name: str | None = Field(
        default=None,
        alias="authorName",
        description="Display name of the account that posted, or null when the serving source does not report it.",
    )
    bookmarks: int | None = Field(
        default=None,
        description="Number of bookmarks, or null when the serving source does not report it.",
    )
    conversation_id: str | None = Field(
        default=None,
        alias="conversationId",
        description="Id of the conversation the post belongs to, as a string, or null when the serving source does not report it.",
    )
    created_utc: float = Field(
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity.",
    )
    id: str = Field(
        description="The post's numeric tweet ID, represented as a string. Populated whenever the provider has data for the entity."
    )
    is_pinned: bool | None = Field(
        default=None,
        alias="isPinned",
        description="Whether X marks the post as pinned on the profile, or null when the serving source does not publish it.",
    )
    is_reply: bool | None = Field(
        default=None,
        alias="isReply",
        description="Whether X marks the record as a reply. Certified Posts-tab captures use this for self-thread continuations, or null when the serving source does not report it.",
    )
    lang: str | None = Field(
        default=None,
        description="Language code reported for the post, when available, or null when the serving source does not report it.",
    )
    likes: int | None = Field(
        default=None,
        description="Number of likes, or null when the serving source does not report it.",
    )
    media: list[TwitterUserRepostsMedia] | None = Field(
        default=None,
        description="Photo, video, and GIF attachments on the post. Empty when the post has none.",
    )
    quotes: int | None = Field(
        default=None,
        description="Number of quote posts, or null when the serving source does not report it.",
    )
    replies: int | None = Field(
        default=None,
        description="Number of replies, or null when the serving source does not report it.",
    )
    repost_id: str | None = Field(
        default=None,
        alias="repostId",
        description="Id of the repost itself, as a string, or null when the serving source does not report it.",
    )
    reposted_utc: float | None = Field(
        default=None,
        alias="repostedUtc",
        description="UTC epoch timestamp in seconds (Unix time) the account reposted the post. Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    retweets: int | None = Field(
        default=None,
        description="Number of reposts or retweets, or null when the serving source does not report it.",
    )
    source: str | None = Field(
        default=None,
        description='Client the post was sent from, e.g. "Twitter Web App", or null when the serving source does not report it.',
    )
    text: str = Field(
        description="The post text. Empty for media-only posts. Populated whenever the provider has data for the entity."
    )
    url: str = Field(
        description="Canonical x.com URL of the post. Populated whenever the provider has data for the entity."
    )
    views: int | None = Field(
        default=None,
        description="Number of views, or null when the serving source does not report it.",
    )


class TwitterUserRepostsMedia(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    height: int | None = Field(
        default=None,
        description="Pixel height of the media item, when the source reports it.",
    )
    type_: str = Field(alias="type", description="One of photo, video, or gif.")
    url: str = Field(
        description="Image URL. For a video or GIF this is the poster frame when the serving source gives one, otherwise the video file. X media URLs on pbs.twimg.com are publicly fetchable without authentication."
    )
    video_url: str | None = Field(
        default=None,
        alias="videoUrl",
        description="Playable video file URL. Present only for video and gif items.",
    )
    width: int | None = Field(
        default=None,
        description="Pixel width of the media item, when the source reports it.",
    )


class TwitterUserSubscriptionsData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    items: list[TwitterUserSubscriptionsItem] = Field(
        description="Creator accounts this account subscribes to. Empty when it subscribes to none."
    )
    next_cursor: str | None = Field(
        default=None,
        alias="nextCursor",
        description="Opaque cursor for the next page, or null when there are no more. Pass it back as cursor to continue.",
    )


class TwitterUserSubscriptionsItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    avatar_url: str | None = Field(
        default=None,
        alias="avatarUrl",
        description="URL of the account's profile image.",
    )
    bio: str | None = Field(default=None, description="The account's profile bio.")
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time) the account was created. Multiply by 1000 for a JS Date in milliseconds.",
    )
    followers: int | None = Field(
        default=None, description="How many followers this account has."
    )
    following: int | None = Field(
        default=None, description="How many accounts this account follows."
    )
    id: str | None = Field(
        default=None, description="Numeric X user id of the account, as a string."
    )
    location: str | None = Field(
        default=None, description="The account's self-reported location (may be empty)."
    )
    name: str = Field(
        description="The account's display name. Populated whenever the provider has data for the entity."
    )
    username: str = Field(
        description="The account's @ handle, without the @ prefix. Populated whenever the provider has data for the entity."
    )
    verified: bool | None = Field(
        default=None, description="Whether the account has a verified badge."
    )


class TwitterUserTweetsData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    next_cursor: str | None = Field(
        default=None,
        alias="nextCursor",
        description="Opaque cursor for the next page when the selected lane supports pagination, otherwise null.",
    )
    tweets: list[TwitterUserTweetsTweet] = Field(
        description="Populated whenever the provider has data for the entity."
    )


class TwitterUserTweetsTweet(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author_handle: str | None = Field(
        default=None,
        alias="authorHandle",
        description="Handle of the account that posted.",
    )
    author_id: str | None = Field(
        default=None,
        alias="authorId",
        description="Numeric X user id of the account that posted, as a string.",
    )
    author_image: str | None = Field(
        default=None,
        alias="authorImage",
        description="Avatar image URL of the account that posted.",
    )
    author_name: str | None = Field(
        default=None,
        alias="authorName",
        description="Display name of the account that posted.",
    )
    bookmarks: int
    conversation_id: str | None = Field(
        default=None,
        alias="conversationId",
        description="Id of the conversation the post belongs to, as a string: on a reply, the id of the post the conversation started with. Null when the serving source does not report it.",
    )
    created_utc: float = Field(
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity.",
    )
    id: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    in_reply_to_id: str | None = Field(
        default=None,
        alias="inReplyToId",
        description="Id of the post this post directly replies to, as a string, or null when the post is not a reply or the serving source does not report it.",
    )
    in_reply_to_user_id: str | None = Field(
        default=None,
        alias="inReplyToUserId",
        description="Numeric X user id of the account this post directly replies to, as a string, or null when the post is not a reply or the serving source does not report it.",
    )
    in_reply_to_username: str | None = Field(
        default=None,
        alias="inReplyToUsername",
        description="Username of the account this post directly replies to, without the @, or null when the post is not a reply or the serving source does not report it.",
    )
    is_pinned: bool | None = Field(
        alias="isPinned",
        description="Whether X marks the post as pinned on the profile, or null when the serving source does not publish it.",
    )
    is_reply: bool | None = Field(default=None, alias="isReply")
    lang: str | None = None
    likes: int
    media: list[TwitterUserTweetsMedia] | None = Field(
        default=None,
        description="Photo, video, and GIF attachments on the post. Empty when the post has none, and left out of the post when it has some but the serving source does not report them. An attachment the serving source returns with no image or video address is left out.",
    )
    quoted_post: TwitterUserTweetsQuotedPost | None = Field(
        default=None,
        alias="quotedPost",
        description="The post this post quotes, with its id, url, text and author username, and, where the serving source reports them, its author's display name, creation time, engagement counts and media. Null when the post quotes nothing, when it is a retweet (the retweeted post's own quote is not repeated here), or when the serving source does not report the quoted post. Some sources report only its id and url, without its text or author; name quotedPost in requireFields to be served only by a source that reports all four.",
    )
    quotes: int | None = None
    replies: int
    retweeted_post: TwitterUserTweetsRetweetedPost | None = Field(
        default=None,
        alias="retweetedPost",
        description="The post this post retweets, with its id, url, text and author username, and, where the serving source reports them, its author's display name, creation time, engagement counts and media. Null when the post is not a retweet or the serving source does not report the retweeted post. Some sources report only its id and url, without its text or author; name retweetedPost in requireFields to be served only by a source that reports all four. The post's own text is unchanged: on a retweet some sources give it as \"RT @user: ...\".",
    )
    retweets: int
    source: str | None = Field(
        default=None,
        description='Client the post was sent from, e.g. "Twitter Web App".',
    )
    text: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    url: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    views: int | None = Field(
        description="Number of views. Null when the serving source does not report it."
    )


class TwitterUserTweetsMedia(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    height: int | None = None
    type_: str = Field(alias="type", description="One of photo, video, or gif.")
    url: str = Field(
        description="Image URL. For a video or GIF this is the poster/thumbnail frame. X media URLs on pbs.twimg.com are publicly fetchable without authentication; append ?name=orig for the full-resolution original."
    )
    video_url: str | None = Field(
        default=None,
        alias="videoUrl",
        description="Playable video file URL. Present only for video and gif items.",
    )
    width: int | None = None


class TwitterUserTweetsQuotedPost(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author_name: str | None = Field(
        default=None,
        alias="authorName",
        description="Display name of the account that posted the quoted post.",
    )
    author_username: str | None = Field(
        default=None,
        alias="authorUsername",
        description="Username of the account that posted the quoted post, without the @.",
    )
    bookmarks: int | None = Field(
        default=None, description="Number of bookmarks of the quoted post."
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds.",
    )
    id: str | None = Field(
        default=None, description="Id of the quoted post, as a string."
    )
    likes: int | None = Field(
        default=None, description="Number of likes on the quoted post."
    )
    media: list[TwitterUserTweetsMedia] | None = Field(
        default=None,
        description="Photo, video, and GIF attachments on the quoted post. Empty when it has none.",
    )
    quotes: int | None = Field(
        default=None, description="Number of quote posts of the quoted post."
    )
    replies: int | None = Field(
        default=None, description="Number of replies to the quoted post."
    )
    retweets: int | None = Field(
        default=None, description="Number of reposts of the quoted post."
    )
    text: str | None = Field(default=None, description="Text of the quoted post.")
    url: str | None = Field(default=None, description="Link to the quoted post on X.")
    views: int | None = Field(
        default=None, description="Number of views of the quoted post."
    )


class TwitterUserTweetsRetweetedPost(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author_name: str | None = Field(
        default=None,
        alias="authorName",
        description="Display name of the account that posted the retweeted post.",
    )
    author_username: str | None = Field(
        default=None,
        alias="authorUsername",
        description="Username of the account that posted the retweeted post, without the @.",
    )
    bookmarks: int | None = Field(
        default=None, description="Number of bookmarks of the retweeted post."
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds.",
    )
    id: str | None = Field(
        default=None, description="Id of the retweeted post, as a string."
    )
    likes: int | None = Field(
        default=None, description="Number of likes on the retweeted post."
    )
    media: list[TwitterUserTweetsMedia] | None = Field(
        default=None,
        description="Photo, video, and GIF attachments on the retweeted post. Empty when it has none.",
    )
    quotes: int | None = Field(
        default=None, description="Number of quote posts of the retweeted post."
    )
    replies: int | None = Field(
        default=None, description="Number of replies to the retweeted post."
    )
    retweets: int | None = Field(
        default=None, description="Number of reposts of the retweeted post."
    )
    text: str | None = Field(default=None, description="Text of the retweeted post.")
    url: str | None = Field(
        default=None, description="Link to the retweeted post on X."
    )
    views: int | None = Field(
        default=None, description="Number of views of the retweeted post."
    )


class TwitterNamespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AnyAPI") -> None:
        self._client = client

    def account_status(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterAccountStatusInput],
    ) -> RunResult[TwitterAccountStatusData]:
        """X / Twitter Account Status

        Check whether an X (Twitter) username belongs to an active account, a
        suspended one, or none at all (never created, deactivated or renamed), and
        whether an active account is protected, by username.

        Example:
            res = client.twitter.account_status(username="nasa")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.account_status", dict(input), options
        )
        return parse_run_result(raw, TwitterAccountStatusData)

    def affiliates(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterAffiliatesInput],
    ) -> RunResult[TwitterAffiliatesData]:
        """X / Twitter Affiliates

        List the accounts affiliated with an organization's X (Twitter) account, as
        shown on its Affiliates tab, with each account's bio, follower counts and
        verification. Follow nextCursor for more.

        Example:
            res = client.twitter.affiliates(handle="X")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.affiliates", dict(input), options
        )
        return parse_run_result(raw, TwitterAffiliatesData)

    def iter_affiliates(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterAffiliatesInput],
    ) -> Paginator[TwitterAffiliatesItem, TwitterAffiliatesData]:
        """Iterate X / Twitter Affiliates results, following pagination cursors.

        Yields validated `TwitterAffiliatesItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "twitter.affiliates",
            dict(input),
            "items",
            item_model=TwitterAffiliatesItem,
            data_model=TwitterAffiliatesData,
            bare=False,
            options=options,
        )

    def article(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterArticleInput],
    ) -> RunResult[TwitterArticleData]:
        """X / Twitter Article

        Get a public X long-form article from its wrapper post URL, including its
        author, engagement, cover image, and structured content blocks.

        Example:
            res = client.twitter.article(url="https://x.com/Decentralisedco/status/1905545699552375179")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.article", dict(input), options
        )
        return parse_run_result(raw, TwitterArticleData)

    def community(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterCommunityInput],
    ) -> RunResult[TwitterCommunityData]:
        """Twitter Community

        Fetch a Twitter/X community's public details (name, description, member
        count, join policy) by URL.

        Example:
            res = client.twitter.community(url="https://x.com/i/communities/1926186499399139650")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.community", dict(input), options
        )
        return parse_run_result(raw, TwitterCommunityData)

    def community_media(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterCommunityMediaInput],
    ) -> RunResult[TwitterCommunityMediaData]:
        """X / Twitter Community Media

        Fetch the Media tab of a public X (Twitter) community by its URL, as X shows
        it: posts with photos, videos or GIFs, plus posts whose only media is a link
        preview card, which come back with an empty media list. Cursor pagination.

        Example:
            res = client.twitter.community_media(url="https://x.com/i/communities/1926186499399139650")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.community_media", dict(input), options
        )
        return parse_run_result(raw, TwitterCommunityMediaData)

    def iter_community_media(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterCommunityMediaInput],
    ) -> Paginator[TwitterCommunityMediaTweet, TwitterCommunityMediaData]:
        """Iterate X / Twitter Community Media results, following pagination cursors.

        Yields validated `TwitterCommunityMediaTweet` items from the `tweets` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "twitter.community_media",
            dict(input),
            "tweets",
            item_model=TwitterCommunityMediaTweet,
            data_model=TwitterCommunityMediaData,
            bare=False,
            options=options,
        )

    def community_members(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterCommunityMembersInput],
    ) -> RunResult[TwitterCommunityMembersData]:
        """X / Twitter Community Members

        Fetch the members of a public X (Twitter) community by its URL, with cursor
        pagination. Each call returns one full page of accounts; follow nextCursor
        for more.

        Example:
            res = client.twitter.community_members(url="https://x.com/i/communities/1926186499399139650")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.community_members", dict(input), options
        )
        return parse_run_result(raw, TwitterCommunityMembersData)

    def iter_community_members(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterCommunityMembersInput],
    ) -> Paginator[TwitterCommunityMembersItem, TwitterCommunityMembersData]:
        """Iterate X / Twitter Community Members results, following pagination cursors.

        Yields validated `TwitterCommunityMembersItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "twitter.community_members",
            dict(input),
            "items",
            item_model=TwitterCommunityMembersItem,
            data_model=TwitterCommunityMembersData,
            bare=False,
            options=options,
        )

    def community_moderators(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterCommunityModeratorsInput],
    ) -> RunResult[TwitterCommunityModeratorsData]:
        """X / Twitter Community Moderators

        Fetch the moderators of a public X (Twitter) community by its URL, with
        cursor pagination. Each call returns one full page of accounts; follow
        nextCursor for more.

        Example:
            res = client.twitter.community_moderators(url="https://x.com/i/communities/1926186499399139650")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.community_moderators", dict(input), options
        )
        return parse_run_result(raw, TwitterCommunityModeratorsData)

    def iter_community_moderators(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterCommunityModeratorsInput],
    ) -> Paginator[TwitterCommunityModeratorsItem, TwitterCommunityModeratorsData]:
        """Iterate X / Twitter Community Moderators results, following pagination cursors.

        Yields validated `TwitterCommunityModeratorsItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "twitter.community_moderators",
            dict(input),
            "items",
            item_model=TwitterCommunityModeratorsItem,
            data_model=TwitterCommunityModeratorsData,
            bare=False,
            options=options,
        )

    def community_notes(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterCommunityNotesInput],
    ) -> RunResult[TwitterCommunityNotesData]:
        """X / Twitter Community Note

        Read the community note X shows on any public X (Twitter) post, by post URL:
        whether the post carries a note, the note's text, and the full links the
        note cites.

        Example:
            res = client.twitter.community_notes(url="https://x.com/Polymarket/status/2127786720607265240")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.community_notes", dict(input), options
        )
        return parse_run_result(raw, TwitterCommunityNotesData)

    def community_tweets(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterCommunityTweetsInput],
    ) -> RunResult[TwitterCommunityTweetsData]:
        """Twitter Community Tweets

        List tweets posted in a Twitter/X community by URL: top tweets by default,
        or the newest with sort=latest.

        Example:
            res = client.twitter.community_tweets(url="https://x.com/i/communities/1926186499399139650")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.community_tweets", dict(input), options
        )
        return parse_run_result(raw, TwitterCommunityTweetsData)

    def follow_relationship(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterFollowRelationshipInput],
    ) -> RunResult[TwitterFollowRelationshipData]:
        """X / Twitter Follow Relationship

        Check whether one public X (Twitter) account follows another and whether the
        other follows it back, by the two usernames.

        Example:
            res = client.twitter.follow_relationship(sourceUsername="elonmusk", targetUsername="nasa")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.follow_relationship", dict(input), options
        )
        return parse_run_result(raw, TwitterFollowRelationshipData)

    def follower_ids(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterFollowerIdsInput],
    ) -> RunResult[TwitterFollowerIdsData]:
        """X / Twitter Follower IDs

        List the numeric X user ids of the accounts that follow a public X (Twitter)
        account, by username: ids only, up to 5,000 per call, with cursor
        pagination. For names and handles use twitter.followers.

        Example:
            res = client.twitter.follower_ids(username="nasa")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.follower_ids", dict(input), options
        )
        return parse_run_result(raw, TwitterFollowerIdsData)

    def iter_follower_ids(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterFollowerIdsInput],
    ) -> Paginator[str, TwitterFollowerIdsData]:
        """Iterate X / Twitter Follower IDs results, following pagination cursors.

        Yields validated `str` items from the `ids` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "twitter.follower_ids",
            dict(input),
            "ids",
            item_model=None,
            data_model=TwitterFollowerIdsData,
            bare=False,
            options=options,
        )

    def followers(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterFollowersInput],
    ) -> RunResult[TwitterFollowersData]:
        """X / Twitter Followers

        Fetch the follower list of any public X (Twitter) account by username with
        cursor pagination. Limit is a per-page maximum and a native page holds up to
        200 accounts; follow the response's nextCursor for more.

        Example:
            res = client.twitter.followers(limit=200, username="nasa")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.followers", dict(input), options
        )
        return parse_run_result(raw, TwitterFollowersData)

    def iter_followers(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterFollowersInput],
    ) -> Paginator[TwitterFollowersItem, TwitterFollowersData]:
        """Iterate X / Twitter Followers results, following pagination cursors.

        Yields validated `TwitterFollowersItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "twitter.followers",
            dict(input),
            "items",
            item_model=TwitterFollowersItem,
            data_model=TwitterFollowersData,
            bare=False,
            options=options,
        )

    def following(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterFollowingInput],
    ) -> RunResult[TwitterFollowingData]:
        """X / Twitter Following

        List the accounts a public X (Twitter) account follows by username with
        cursor pagination. Limit is a per-page maximum; follow the response's
        nextCursor for more.

        Example:
            res = client.twitter.following(limit=200, username="nasa")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.following", dict(input), options
        )
        return parse_run_result(raw, TwitterFollowingData)

    def iter_following(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterFollowingInput],
    ) -> Paginator[TwitterFollowingItem, TwitterFollowingData]:
        """Iterate X / Twitter Following results, following pagination cursors.

        Yields validated `TwitterFollowingItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "twitter.following",
            dict(input),
            "items",
            item_model=TwitterFollowingItem,
            data_model=TwitterFollowingData,
            bare=False,
            options=options,
        )

    def following_ids(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterFollowingIdsInput],
    ) -> RunResult[TwitterFollowingIdsData]:
        """X / Twitter Following IDs

        List the numeric X user ids of the accounts followed by a public X (Twitter)
        account, by username: ids only, up to 5,000 per call, with cursor
        pagination. For names and handles use twitter.following.

        Example:
            res = client.twitter.following_ids(username="nasa")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.following_ids", dict(input), options
        )
        return parse_run_result(raw, TwitterFollowingIdsData)

    def iter_following_ids(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterFollowingIdsInput],
    ) -> Paginator[str, TwitterFollowingIdsData]:
        """Iterate X / Twitter Following IDs results, following pagination cursors.

        Yields validated `str` items from the `ids` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "twitter.following_ids",
            dict(input),
            "ids",
            item_model=None,
            data_model=TwitterFollowingIdsData,
            bare=False,
            options=options,
        )

    def hashflags(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterHashflagsInput],
    ) -> RunResult[TwitterHashflagsData]:
        """X / Twitter Hashflags

        List X (Twitter) hashflags: the branded hashtags that show a custom emoji
        next to them, each with its emoji image and the dates it is active.

        Example:
            res = client.twitter.hashflags()
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.hashflags", dict(input), options
        )
        return parse_run_result(raw, TwitterHashflagsData)

    def hidden_replies(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterHiddenRepliesInput],
    ) -> RunResult[TwitterHiddenRepliesData]:
        """X / Twitter Hidden Replies

        List the replies the author of any public X (Twitter) post has hidden, by
        post URL, as structured records: author, text, and engagement, with cursor
        pagination. A post with no hidden replies returns an empty list.

        Example:
            res = client.twitter.hidden_replies(url="https://x.com/Starbucks/status/1887644358511321371")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.hidden_replies", dict(input), options
        )
        return parse_run_result(raw, TwitterHiddenRepliesData)

    def iter_hidden_replies(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterHiddenRepliesInput],
    ) -> Paginator[TwitterHiddenRepliesItem, TwitterHiddenRepliesData]:
        """Iterate X / Twitter Hidden Replies results, following pagination cursors.

        Yields validated `TwitterHiddenRepliesItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "twitter.hidden_replies",
            dict(input),
            "items",
            item_model=TwitterHiddenRepliesItem,
            data_model=TwitterHiddenRepliesData,
            bare=False,
            options=options,
        )

    def highlights(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterHighlightsInput],
    ) -> RunResult[TwitterHighlightsData]:
        """X / Twitter Highlights

        Get the posts an X (Twitter) account has added to the Highlights tab of its
        profile, newest first, with engagement and media. Highlights are an X
        Premium feature, so most accounts have none. Follow nextCursor for more.

        Example:
            res = client.twitter.highlights(handle="X")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.highlights", dict(input), options
        )
        return parse_run_result(raw, TwitterHighlightsData)

    def iter_highlights(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterHighlightsInput],
    ) -> Paginator[TwitterHighlightsTweet, TwitterHighlightsData]:
        """Iterate X / Twitter Highlights results, following pagination cursors.

        Yields validated `TwitterHighlightsTweet` items from the `tweets` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "twitter.highlights",
            dict(input),
            "tweets",
            item_model=TwitterHighlightsTweet,
            data_model=TwitterHighlightsData,
            bare=False,
            options=options,
        )

    def job(
        self, *, options: RequestOptions | None = None, **input: Unpack[TwitterJobInput]
    ) -> RunResult[TwitterJobData]:
        """X / Twitter Job

        Get one job listing posted on X (Twitter) by URL or id: title, full
        description, location and work arrangement, team, the employer's apply link,
        and the company and account that posted it.

        Example:
            res = client.twitter.job(url="https://x.com/i/jobs/1914529810732474369")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.job", dict(input), options
        )
        return parse_run_result(raw, TwitterJobData)

    def list(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterListInput],
    ) -> RunResult[TwitterListData]:
        """X / Twitter List

        Fetch one public X (Twitter) list by its numeric id: name, description,
        owner, member count and follower count.

        Example:
            res = client.twitter.list(listId="1585430245762441216")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.list", dict(input), options
        )
        return parse_run_result(raw, TwitterListData)

    def list_followers(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterListFollowersInput],
    ) -> RunResult[TwitterListFollowersData]:
        """X / Twitter List Followers

        Fetch the followers of a public X (Twitter) list by its numeric id, with
        cursor pagination. Each call returns one full page of accounts; follow
        nextCursor for more.

        Example:
            res = client.twitter.list_followers(listId="1585430245762441216")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.list_followers", dict(input), options
        )
        return parse_run_result(raw, TwitterListFollowersData)

    def iter_list_followers(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterListFollowersInput],
    ) -> Paginator[TwitterListFollowersItem, TwitterListFollowersData]:
        """Iterate X / Twitter List Followers results, following pagination cursors.

        Yields validated `TwitterListFollowersItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "twitter.list_followers",
            dict(input),
            "items",
            item_model=TwitterListFollowersItem,
            data_model=TwitterListFollowersData,
            bare=False,
            options=options,
        )

    def list_members(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterListMembersInput],
    ) -> RunResult[TwitterListMembersData]:
        """X / Twitter List Members

        Fetch the members of a public X (Twitter) list by its numeric id, with
        cursor pagination. Each call returns one full page of accounts; follow
        nextCursor for more.

        Example:
            res = client.twitter.list_members(listId="1585430245762441216")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.list_members", dict(input), options
        )
        return parse_run_result(raw, TwitterListMembersData)

    def iter_list_members(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterListMembersInput],
    ) -> Paginator[TwitterListMembersItem, TwitterListMembersData]:
        """Iterate X / Twitter List Members results, following pagination cursors.

        Yields validated `TwitterListMembersItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "twitter.list_members",
            dict(input),
            "items",
            item_model=TwitterListMembersItem,
            data_model=TwitterListMembersData,
            bare=False,
            options=options,
        )

    def list_tweets(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterListTweetsInput],
    ) -> RunResult[TwitterListTweetsData]:
        """X / Twitter List Tweets

        Fetch the timeline of a public X (Twitter) list by its numeric id: the
        newest posts from the list's members, with cursor pagination. Each call
        returns one full page; follow nextCursor for more.

        Example:
            res = client.twitter.list_tweets(listId="1585430245762441216")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.list_tweets", dict(input), options
        )
        return parse_run_result(raw, TwitterListTweetsData)

    def iter_list_tweets(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterListTweetsInput],
    ) -> Paginator[TwitterListTweetsTweet, TwitterListTweetsData]:
        """Iterate X / Twitter List Tweets results, following pagination cursors.

        Yields validated `TwitterListTweetsTweet` items from the `tweets` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "twitter.list_tweets",
            dict(input),
            "tweets",
            item_model=TwitterListTweetsTweet,
            data_model=TwitterListTweetsData,
            bare=False,
            options=options,
        )

    def live_status(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterLiveStatusInput],
    ) -> RunResult[TwitterLiveStatusData]:
        """X / Twitter Live Status

        Check whether a public X (Twitter) account is broadcasting live right now,
        by username, with the live broadcast's id, start time and viewer count when
        it is.

        Example:
            res = client.twitter.live_status(username="TRTWorld")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.live_status", dict(input), options
        )
        return parse_run_result(raw, TwitterLiveStatusData)

    def place(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterPlaceInput],
    ) -> RunResult[TwitterPlaceData]:
        """X / Twitter Place

        Get one X (Twitter) place by its place id: name, full name, place type,
        country and center coordinates.

        Example:
            res = client.twitter.place(placeId="09f6a7707f18e0b1")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.place", dict(input), options
        )
        return parse_run_result(raw, TwitterPlaceData)

    def places(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterPlacesInput],
    ) -> RunResult[TwitterPlacesData]:
        """X / Twitter Place Search

        Search X (Twitter) places by name: the cities, regions, countries and points
        of interest X tags posts with, each with its place id, full name, type,
        country and center coordinates.

        Example:
            res = client.twitter.places(query="Paris")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.places", dict(input), options
        )
        return parse_run_result(raw, TwitterPlacesData)

    def profile(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterProfileInput],
    ) -> RunResult[TwitterProfileData]:
        """Twitter Profile

        Fetch a Twitter/X account's public profile (followers, tweets, bio,
        verification) by handle.

        Example:
            res = client.twitter.profile(handle="nasa")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.profile", dict(input), options
        )
        return parse_run_result(raw, TwitterProfileData)

    def profile_about(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterProfileAboutInput],
    ) -> RunResult[TwitterProfileAboutData]:
        """X / Twitter Profile About

        Get the About this account page of an X (Twitter) account: the country or
        region it is based in, where it was created, how many times it changed its
        username and when, and since when it has been verified.

        Example:
            res = client.twitter.profile_about(handle="levelsio")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.profile_about", dict(input), options
        )
        return parse_run_result(raw, TwitterProfileAboutData)

    def quotes(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterQuotesInput],
    ) -> RunResult[TwitterQuotesData]:
        """X / Twitter Post Quotes

        List the quote posts of any public X (Twitter) post, by post URL, as
        structured records: author, text, and engagement, with cursor pagination.
        Each call returns one page; follow nextCursor for more.

        Example:
            res = client.twitter.quotes(url="https://x.com/NASA/status/2128596701346767117")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.quotes", dict(input), options
        )
        return parse_run_result(raw, TwitterQuotesData)

    def iter_quotes(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterQuotesInput],
    ) -> Paginator[TwitterQuotesItem, TwitterQuotesData]:
        """Iterate X / Twitter Post Quotes results, following pagination cursors.

        Yields validated `TwitterQuotesItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "twitter.quotes",
            dict(input),
            "items",
            item_model=TwitterQuotesItem,
            data_model=TwitterQuotesData,
            bare=False,
            options=options,
        )

    def replies(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterRepliesInput],
    ) -> RunResult[TwitterRepliesData]:
        """X / Twitter Post Replies

        Fetch the replies to any X (Twitter) post URL as structured records: author,
        text, and engagement. An empty result is valid and does not assert whether
        the target post exists.

        Example:
            res = client.twitter.replies(url="https://x.com/jack/status/20")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.replies", dict(input), options
        )
        return parse_run_result(raw, TwitterRepliesData)

    def iter_replies(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterRepliesInput],
    ) -> Paginator[TwitterRepliesItem, TwitterRepliesData]:
        """Iterate X / Twitter Post Replies results, following pagination cursors.

        Yields validated `TwitterRepliesItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "twitter.replies",
            dict(input),
            "items",
            item_model=TwitterRepliesItem,
            data_model=TwitterRepliesData,
            bare=False,
            options=options,
        )

    def retweeters(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterRetweetersInput],
    ) -> RunResult[TwitterRetweetersData]:
        """X / Twitter Post Reposters

        List the accounts that reposted (retweeted) any public X (Twitter) post, by
        post URL, with cursor pagination. Each call returns one page of accounts;
        follow nextCursor for more. X shows only part of a large repost list.

        Example:
            res = client.twitter.retweeters(url="https://x.com/NASA/status/2128596701346767117")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.retweeters", dict(input), options
        )
        return parse_run_result(raw, TwitterRetweetersData)

    def iter_retweeters(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterRetweetersInput],
    ) -> Paginator[TwitterRetweetersItem, TwitterRetweetersData]:
        """Iterate X / Twitter Post Reposters results, following pagination cursors.

        Yields validated `TwitterRetweetersItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "twitter.retweeters",
            dict(input),
            "items",
            item_model=TwitterRetweetersItem,
            data_model=TwitterRetweetersData,
            bare=False,
            options=options,
        )

    def search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterSearchInput],
    ) -> RunResult[TwitterSearchData]:
        """X / Twitter Search

        Search X (Twitter) with full advanced-search syntax (operators like from:,
        since:, until:, min_faves: work inline in the query) and get structured
        tweets with text, author, engagement, and cursor pagination. Every call
        returns one full native page of about 20 tweets; follow nextCursor for more.

        Example:
            res = client.twitter.search(query="openai")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.search", dict(input), options
        )
        return parse_run_result(raw, TwitterSearchData)

    def iter_search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterSearchInput],
    ) -> Paginator[TwitterSearchItem, TwitterSearchData]:
        """Iterate X / Twitter Search results, following pagination cursors.

        Yields validated `TwitterSearchItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "twitter.search",
            dict(input),
            "items",
            item_model=TwitterSearchItem,
            data_model=TwitterSearchData,
            bare=False,
            options=options,
        )

    def search_communities(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterSearchCommunitiesInput],
    ) -> RunResult[TwitterSearchCommunitiesData]:
        """X / Twitter Community Search

        Search X (Twitter) communities by keyword and get their id, name, topic, and
        member count with cursor pagination. This is how you find a community URL to
        pass to twitter.community or twitter.community_tweets.

        Example:
            res = client.twitter.search_communities(query="artificial intelligence")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.search_communities", dict(input), options
        )
        return parse_run_result(raw, TwitterSearchCommunitiesData)

    def iter_search_communities(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterSearchCommunitiesInput],
    ) -> Paginator[TwitterSearchCommunitiesCommunitie, TwitterSearchCommunitiesData]:
        """Iterate X / Twitter Community Search results, following pagination cursors.

        Yields validated `TwitterSearchCommunitiesCommunitie` items from the `communities` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "twitter.search_communities",
            dict(input),
            "communities",
            item_model=TwitterSearchCommunitiesCommunitie,
            data_model=TwitterSearchCommunitiesData,
            bare=False,
            options=options,
        )

    def search_lists(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterSearchListsInput],
    ) -> RunResult[TwitterSearchListsData]:
        """X / Twitter Search Lists

        Search public X (Twitter) lists by keyword, with cursor pagination: each
        match's name, description, owner, member count and follower count.

        Example:
            res = client.twitter.search_lists(query="AI")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.search_lists", dict(input), options
        )
        return parse_run_result(raw, TwitterSearchListsData)

    def iter_search_lists(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterSearchListsInput],
    ) -> Paginator[TwitterSearchListsItem, TwitterSearchListsData]:
        """Iterate X / Twitter Search Lists results, following pagination cursors.

        Yields validated `TwitterSearchListsItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "twitter.search_lists",
            dict(input),
            "items",
            item_model=TwitterSearchListsItem,
            data_model=TwitterSearchListsData,
            bare=False,
            options=options,
        )

    def search_users(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterSearchUsersInput],
    ) -> RunResult[TwitterSearchUsersData]:
        """X / Twitter User Search

        Search X (Twitter) accounts by keyword - the People tab of X search. Matches
        handles, display names, and profile bios, and returns normalized profile
        records with follower, following, and post counts plus cursor pagination.
        Use twitter.search for posts.

        Example:
            res = client.twitter.search_users(query="ai agents")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.search_users", dict(input), options
        )
        return parse_run_result(raw, TwitterSearchUsersData)

    def iter_search_users(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterSearchUsersInput],
    ) -> Paginator[TwitterSearchUsersUser, TwitterSearchUsersData]:
        """Iterate X / Twitter User Search results, following pagination cursors.

        Yields validated `TwitterSearchUsersUser` items from the `users` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "twitter.search_users",
            dict(input),
            "users",
            item_model=TwitterSearchUsersUser,
            data_model=TwitterSearchUsersData,
            bare=False,
            options=options,
        )

    def similar_accounts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterSimilarAccountsInput],
    ) -> RunResult[TwitterSimilarAccountsData]:
        """X / Twitter Similar Accounts

        List the accounts X recommends as similar to a public X (Twitter) account,
        by username. One page of usually 10 to 20 accounts; X lists none for some
        accounts, which returns an empty list.

        Example:
            res = client.twitter.similar_accounts(username="nasa")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.similar_accounts", dict(input), options
        )
        return parse_run_result(raw, TwitterSimilarAccountsData)

    def space(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterSpaceInput],
    ) -> RunResult[TwitterSpaceData]:
        """X / Twitter Space

        Get one X (Twitter) Space by URL or id: its title, state, host, start, end
        and scheduled times, live listener and replay counts, whether a replay is
        available, and the admins and speakers on stage.

        Example:
            res = client.twitter.space(url="https://x.com/i/spaces/1OyKAVveDNnGb")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.space", dict(input), options
        )
        return parse_run_result(raw, TwitterSpaceData)

    def thread(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterThreadInput],
    ) -> RunResult[TwitterThreadData]:
        """X / Twitter Tweet Thread

        Resolve the linear self-thread containing an X (Twitter) post, from its root
        through the author's linked continuations. This excludes replies from other
        users.

        Example:
            res = client.twitter.thread(url="https://x.com/SpaceX/status/1732824684683784516")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.thread", dict(input), options
        )
        return parse_run_result(raw, TwitterThreadData)

    def trend_locations(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterTrendLocationsInput],
    ) -> RunResult[TwitterTrendLocationsData]:
        """X / Twitter Trend Locations

        List every place X (Twitter) publishes trends for, worldwide, by country and
        by city, each with its X location id (WOEID); pass a location name to
        twitter.trends as its location.

        Example:
            res = client.twitter.trend_locations()
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.trend_locations", dict(input), options
        )
        return parse_run_result(raw, TwitterTrendLocationsData)

    def trends(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterTrendsInput],
    ) -> RunResult[TwitterTrendsData]:
        """X / Twitter Trends

        Get current X (Twitter) trends for worldwide, a country, or a city in X
        ranking order, including the resolved location.

        Example:
            res = client.twitter.trends(limit=10, location="US")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.trends", dict(input), options
        )
        return parse_run_result(raw, TwitterTrendsData)

    def tweet(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterTweetInput],
    ) -> RunResult[TwitterTweetData]:
        """Twitter Tweet

        Fetch a single Twitter/X tweet by URL with its full text and engagement
        counts (likes, retweets, replies, quotes, bookmarks, views).

        Example:
            res = client.twitter.tweet(url="https://x.com/SpaceX/status/1732824684683784516")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.tweet", dict(input), options
        )
        return parse_run_result(raw, TwitterTweetData)

    def tweet_transcript(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterTweetTranscriptInput],
    ) -> RunResult[TwitterTweetTranscriptData]:
        """Twitter Tweet Transcript

        Extract the spoken transcript from a Twitter/X video tweet by URL, for
        videos of up to two minutes. A longer video can come back not found with
        reason too_long.

        Example:
            res = client.twitter.tweet_transcript(url="https://x.com/TheoVon/status/1916982720317821050")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.tweet_transcript", dict(input), options
        )
        return parse_run_result(raw, TwitterTweetTranscriptData)

    def user_articles(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterUserArticlesInput],
    ) -> RunResult[TwitterUserArticlesData]:
        """X / Twitter User Articles

        List the long-form X Articles an X (Twitter) account has published, newest
        first: each article's title, preview text and id with the post that
        published it and its engagement. Follow nextCursor for more.

        Example:
            res = client.twitter.user_articles(handle="satyanadella")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.user_articles", dict(input), options
        )
        return parse_run_result(raw, TwitterUserArticlesData)

    def iter_user_articles(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterUserArticlesInput],
    ) -> Paginator[TwitterUserArticlesTweet, TwitterUserArticlesData]:
        """Iterate X / Twitter User Articles results, following pagination cursors.

        Yields validated `TwitterUserArticlesTweet` items from the `tweets` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "twitter.user_articles",
            dict(input),
            "tweets",
            item_model=TwitterUserArticlesTweet,
            data_model=TwitterUserArticlesData,
            bare=False,
            options=options,
        )

    def user_lists(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterUserListsInput],
    ) -> RunResult[TwitterUserListsData]:
        """X / Twitter User Lists

        Fetch the public X (Twitter) lists an account owns, or the lists it has been
        added to as a member, with cursor pagination.

        Example:
            res = client.twitter.user_lists(type_="owned", username="swyx")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.user_lists", dict(input), options
        )
        return parse_run_result(raw, TwitterUserListsData)

    def iter_user_lists(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterUserListsInput],
    ) -> Paginator[TwitterUserListsItem, TwitterUserListsData]:
        """Iterate X / Twitter User Lists results, following pagination cursors.

        Yields validated `TwitterUserListsItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "twitter.user_lists",
            dict(input),
            "items",
            item_model=TwitterUserListsItem,
            data_model=TwitterUserListsData,
            bare=False,
            options=options,
        )

    def user_media(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterUserMediaInput],
    ) -> RunResult[TwitterUserMediaData]:
        """X / Twitter User Media

        Get the posts with photos or videos from an X (Twitter) account's Media tab,
        with each attachment's image and video links, engagement, and cursor
        pagination.

        Example:
            res = client.twitter.user_media(handle="NASA")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.user_media", dict(input), options
        )
        return parse_run_result(raw, TwitterUserMediaData)

    def iter_user_media(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterUserMediaInput],
    ) -> Paginator[TwitterUserMediaTweet, TwitterUserMediaData]:
        """Iterate X / Twitter User Media results, following pagination cursors.

        Yields validated `TwitterUserMediaTweet` items from the `tweets` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "twitter.user_media",
            dict(input),
            "tweets",
            item_model=TwitterUserMediaTweet,
            data_model=TwitterUserMediaData,
            bare=False,
            options=options,
        )

    def user_posts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterUserPostsInput],
    ) -> RunResult[TwitterUserPostsData]:
        """X / Twitter User Posts

        Get an X (Twitter) account's profile Posts-tab timeline by handle. Results
        follow profile order: a pinned post may appear first, followed by otherwise
        reverse-chronological authored posts, reposts, quotes, and self-thread
        continuations.

        Example:
            res = client.twitter.user_posts(handle="levelsio")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.user_posts", dict(input), options
        )
        return parse_run_result(raw, TwitterUserPostsData)

    def iter_user_posts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterUserPostsInput],
    ) -> Paginator[TwitterUserPostsTweet, TwitterUserPostsData]:
        """Iterate X / Twitter User Posts results, following pagination cursors.

        Yields validated `TwitterUserPostsTweet` items from the `tweets` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "twitter.user_posts",
            dict(input),
            "tweets",
            item_model=TwitterUserPostsTweet,
            data_model=TwitterUserPostsData,
            bare=False,
            options=options,
        )

    def user_replies(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterUserRepliesInput],
    ) -> RunResult[TwitterUserRepliesData]:
        """X / Twitter User Replies

        Get the replies an X (Twitter) account wrote to other posts, newest first,
        with engagement, the conversation each belongs to, and cursor pagination.
        Only replies are returned: the account's standalone posts and the posts it
        answered are left out.

        Example:
            res = client.twitter.user_replies(handle="levelsio")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.user_replies", dict(input), options
        )
        return parse_run_result(raw, TwitterUserRepliesData)

    def iter_user_replies(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterUserRepliesInput],
    ) -> Paginator[TwitterUserRepliesTweet, TwitterUserRepliesData]:
        """Iterate X / Twitter User Replies results, following pagination cursors.

        Yields validated `TwitterUserRepliesTweet` items from the `tweets` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "twitter.user_replies",
            dict(input),
            "tweets",
            item_model=TwitterUserRepliesTweet,
            data_model=TwitterUserRepliesData,
            bare=False,
            options=options,
        )

    def user_reposts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterUserRepostsInput],
    ) -> RunResult[TwitterUserRepostsData]:
        """X / Twitter User Reposts

        Get the posts an X (Twitter) account reposted, newest repost first: each
        original post with its author, text, engagement and media, plus when the
        account reposted it. Follow nextCursor for more.

        Example:
            res = client.twitter.user_reposts(handle="elonmusk")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.user_reposts", dict(input), options
        )
        return parse_run_result(raw, TwitterUserRepostsData)

    def iter_user_reposts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterUserRepostsInput],
    ) -> Paginator[TwitterUserRepostsTweet, TwitterUserRepostsData]:
        """Iterate X / Twitter User Reposts results, following pagination cursors.

        Yields validated `TwitterUserRepostsTweet` items from the `tweets` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "twitter.user_reposts",
            dict(input),
            "tweets",
            item_model=TwitterUserRepostsTweet,
            data_model=TwitterUserRepostsData,
            bare=False,
            options=options,
        )

    def user_subscriptions(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterUserSubscriptionsInput],
    ) -> RunResult[TwitterUserSubscriptionsData]:
        """X / Twitter User Subscriptions

        List the creators a public X (Twitter) account pays to subscribe to (X
        Subscriptions, formerly Super Follows), by username, with cursor pagination.
        An account that subscribes to nobody returns an empty list.

        Example:
            res = client.twitter.user_subscriptions(username="BillyM2k")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.user_subscriptions", dict(input), options
        )
        return parse_run_result(raw, TwitterUserSubscriptionsData)

    def iter_user_subscriptions(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterUserSubscriptionsInput],
    ) -> Paginator[TwitterUserSubscriptionsItem, TwitterUserSubscriptionsData]:
        """Iterate X / Twitter User Subscriptions results, following pagination cursors.

        Yields validated `TwitterUserSubscriptionsItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "twitter.user_subscriptions",
            dict(input),
            "items",
            item_model=TwitterUserSubscriptionsItem,
            data_model=TwitterUserSubscriptionsData,
            bare=False,
            options=options,
        )

    def user_tweets(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterUserTweetsInput],
    ) -> RunResult[TwitterUserTweetsData]:
        """X / Twitter User Tweets and Replies

        Get the tweets and replies authored by an X (Twitter) account, with
        engagement, views, language, and cursor pagination. Every call returns one
        full native page of about 20 tweets; follow nextCursor for more.

        Example:
            res = client.twitter.user_tweets(handle="levelsio")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.user_tweets", dict(input), options
        )
        return parse_run_result(raw, TwitterUserTweetsData)

    def iter_user_tweets(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterUserTweetsInput],
    ) -> Paginator[TwitterUserTweetsTweet, TwitterUserTweetsData]:
        """Iterate X / Twitter User Tweets and Replies results, following pagination cursors.

        Yields validated `TwitterUserTweetsTweet` items from the `tweets` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "twitter.user_tweets",
            dict(input),
            "tweets",
            item_model=TwitterUserTweetsTweet,
            data_model=TwitterUserTweetsData,
            bare=False,
            options=options,
        )


class AsyncTwitterNamespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AsyncAnyAPI") -> None:
        self._client = client

    async def account_status(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterAccountStatusInput],
    ) -> RunResult[TwitterAccountStatusData]:
        """X / Twitter Account Status

        Check whether an X (Twitter) username belongs to an active account, a
        suspended one, or none at all (never created, deactivated or renamed), and
        whether an active account is protected, by username.

        Example:
            res = client.twitter.account_status(username="nasa")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.account_status", dict(input), options
        )
        return parse_run_result(raw, TwitterAccountStatusData)

    async def affiliates(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterAffiliatesInput],
    ) -> RunResult[TwitterAffiliatesData]:
        """X / Twitter Affiliates

        List the accounts affiliated with an organization's X (Twitter) account, as
        shown on its Affiliates tab, with each account's bio, follower counts and
        verification. Follow nextCursor for more.

        Example:
            res = client.twitter.affiliates(handle="X")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.affiliates", dict(input), options
        )
        return parse_run_result(raw, TwitterAffiliatesData)

    def iter_affiliates(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterAffiliatesInput],
    ) -> AsyncPaginator[TwitterAffiliatesItem, TwitterAffiliatesData]:
        """Iterate X / Twitter Affiliates results, following pagination cursors.

        Yields validated `TwitterAffiliatesItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "twitter.affiliates",
            dict(input),
            "items",
            item_model=TwitterAffiliatesItem,
            data_model=TwitterAffiliatesData,
            bare=False,
            options=options,
        )

    async def article(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterArticleInput],
    ) -> RunResult[TwitterArticleData]:
        """X / Twitter Article

        Get a public X long-form article from its wrapper post URL, including its
        author, engagement, cover image, and structured content blocks.

        Example:
            res = client.twitter.article(url="https://x.com/Decentralisedco/status/1905545699552375179")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.article", dict(input), options
        )
        return parse_run_result(raw, TwitterArticleData)

    async def community(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterCommunityInput],
    ) -> RunResult[TwitterCommunityData]:
        """Twitter Community

        Fetch a Twitter/X community's public details (name, description, member
        count, join policy) by URL.

        Example:
            res = client.twitter.community(url="https://x.com/i/communities/1926186499399139650")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.community", dict(input), options
        )
        return parse_run_result(raw, TwitterCommunityData)

    async def community_media(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterCommunityMediaInput],
    ) -> RunResult[TwitterCommunityMediaData]:
        """X / Twitter Community Media

        Fetch the Media tab of a public X (Twitter) community by its URL, as X shows
        it: posts with photos, videos or GIFs, plus posts whose only media is a link
        preview card, which come back with an empty media list. Cursor pagination.

        Example:
            res = client.twitter.community_media(url="https://x.com/i/communities/1926186499399139650")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.community_media", dict(input), options
        )
        return parse_run_result(raw, TwitterCommunityMediaData)

    def iter_community_media(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterCommunityMediaInput],
    ) -> AsyncPaginator[TwitterCommunityMediaTweet, TwitterCommunityMediaData]:
        """Iterate X / Twitter Community Media results, following pagination cursors.

        Yields validated `TwitterCommunityMediaTweet` items from the `tweets` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "twitter.community_media",
            dict(input),
            "tweets",
            item_model=TwitterCommunityMediaTweet,
            data_model=TwitterCommunityMediaData,
            bare=False,
            options=options,
        )

    async def community_members(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterCommunityMembersInput],
    ) -> RunResult[TwitterCommunityMembersData]:
        """X / Twitter Community Members

        Fetch the members of a public X (Twitter) community by its URL, with cursor
        pagination. Each call returns one full page of accounts; follow nextCursor
        for more.

        Example:
            res = client.twitter.community_members(url="https://x.com/i/communities/1926186499399139650")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.community_members", dict(input), options
        )
        return parse_run_result(raw, TwitterCommunityMembersData)

    def iter_community_members(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterCommunityMembersInput],
    ) -> AsyncPaginator[TwitterCommunityMembersItem, TwitterCommunityMembersData]:
        """Iterate X / Twitter Community Members results, following pagination cursors.

        Yields validated `TwitterCommunityMembersItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "twitter.community_members",
            dict(input),
            "items",
            item_model=TwitterCommunityMembersItem,
            data_model=TwitterCommunityMembersData,
            bare=False,
            options=options,
        )

    async def community_moderators(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterCommunityModeratorsInput],
    ) -> RunResult[TwitterCommunityModeratorsData]:
        """X / Twitter Community Moderators

        Fetch the moderators of a public X (Twitter) community by its URL, with
        cursor pagination. Each call returns one full page of accounts; follow
        nextCursor for more.

        Example:
            res = client.twitter.community_moderators(url="https://x.com/i/communities/1926186499399139650")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.community_moderators", dict(input), options
        )
        return parse_run_result(raw, TwitterCommunityModeratorsData)

    def iter_community_moderators(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterCommunityModeratorsInput],
    ) -> AsyncPaginator[TwitterCommunityModeratorsItem, TwitterCommunityModeratorsData]:
        """Iterate X / Twitter Community Moderators results, following pagination cursors.

        Yields validated `TwitterCommunityModeratorsItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "twitter.community_moderators",
            dict(input),
            "items",
            item_model=TwitterCommunityModeratorsItem,
            data_model=TwitterCommunityModeratorsData,
            bare=False,
            options=options,
        )

    async def community_notes(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterCommunityNotesInput],
    ) -> RunResult[TwitterCommunityNotesData]:
        """X / Twitter Community Note

        Read the community note X shows on any public X (Twitter) post, by post URL:
        whether the post carries a note, the note's text, and the full links the
        note cites.

        Example:
            res = client.twitter.community_notes(url="https://x.com/Polymarket/status/2127786720607265240")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.community_notes", dict(input), options
        )
        return parse_run_result(raw, TwitterCommunityNotesData)

    async def community_tweets(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterCommunityTweetsInput],
    ) -> RunResult[TwitterCommunityTweetsData]:
        """Twitter Community Tweets

        List tweets posted in a Twitter/X community by URL: top tweets by default,
        or the newest with sort=latest.

        Example:
            res = client.twitter.community_tweets(url="https://x.com/i/communities/1926186499399139650")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.community_tweets", dict(input), options
        )
        return parse_run_result(raw, TwitterCommunityTweetsData)

    async def follow_relationship(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterFollowRelationshipInput],
    ) -> RunResult[TwitterFollowRelationshipData]:
        """X / Twitter Follow Relationship

        Check whether one public X (Twitter) account follows another and whether the
        other follows it back, by the two usernames.

        Example:
            res = client.twitter.follow_relationship(sourceUsername="elonmusk", targetUsername="nasa")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.follow_relationship", dict(input), options
        )
        return parse_run_result(raw, TwitterFollowRelationshipData)

    async def follower_ids(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterFollowerIdsInput],
    ) -> RunResult[TwitterFollowerIdsData]:
        """X / Twitter Follower IDs

        List the numeric X user ids of the accounts that follow a public X (Twitter)
        account, by username: ids only, up to 5,000 per call, with cursor
        pagination. For names and handles use twitter.followers.

        Example:
            res = client.twitter.follower_ids(username="nasa")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.follower_ids", dict(input), options
        )
        return parse_run_result(raw, TwitterFollowerIdsData)

    def iter_follower_ids(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterFollowerIdsInput],
    ) -> AsyncPaginator[str, TwitterFollowerIdsData]:
        """Iterate X / Twitter Follower IDs results, following pagination cursors.

        Yields validated `str` items from the `ids` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "twitter.follower_ids",
            dict(input),
            "ids",
            item_model=None,
            data_model=TwitterFollowerIdsData,
            bare=False,
            options=options,
        )

    async def followers(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterFollowersInput],
    ) -> RunResult[TwitterFollowersData]:
        """X / Twitter Followers

        Fetch the follower list of any public X (Twitter) account by username with
        cursor pagination. Limit is a per-page maximum and a native page holds up to
        200 accounts; follow the response's nextCursor for more.

        Example:
            res = client.twitter.followers(limit=200, username="nasa")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.followers", dict(input), options
        )
        return parse_run_result(raw, TwitterFollowersData)

    def iter_followers(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterFollowersInput],
    ) -> AsyncPaginator[TwitterFollowersItem, TwitterFollowersData]:
        """Iterate X / Twitter Followers results, following pagination cursors.

        Yields validated `TwitterFollowersItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "twitter.followers",
            dict(input),
            "items",
            item_model=TwitterFollowersItem,
            data_model=TwitterFollowersData,
            bare=False,
            options=options,
        )

    async def following(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterFollowingInput],
    ) -> RunResult[TwitterFollowingData]:
        """X / Twitter Following

        List the accounts a public X (Twitter) account follows by username with
        cursor pagination. Limit is a per-page maximum; follow the response's
        nextCursor for more.

        Example:
            res = client.twitter.following(limit=200, username="nasa")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.following", dict(input), options
        )
        return parse_run_result(raw, TwitterFollowingData)

    def iter_following(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterFollowingInput],
    ) -> AsyncPaginator[TwitterFollowingItem, TwitterFollowingData]:
        """Iterate X / Twitter Following results, following pagination cursors.

        Yields validated `TwitterFollowingItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "twitter.following",
            dict(input),
            "items",
            item_model=TwitterFollowingItem,
            data_model=TwitterFollowingData,
            bare=False,
            options=options,
        )

    async def following_ids(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterFollowingIdsInput],
    ) -> RunResult[TwitterFollowingIdsData]:
        """X / Twitter Following IDs

        List the numeric X user ids of the accounts followed by a public X (Twitter)
        account, by username: ids only, up to 5,000 per call, with cursor
        pagination. For names and handles use twitter.following.

        Example:
            res = client.twitter.following_ids(username="nasa")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.following_ids", dict(input), options
        )
        return parse_run_result(raw, TwitterFollowingIdsData)

    def iter_following_ids(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterFollowingIdsInput],
    ) -> AsyncPaginator[str, TwitterFollowingIdsData]:
        """Iterate X / Twitter Following IDs results, following pagination cursors.

        Yields validated `str` items from the `ids` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "twitter.following_ids",
            dict(input),
            "ids",
            item_model=None,
            data_model=TwitterFollowingIdsData,
            bare=False,
            options=options,
        )

    async def hashflags(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterHashflagsInput],
    ) -> RunResult[TwitterHashflagsData]:
        """X / Twitter Hashflags

        List X (Twitter) hashflags: the branded hashtags that show a custom emoji
        next to them, each with its emoji image and the dates it is active.

        Example:
            res = client.twitter.hashflags()
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.hashflags", dict(input), options
        )
        return parse_run_result(raw, TwitterHashflagsData)

    async def hidden_replies(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterHiddenRepliesInput],
    ) -> RunResult[TwitterHiddenRepliesData]:
        """X / Twitter Hidden Replies

        List the replies the author of any public X (Twitter) post has hidden, by
        post URL, as structured records: author, text, and engagement, with cursor
        pagination. A post with no hidden replies returns an empty list.

        Example:
            res = client.twitter.hidden_replies(url="https://x.com/Starbucks/status/1887644358511321371")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.hidden_replies", dict(input), options
        )
        return parse_run_result(raw, TwitterHiddenRepliesData)

    def iter_hidden_replies(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterHiddenRepliesInput],
    ) -> AsyncPaginator[TwitterHiddenRepliesItem, TwitterHiddenRepliesData]:
        """Iterate X / Twitter Hidden Replies results, following pagination cursors.

        Yields validated `TwitterHiddenRepliesItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "twitter.hidden_replies",
            dict(input),
            "items",
            item_model=TwitterHiddenRepliesItem,
            data_model=TwitterHiddenRepliesData,
            bare=False,
            options=options,
        )

    async def highlights(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterHighlightsInput],
    ) -> RunResult[TwitterHighlightsData]:
        """X / Twitter Highlights

        Get the posts an X (Twitter) account has added to the Highlights tab of its
        profile, newest first, with engagement and media. Highlights are an X
        Premium feature, so most accounts have none. Follow nextCursor for more.

        Example:
            res = client.twitter.highlights(handle="X")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.highlights", dict(input), options
        )
        return parse_run_result(raw, TwitterHighlightsData)

    def iter_highlights(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterHighlightsInput],
    ) -> AsyncPaginator[TwitterHighlightsTweet, TwitterHighlightsData]:
        """Iterate X / Twitter Highlights results, following pagination cursors.

        Yields validated `TwitterHighlightsTweet` items from the `tweets` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "twitter.highlights",
            dict(input),
            "tweets",
            item_model=TwitterHighlightsTweet,
            data_model=TwitterHighlightsData,
            bare=False,
            options=options,
        )

    async def job(
        self, *, options: RequestOptions | None = None, **input: Unpack[TwitterJobInput]
    ) -> RunResult[TwitterJobData]:
        """X / Twitter Job

        Get one job listing posted on X (Twitter) by URL or id: title, full
        description, location and work arrangement, team, the employer's apply link,
        and the company and account that posted it.

        Example:
            res = client.twitter.job(url="https://x.com/i/jobs/1914529810732474369")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.job", dict(input), options
        )
        return parse_run_result(raw, TwitterJobData)

    async def list(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterListInput],
    ) -> RunResult[TwitterListData]:
        """X / Twitter List

        Fetch one public X (Twitter) list by its numeric id: name, description,
        owner, member count and follower count.

        Example:
            res = client.twitter.list(listId="1585430245762441216")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.list", dict(input), options
        )
        return parse_run_result(raw, TwitterListData)

    async def list_followers(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterListFollowersInput],
    ) -> RunResult[TwitterListFollowersData]:
        """X / Twitter List Followers

        Fetch the followers of a public X (Twitter) list by its numeric id, with
        cursor pagination. Each call returns one full page of accounts; follow
        nextCursor for more.

        Example:
            res = client.twitter.list_followers(listId="1585430245762441216")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.list_followers", dict(input), options
        )
        return parse_run_result(raw, TwitterListFollowersData)

    def iter_list_followers(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterListFollowersInput],
    ) -> AsyncPaginator[TwitterListFollowersItem, TwitterListFollowersData]:
        """Iterate X / Twitter List Followers results, following pagination cursors.

        Yields validated `TwitterListFollowersItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "twitter.list_followers",
            dict(input),
            "items",
            item_model=TwitterListFollowersItem,
            data_model=TwitterListFollowersData,
            bare=False,
            options=options,
        )

    async def list_members(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterListMembersInput],
    ) -> RunResult[TwitterListMembersData]:
        """X / Twitter List Members

        Fetch the members of a public X (Twitter) list by its numeric id, with
        cursor pagination. Each call returns one full page of accounts; follow
        nextCursor for more.

        Example:
            res = client.twitter.list_members(listId="1585430245762441216")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.list_members", dict(input), options
        )
        return parse_run_result(raw, TwitterListMembersData)

    def iter_list_members(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterListMembersInput],
    ) -> AsyncPaginator[TwitterListMembersItem, TwitterListMembersData]:
        """Iterate X / Twitter List Members results, following pagination cursors.

        Yields validated `TwitterListMembersItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "twitter.list_members",
            dict(input),
            "items",
            item_model=TwitterListMembersItem,
            data_model=TwitterListMembersData,
            bare=False,
            options=options,
        )

    async def list_tweets(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterListTweetsInput],
    ) -> RunResult[TwitterListTweetsData]:
        """X / Twitter List Tweets

        Fetch the timeline of a public X (Twitter) list by its numeric id: the
        newest posts from the list's members, with cursor pagination. Each call
        returns one full page; follow nextCursor for more.

        Example:
            res = client.twitter.list_tweets(listId="1585430245762441216")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.list_tweets", dict(input), options
        )
        return parse_run_result(raw, TwitterListTweetsData)

    def iter_list_tweets(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterListTweetsInput],
    ) -> AsyncPaginator[TwitterListTweetsTweet, TwitterListTweetsData]:
        """Iterate X / Twitter List Tweets results, following pagination cursors.

        Yields validated `TwitterListTweetsTweet` items from the `tweets` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "twitter.list_tweets",
            dict(input),
            "tweets",
            item_model=TwitterListTweetsTweet,
            data_model=TwitterListTweetsData,
            bare=False,
            options=options,
        )

    async def live_status(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterLiveStatusInput],
    ) -> RunResult[TwitterLiveStatusData]:
        """X / Twitter Live Status

        Check whether a public X (Twitter) account is broadcasting live right now,
        by username, with the live broadcast's id, start time and viewer count when
        it is.

        Example:
            res = client.twitter.live_status(username="TRTWorld")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.live_status", dict(input), options
        )
        return parse_run_result(raw, TwitterLiveStatusData)

    async def place(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterPlaceInput],
    ) -> RunResult[TwitterPlaceData]:
        """X / Twitter Place

        Get one X (Twitter) place by its place id: name, full name, place type,
        country and center coordinates.

        Example:
            res = client.twitter.place(placeId="09f6a7707f18e0b1")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.place", dict(input), options
        )
        return parse_run_result(raw, TwitterPlaceData)

    async def places(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterPlacesInput],
    ) -> RunResult[TwitterPlacesData]:
        """X / Twitter Place Search

        Search X (Twitter) places by name: the cities, regions, countries and points
        of interest X tags posts with, each with its place id, full name, type,
        country and center coordinates.

        Example:
            res = client.twitter.places(query="Paris")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.places", dict(input), options
        )
        return parse_run_result(raw, TwitterPlacesData)

    async def profile(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterProfileInput],
    ) -> RunResult[TwitterProfileData]:
        """Twitter Profile

        Fetch a Twitter/X account's public profile (followers, tweets, bio,
        verification) by handle.

        Example:
            res = client.twitter.profile(handle="nasa")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.profile", dict(input), options
        )
        return parse_run_result(raw, TwitterProfileData)

    async def profile_about(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterProfileAboutInput],
    ) -> RunResult[TwitterProfileAboutData]:
        """X / Twitter Profile About

        Get the About this account page of an X (Twitter) account: the country or
        region it is based in, where it was created, how many times it changed its
        username and when, and since when it has been verified.

        Example:
            res = client.twitter.profile_about(handle="levelsio")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.profile_about", dict(input), options
        )
        return parse_run_result(raw, TwitterProfileAboutData)

    async def quotes(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterQuotesInput],
    ) -> RunResult[TwitterQuotesData]:
        """X / Twitter Post Quotes

        List the quote posts of any public X (Twitter) post, by post URL, as
        structured records: author, text, and engagement, with cursor pagination.
        Each call returns one page; follow nextCursor for more.

        Example:
            res = client.twitter.quotes(url="https://x.com/NASA/status/2128596701346767117")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.quotes", dict(input), options
        )
        return parse_run_result(raw, TwitterQuotesData)

    def iter_quotes(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterQuotesInput],
    ) -> AsyncPaginator[TwitterQuotesItem, TwitterQuotesData]:
        """Iterate X / Twitter Post Quotes results, following pagination cursors.

        Yields validated `TwitterQuotesItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "twitter.quotes",
            dict(input),
            "items",
            item_model=TwitterQuotesItem,
            data_model=TwitterQuotesData,
            bare=False,
            options=options,
        )

    async def replies(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterRepliesInput],
    ) -> RunResult[TwitterRepliesData]:
        """X / Twitter Post Replies

        Fetch the replies to any X (Twitter) post URL as structured records: author,
        text, and engagement. An empty result is valid and does not assert whether
        the target post exists.

        Example:
            res = client.twitter.replies(url="https://x.com/jack/status/20")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.replies", dict(input), options
        )
        return parse_run_result(raw, TwitterRepliesData)

    def iter_replies(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterRepliesInput],
    ) -> AsyncPaginator[TwitterRepliesItem, TwitterRepliesData]:
        """Iterate X / Twitter Post Replies results, following pagination cursors.

        Yields validated `TwitterRepliesItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "twitter.replies",
            dict(input),
            "items",
            item_model=TwitterRepliesItem,
            data_model=TwitterRepliesData,
            bare=False,
            options=options,
        )

    async def retweeters(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterRetweetersInput],
    ) -> RunResult[TwitterRetweetersData]:
        """X / Twitter Post Reposters

        List the accounts that reposted (retweeted) any public X (Twitter) post, by
        post URL, with cursor pagination. Each call returns one page of accounts;
        follow nextCursor for more. X shows only part of a large repost list.

        Example:
            res = client.twitter.retweeters(url="https://x.com/NASA/status/2128596701346767117")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.retweeters", dict(input), options
        )
        return parse_run_result(raw, TwitterRetweetersData)

    def iter_retweeters(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterRetweetersInput],
    ) -> AsyncPaginator[TwitterRetweetersItem, TwitterRetweetersData]:
        """Iterate X / Twitter Post Reposters results, following pagination cursors.

        Yields validated `TwitterRetweetersItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "twitter.retweeters",
            dict(input),
            "items",
            item_model=TwitterRetweetersItem,
            data_model=TwitterRetweetersData,
            bare=False,
            options=options,
        )

    async def search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterSearchInput],
    ) -> RunResult[TwitterSearchData]:
        """X / Twitter Search

        Search X (Twitter) with full advanced-search syntax (operators like from:,
        since:, until:, min_faves: work inline in the query) and get structured
        tweets with text, author, engagement, and cursor pagination. Every call
        returns one full native page of about 20 tweets; follow nextCursor for more.

        Example:
            res = client.twitter.search(query="openai")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.search", dict(input), options
        )
        return parse_run_result(raw, TwitterSearchData)

    def iter_search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterSearchInput],
    ) -> AsyncPaginator[TwitterSearchItem, TwitterSearchData]:
        """Iterate X / Twitter Search results, following pagination cursors.

        Yields validated `TwitterSearchItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "twitter.search",
            dict(input),
            "items",
            item_model=TwitterSearchItem,
            data_model=TwitterSearchData,
            bare=False,
            options=options,
        )

    async def search_communities(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterSearchCommunitiesInput],
    ) -> RunResult[TwitterSearchCommunitiesData]:
        """X / Twitter Community Search

        Search X (Twitter) communities by keyword and get their id, name, topic, and
        member count with cursor pagination. This is how you find a community URL to
        pass to twitter.community or twitter.community_tweets.

        Example:
            res = client.twitter.search_communities(query="artificial intelligence")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.search_communities", dict(input), options
        )
        return parse_run_result(raw, TwitterSearchCommunitiesData)

    def iter_search_communities(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterSearchCommunitiesInput],
    ) -> AsyncPaginator[
        TwitterSearchCommunitiesCommunitie, TwitterSearchCommunitiesData
    ]:
        """Iterate X / Twitter Community Search results, following pagination cursors.

        Yields validated `TwitterSearchCommunitiesCommunitie` items from the `communities` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "twitter.search_communities",
            dict(input),
            "communities",
            item_model=TwitterSearchCommunitiesCommunitie,
            data_model=TwitterSearchCommunitiesData,
            bare=False,
            options=options,
        )

    async def search_lists(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterSearchListsInput],
    ) -> RunResult[TwitterSearchListsData]:
        """X / Twitter Search Lists

        Search public X (Twitter) lists by keyword, with cursor pagination: each
        match's name, description, owner, member count and follower count.

        Example:
            res = client.twitter.search_lists(query="AI")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.search_lists", dict(input), options
        )
        return parse_run_result(raw, TwitterSearchListsData)

    def iter_search_lists(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterSearchListsInput],
    ) -> AsyncPaginator[TwitterSearchListsItem, TwitterSearchListsData]:
        """Iterate X / Twitter Search Lists results, following pagination cursors.

        Yields validated `TwitterSearchListsItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "twitter.search_lists",
            dict(input),
            "items",
            item_model=TwitterSearchListsItem,
            data_model=TwitterSearchListsData,
            bare=False,
            options=options,
        )

    async def search_users(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterSearchUsersInput],
    ) -> RunResult[TwitterSearchUsersData]:
        """X / Twitter User Search

        Search X (Twitter) accounts by keyword - the People tab of X search. Matches
        handles, display names, and profile bios, and returns normalized profile
        records with follower, following, and post counts plus cursor pagination.
        Use twitter.search for posts.

        Example:
            res = client.twitter.search_users(query="ai agents")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.search_users", dict(input), options
        )
        return parse_run_result(raw, TwitterSearchUsersData)

    def iter_search_users(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterSearchUsersInput],
    ) -> AsyncPaginator[TwitterSearchUsersUser, TwitterSearchUsersData]:
        """Iterate X / Twitter User Search results, following pagination cursors.

        Yields validated `TwitterSearchUsersUser` items from the `users` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "twitter.search_users",
            dict(input),
            "users",
            item_model=TwitterSearchUsersUser,
            data_model=TwitterSearchUsersData,
            bare=False,
            options=options,
        )

    async def similar_accounts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterSimilarAccountsInput],
    ) -> RunResult[TwitterSimilarAccountsData]:
        """X / Twitter Similar Accounts

        List the accounts X recommends as similar to a public X (Twitter) account,
        by username. One page of usually 10 to 20 accounts; X lists none for some
        accounts, which returns an empty list.

        Example:
            res = client.twitter.similar_accounts(username="nasa")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.similar_accounts", dict(input), options
        )
        return parse_run_result(raw, TwitterSimilarAccountsData)

    async def space(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterSpaceInput],
    ) -> RunResult[TwitterSpaceData]:
        """X / Twitter Space

        Get one X (Twitter) Space by URL or id: its title, state, host, start, end
        and scheduled times, live listener and replay counts, whether a replay is
        available, and the admins and speakers on stage.

        Example:
            res = client.twitter.space(url="https://x.com/i/spaces/1OyKAVveDNnGb")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.space", dict(input), options
        )
        return parse_run_result(raw, TwitterSpaceData)

    async def thread(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterThreadInput],
    ) -> RunResult[TwitterThreadData]:
        """X / Twitter Tweet Thread

        Resolve the linear self-thread containing an X (Twitter) post, from its root
        through the author's linked continuations. This excludes replies from other
        users.

        Example:
            res = client.twitter.thread(url="https://x.com/SpaceX/status/1732824684683784516")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.thread", dict(input), options
        )
        return parse_run_result(raw, TwitterThreadData)

    async def trend_locations(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterTrendLocationsInput],
    ) -> RunResult[TwitterTrendLocationsData]:
        """X / Twitter Trend Locations

        List every place X (Twitter) publishes trends for, worldwide, by country and
        by city, each with its X location id (WOEID); pass a location name to
        twitter.trends as its location.

        Example:
            res = client.twitter.trend_locations()
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.trend_locations", dict(input), options
        )
        return parse_run_result(raw, TwitterTrendLocationsData)

    async def trends(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterTrendsInput],
    ) -> RunResult[TwitterTrendsData]:
        """X / Twitter Trends

        Get current X (Twitter) trends for worldwide, a country, or a city in X
        ranking order, including the resolved location.

        Example:
            res = client.twitter.trends(limit=10, location="US")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.trends", dict(input), options
        )
        return parse_run_result(raw, TwitterTrendsData)

    async def tweet(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterTweetInput],
    ) -> RunResult[TwitterTweetData]:
        """Twitter Tweet

        Fetch a single Twitter/X tweet by URL with its full text and engagement
        counts (likes, retweets, replies, quotes, bookmarks, views).

        Example:
            res = client.twitter.tweet(url="https://x.com/SpaceX/status/1732824684683784516")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.tweet", dict(input), options
        )
        return parse_run_result(raw, TwitterTweetData)

    async def tweet_transcript(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterTweetTranscriptInput],
    ) -> RunResult[TwitterTweetTranscriptData]:
        """Twitter Tweet Transcript

        Extract the spoken transcript from a Twitter/X video tweet by URL, for
        videos of up to two minutes. A longer video can come back not found with
        reason too_long.

        Example:
            res = client.twitter.tweet_transcript(url="https://x.com/TheoVon/status/1916982720317821050")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.tweet_transcript", dict(input), options
        )
        return parse_run_result(raw, TwitterTweetTranscriptData)

    async def user_articles(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterUserArticlesInput],
    ) -> RunResult[TwitterUserArticlesData]:
        """X / Twitter User Articles

        List the long-form X Articles an X (Twitter) account has published, newest
        first: each article's title, preview text and id with the post that
        published it and its engagement. Follow nextCursor for more.

        Example:
            res = client.twitter.user_articles(handle="satyanadella")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.user_articles", dict(input), options
        )
        return parse_run_result(raw, TwitterUserArticlesData)

    def iter_user_articles(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterUserArticlesInput],
    ) -> AsyncPaginator[TwitterUserArticlesTweet, TwitterUserArticlesData]:
        """Iterate X / Twitter User Articles results, following pagination cursors.

        Yields validated `TwitterUserArticlesTweet` items from the `tweets` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "twitter.user_articles",
            dict(input),
            "tweets",
            item_model=TwitterUserArticlesTweet,
            data_model=TwitterUserArticlesData,
            bare=False,
            options=options,
        )

    async def user_lists(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterUserListsInput],
    ) -> RunResult[TwitterUserListsData]:
        """X / Twitter User Lists

        Fetch the public X (Twitter) lists an account owns, or the lists it has been
        added to as a member, with cursor pagination.

        Example:
            res = client.twitter.user_lists(type_="owned", username="swyx")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.user_lists", dict(input), options
        )
        return parse_run_result(raw, TwitterUserListsData)

    def iter_user_lists(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterUserListsInput],
    ) -> AsyncPaginator[TwitterUserListsItem, TwitterUserListsData]:
        """Iterate X / Twitter User Lists results, following pagination cursors.

        Yields validated `TwitterUserListsItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "twitter.user_lists",
            dict(input),
            "items",
            item_model=TwitterUserListsItem,
            data_model=TwitterUserListsData,
            bare=False,
            options=options,
        )

    async def user_media(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterUserMediaInput],
    ) -> RunResult[TwitterUserMediaData]:
        """X / Twitter User Media

        Get the posts with photos or videos from an X (Twitter) account's Media tab,
        with each attachment's image and video links, engagement, and cursor
        pagination.

        Example:
            res = client.twitter.user_media(handle="NASA")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.user_media", dict(input), options
        )
        return parse_run_result(raw, TwitterUserMediaData)

    def iter_user_media(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterUserMediaInput],
    ) -> AsyncPaginator[TwitterUserMediaTweet, TwitterUserMediaData]:
        """Iterate X / Twitter User Media results, following pagination cursors.

        Yields validated `TwitterUserMediaTweet` items from the `tweets` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "twitter.user_media",
            dict(input),
            "tweets",
            item_model=TwitterUserMediaTweet,
            data_model=TwitterUserMediaData,
            bare=False,
            options=options,
        )

    async def user_posts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterUserPostsInput],
    ) -> RunResult[TwitterUserPostsData]:
        """X / Twitter User Posts

        Get an X (Twitter) account's profile Posts-tab timeline by handle. Results
        follow profile order: a pinned post may appear first, followed by otherwise
        reverse-chronological authored posts, reposts, quotes, and self-thread
        continuations.

        Example:
            res = client.twitter.user_posts(handle="levelsio")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.user_posts", dict(input), options
        )
        return parse_run_result(raw, TwitterUserPostsData)

    def iter_user_posts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterUserPostsInput],
    ) -> AsyncPaginator[TwitterUserPostsTweet, TwitterUserPostsData]:
        """Iterate X / Twitter User Posts results, following pagination cursors.

        Yields validated `TwitterUserPostsTweet` items from the `tweets` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "twitter.user_posts",
            dict(input),
            "tweets",
            item_model=TwitterUserPostsTweet,
            data_model=TwitterUserPostsData,
            bare=False,
            options=options,
        )

    async def user_replies(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterUserRepliesInput],
    ) -> RunResult[TwitterUserRepliesData]:
        """X / Twitter User Replies

        Get the replies an X (Twitter) account wrote to other posts, newest first,
        with engagement, the conversation each belongs to, and cursor pagination.
        Only replies are returned: the account's standalone posts and the posts it
        answered are left out.

        Example:
            res = client.twitter.user_replies(handle="levelsio")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.user_replies", dict(input), options
        )
        return parse_run_result(raw, TwitterUserRepliesData)

    def iter_user_replies(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterUserRepliesInput],
    ) -> AsyncPaginator[TwitterUserRepliesTweet, TwitterUserRepliesData]:
        """Iterate X / Twitter User Replies results, following pagination cursors.

        Yields validated `TwitterUserRepliesTweet` items from the `tweets` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "twitter.user_replies",
            dict(input),
            "tweets",
            item_model=TwitterUserRepliesTweet,
            data_model=TwitterUserRepliesData,
            bare=False,
            options=options,
        )

    async def user_reposts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterUserRepostsInput],
    ) -> RunResult[TwitterUserRepostsData]:
        """X / Twitter User Reposts

        Get the posts an X (Twitter) account reposted, newest repost first: each
        original post with its author, text, engagement and media, plus when the
        account reposted it. Follow nextCursor for more.

        Example:
            res = client.twitter.user_reposts(handle="elonmusk")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.user_reposts", dict(input), options
        )
        return parse_run_result(raw, TwitterUserRepostsData)

    def iter_user_reposts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterUserRepostsInput],
    ) -> AsyncPaginator[TwitterUserRepostsTweet, TwitterUserRepostsData]:
        """Iterate X / Twitter User Reposts results, following pagination cursors.

        Yields validated `TwitterUserRepostsTweet` items from the `tweets` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "twitter.user_reposts",
            dict(input),
            "tweets",
            item_model=TwitterUserRepostsTweet,
            data_model=TwitterUserRepostsData,
            bare=False,
            options=options,
        )

    async def user_subscriptions(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterUserSubscriptionsInput],
    ) -> RunResult[TwitterUserSubscriptionsData]:
        """X / Twitter User Subscriptions

        List the creators a public X (Twitter) account pays to subscribe to (X
        Subscriptions, formerly Super Follows), by username, with cursor pagination.
        An account that subscribes to nobody returns an empty list.

        Example:
            res = client.twitter.user_subscriptions(username="BillyM2k")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.user_subscriptions", dict(input), options
        )
        return parse_run_result(raw, TwitterUserSubscriptionsData)

    def iter_user_subscriptions(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterUserSubscriptionsInput],
    ) -> AsyncPaginator[TwitterUserSubscriptionsItem, TwitterUserSubscriptionsData]:
        """Iterate X / Twitter User Subscriptions results, following pagination cursors.

        Yields validated `TwitterUserSubscriptionsItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "twitter.user_subscriptions",
            dict(input),
            "items",
            item_model=TwitterUserSubscriptionsItem,
            data_model=TwitterUserSubscriptionsData,
            bare=False,
            options=options,
        )

    async def user_tweets(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterUserTweetsInput],
    ) -> RunResult[TwitterUserTweetsData]:
        """X / Twitter User Tweets and Replies

        Get the tweets and replies authored by an X (Twitter) account, with
        engagement, views, language, and cursor pagination. Every call returns one
        full native page of about 20 tweets; follow nextCursor for more.

        Example:
            res = client.twitter.user_tweets(handle="levelsio")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "twitter.user_tweets", dict(input), options
        )
        return parse_run_result(raw, TwitterUserTweetsData)

    def iter_user_tweets(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitterUserTweetsInput],
    ) -> AsyncPaginator[TwitterUserTweetsTweet, TwitterUserTweetsData]:
        """Iterate X / Twitter User Tweets and Replies results, following pagination cursors.

        Yields validated `TwitterUserTweetsTweet` items from the `tweets` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "twitter.user_tweets",
            dict(input),
            "tweets",
            item_model=TwitterUserTweetsTweet,
            data_model=TwitterUserTweetsData,
            bare=False,
            options=options,
        )
