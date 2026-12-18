# Generated - do not edit. Regenerate with: pnpm generate
"""Generated namespace module for the indeed platform."""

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


class IndeedCompanyInput(TypedDict, total=False):
    """Input for Indeed Company."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    company: Required[str]
    """Indeed company page name or URL (e.g. Starbucks or https://www.indeed.com/cmp/Starbucks). Use the name exactly as it appears in the company's indeed.com/cmp/ address."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[list[Literal["ceoName"] | str]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `ceoName`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be null on a company that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class IndeedCompanyReviewsInput(TypedDict, total=False):
    """Input for Indeed Company Reviews."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    company: Required[str]
    """Indeed company page name or URL (e.g. Starbucks or https://www.indeed.com/cmp/Starbucks). Use the name exactly as it appears in the company's indeed.com/cmp/ address."""
    cursor: NotRequired[str]
    """Pagination cursor: pass the previous response's nextCursor; omit for the first page."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class IndeedJobInput(TypedDict, total=False):
    """Input for Indeed Job."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    url: Required[str]
    """Indeed job URL (e.g. https://www.indeed.com/viewjob?jk=bc4459db04a126de, or a search page URL carrying vjk=bc4459db04a126de) or the bare 16-character job key."""


class IndeedJobsInput(TypedDict, total=False):
    """Input for Indeed Jobs."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    country: NotRequired[str]
    """Two-letter country site code (e.g. us, uk, de). Outside the US, salary may be null even when the Indeed listing shows pay. Default: us."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    limit: NotRequired[int]
    """Maximum number of results to return (1-100, default 20). Range: 1 to 100."""
    location: NotRequired[str]
    """City, state, zip, or 'remote'."""
    postedLimit: NotRequired[Literal["24h", "week"]]
    """Only return jobs posted within this window: 24h (past day) or week (past 7 days). Omit for all dates."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: Required[str]
    """Job search keywords (e.g. software engineer)."""
    requireFields: NotRequired[
        list[
            Literal[
                "admin2Code",
                "companyDescription",
                "companyRevenue",
                "companySize",
                "companyUrl",
                "companyWebsite",
                "discoveredUtc",
                "expired",
                "language",
                "latitude",
                "longitude",
                "rating",
                "reviewCount",
                "streetAddress",
            ]
            | str
        ]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `rating` or `streetAddress`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a listing that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class IndeedSalariesInput(TypedDict, total=False):
    """Input for Indeed Salaries."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    company: Required[str]
    """Indeed company page name or URL (e.g. Starbucks or https://www.indeed.com/cmp/Starbucks). Use the name exactly as it appears in the company's indeed.com/cmp/ address."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class IndeedCompanyData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    ceo_approval_percent: int | None = Field(
        default=None,
        alias="ceoApprovalPercent",
        description="Percent of reviewers who approve of the CEO, or null when Indeed shows none.",
    )
    ceo_name: str | None = Field(
        default=None,
        alias="ceoName",
        description="CEO name, or null when Indeed lists none or the source does not report it.",
    )
    description: str | None = Field(
        default=None,
        description="The company's description on Indeed, or null when there is none.",
    )
    founded: int | None = Field(
        default=None, description="Year founded, or null when Indeed lists none."
    )
    headquarters: str | None = Field(
        default=None,
        description="Headquarters location, or null when Indeed lists none.",
    )
    image: str | None = Field(
        default=None, description="Company logo URL, or null when there is none."
    )
    industry: str | None = Field(
        default=None, description="Industry, or null when Indeed lists none."
    )
    name: str = Field(
        description="Company name. Populated whenever the provider has data for the entity."
    )
    rating: float | None = Field(
        default=None,
        description="Overall Indeed rating out of 5, or null when the company has none.",
    )
    revenue: str | None = Field(
        default=None,
        description="Revenue band as Indeed words it, or null when Indeed lists none. Sources word the band differently.",
    )
    review_count: int | None = Field(
        default=None,
        alias="reviewCount",
        description="Number of Indeed reviews, or null when the company has none.",
    )
    size: str | None = Field(
        default=None,
        description='Employee count band as Indeed words it, for example "10,000+", or null when Indeed lists none.',
    )
    slug: str = Field(
        description="The company's Indeed page name, as in indeed.com/cmp/<slug>. Populated whenever the provider has data for the entity."
    )
    url: str = Field(
        description="Indeed company page URL. Populated whenever the provider has data for the entity."
    )
    website: str | None = Field(
        default=None, description="Company website, or null when Indeed lists none."
    )


class IndeedCompanyReviewsData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    items: list[IndeedCompanyReviewsItem] = Field(
        description="Reviews on this page, newest first. Populated whenever the provider has data for the entity."
    )
    next_cursor: str | None = Field(
        alias="nextCursor",
        description="Opaque cursor for the next page, or null when there are no more. Pass it back as cursor to continue.",
    )


class IndeedCompanyReviewsItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    cons: str | None = Field(
        default=None,
        description="What the reviewer disliked, or null when not given or the source does not report it.",
    )
    created_utc: float = Field(
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity.",
    )
    helpful_count: int | None = Field(
        default=None,
        alias="helpfulCount",
        description="Helpful votes on the review, or null when not given.",
    )
    id: str = Field(
        description="Indeed review id. Populated whenever the provider has data for the entity."
    )
    is_current_employee: bool | None = Field(
        default=None,
        alias="isCurrentEmployee",
        description="Whether the reviewer still works there, or null when not given.",
    )
    job_title: str | None = Field(
        default=None,
        alias="jobTitle",
        description="The reviewer's job title, or null when not given.",
    )
    location: str | None = Field(
        default=None, description="The reviewer's location, or null when not given."
    )
    pros: str | None = Field(
        default=None,
        description="What the reviewer liked, or null when not given or the source does not report it.",
    )
    rating: float = Field(
        description="Overall rating out of 5. Populated whenever the provider has data for the entity."
    )
    text: str = Field(
        description="Review text. Populated whenever the provider has data for the entity."
    )
    title: str = Field(
        description="Review headline. Populated whenever the provider has data for the entity."
    )
    url: str = Field(
        description="Indeed review URL. Populated whenever the provider has data for the entity."
    )


class IndeedJobData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    apply_url: str | None = Field(
        default=None,
        alias="applyUrl",
        description="URL that starts the application, or null when not given.",
    )
    benefits: list[str] | None = Field(
        default=None, description="Benefits listed on the posting, or null when none."
    )
    city: str | None = Field(default=None, description="City, or null when not given.")
    company: str | None = Field(
        default=None,
        description="Employer name, or null when the source does not report it.",
    )
    company_url: str | None = Field(
        default=None,
        alias="companyUrl",
        description="Indeed company page URL for the employer, or null when the employer has none.",
    )
    country: str | None = Field(
        default=None,
        description="ISO 3166-1 alpha-2 country code, or null when not given.",
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="When the job was posted. UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Null when not given.",
    )
    description: str | None = Field(
        default=None, description="Plain-text job description, or null when not given."
    )
    job_id: str = Field(
        alias="jobId",
        description="Indeed job key. Populated whenever the provider has data for the entity.",
    )
    job_types: list[str] | None = Field(
        default=None,
        alias="jobTypes",
        description="Employment types, for example Full-time or Part-time, or null when not given.",
    )
    location: str | None = Field(
        default=None,
        description="Job location as Indeed formats it, or null when not given.",
    )
    postal_code: str | None = Field(
        default=None,
        alias="postalCode",
        description="Postal code, or null when not given.",
    )
    remote: bool | None = Field(
        default=None, description="Whether the job is remote, or null when not given."
    )
    salary_currency: str | None = Field(
        default=None,
        alias="salaryCurrency",
        description="ISO 4217 currency code of the pay, or null when the listing shows no pay.",
    )
    salary_max: float | None = Field(
        default=None,
        alias="salaryMax",
        description="Highest pay in the posted range, or null when the listing shows no pay.",
    )
    salary_min: float | None = Field(
        default=None,
        alias="salaryMin",
        description="Lowest pay in the posted range, or null when the listing shows no pay.",
    )
    salary_unit: str | None = Field(
        default=None,
        alias="salaryUnit",
        description="Pay period: YEAR, MONTH, WEEK, DAY or HOUR, or null when the listing shows no pay.",
    )
    state: str | None = Field(
        default=None, description="State or region, or null when not given."
    )
    title: str = Field(
        description="Job title. Populated whenever the provider has data for the entity."
    )
    url: str = Field(
        description="Indeed job posting URL. Populated whenever the provider has data for the entity."
    )


class IndeedJobsData(BaseModel):
    items: list[IndeedJobsItem] = Field(
        description="Job listing records: title, employer, location, salary when available, job type, posting date, and description. Populated whenever the provider has data for the entity."
    )


class IndeedJobsItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    admin2_code: str | None = Field(
        default=None,
        alias="admin2Code",
        description="Second-level administrative division code (county) for the job location.",
    )
    apply_url: str | None = Field(
        default=None,
        alias="applyUrl",
        description="External URL that starts the application, usually the employer's own tracking system.",
    )
    city: str | None = None
    company: str | None = Field(
        default=None,
        description="Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    company_description: str | None = Field(
        default=None,
        alias="companyDescription",
        description="Short employer description as Indeed publishes it.",
    )
    company_revenue: str | None = Field(
        default=None,
        alias="companyRevenue",
        description="Employer revenue band as Indeed words it.",
    )
    company_size: str | None = Field(
        default=None,
        alias="companySize",
        description='Employer headcount band as Indeed words it (e.g. "501 to 1,000").',
    )
    company_url: str | None = Field(
        default=None,
        alias="companyUrl",
        description="Indeed company page URL for the employer.",
    )
    company_website: str | None = Field(
        default=None, alias="companyWebsite", description="Employer's own website."
    )
    country: str | None = None
    date_published: str | None = Field(
        default=None, alias="datePublished", description="ISO 8601 publish date."
    )
    description: str | None = Field(
        default=None, description="Plain-text job description."
    )
    discovered_utc: float | None = Field(
        default=None,
        alias="discoveredUtc",
        description="UTC epoch timestamp in seconds (Unix time) when the listing appeared on Indeed. Multiply by 1000 for a JS Date in milliseconds.",
    )
    expired: bool | None = None
    job_id: str = Field(
        alias="jobId",
        description="Indeed job key. Populated whenever the provider has data for the entity.",
    )
    language: str | None = Field(
        default=None, description="Language code of the posting, e.g. en."
    )
    latitude: float | None = Field(
        default=None, description="Latitude of the job location."
    )
    logo_url: str | None = Field(
        default=None, alias="logoUrl", description="Employer logo image URL."
    )
    longitude: float | None = Field(
        default=None, description="Longitude of the job location."
    )
    postal_code: str | None = Field(default=None, alias="postalCode")
    rating: float | None = Field(
        default=None, description="Employer star rating on Indeed."
    )
    review_count: int | None = Field(
        default=None,
        alias="reviewCount",
        description="Number of employer reviews on Indeed.",
    )
    salary_currency: str | None = Field(default=None, alias="salaryCurrency")
    salary_max: float | None = Field(
        default=None,
        alias="salaryMax",
        description="Outside the US, salary may be null even when the Indeed listing shows pay.",
    )
    salary_min: float | None = Field(
        default=None,
        alias="salaryMin",
        description="Outside the US, salary may be null even when the Indeed listing shows pay.",
    )
    salary_unit: str | None = Field(
        default=None,
        alias="salaryUnit",
        description="Salary period, e.g. YEAR or HOUR.",
    )
    state: str | None = None
    street_address: str | None = Field(
        default=None,
        alias="streetAddress",
        description="Street address of the job location.",
    )
    title: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    url: str = Field(
        description="Indeed job posting URL. Populated whenever the provider has data for the entity."
    )


class IndeedSalariesData(BaseModel):
    items: list[IndeedSalariesItem] = Field(
        description="Job titles with pay at the company, in Indeed's order. Populated whenever the provider has data for the entity."
    )


class IndeedSalariesItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    average_pay: float = Field(
        alias="averagePay",
        description="Average pay Indeed reports for the title at this company. Populated whenever the provider has data for the entity.",
    )
    currency: str = Field(
        description="ISO 4217 currency code of averagePay. Populated whenever the provider has data for the entity."
    )
    job_title: str = Field(
        alias="jobTitle",
        description="Job title. Populated whenever the provider has data for the entity.",
    )
    pay_period: str = Field(
        alias="payPeriod",
        description="Pay period of averagePay: YEAR, MONTH, WEEK, DAY or HOUR. Populated whenever the provider has data for the entity.",
    )
    report_count: int | None = Field(
        default=None,
        alias="reportCount",
        description="Number of salary reports behind the figure, or null when Indeed does not show it.",
    )
    url: str = Field(
        description="Indeed salary page for the title at this company. Populated whenever the provider has data for the entity."
    )


class IndeedNamespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AnyAPI") -> None:
        self._client = client

    def company(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[IndeedCompanyInput],
    ) -> RunResult[IndeedCompanyData]:
        """Indeed Company

        Fetch an Indeed company page by name or URL: rating and review count, CEO
        approval, size, revenue band, industry, headquarters, founding year and
        description.

        Example:
            res = client.indeed.company(company="Starbucks")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "indeed.company", dict(input), options
        )
        return parse_run_result(raw, IndeedCompanyData)

    def company_reviews(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[IndeedCompanyReviewsInput],
    ) -> RunResult[IndeedCompanyReviewsData]:
        """Indeed Company Reviews

        Fetch a page of Indeed employee reviews for a company by name or URL:
        headline, text, rating, date and the reviewer's role and location, newest
        first. Page with cursor.

        Example:
            res = client.indeed.company_reviews(company="Starbucks")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "indeed.company_reviews", dict(input), options
        )
        return parse_run_result(raw, IndeedCompanyReviewsData)

    def iter_company_reviews(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[IndeedCompanyReviewsInput],
    ) -> Paginator[IndeedCompanyReviewsItem, IndeedCompanyReviewsData]:
        """Iterate Indeed Company Reviews results, following pagination cursors.

        Yields validated `IndeedCompanyReviewsItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "indeed.company_reviews",
            dict(input),
            "items",
            item_model=IndeedCompanyReviewsItem,
            data_model=IndeedCompanyReviewsData,
            bare=False,
            options=options,
        )

    def job(
        self, *, options: RequestOptions | None = None, **input: Unpack[IndeedJobInput]
    ) -> RunResult[IndeedJobData]:
        """Indeed Job

        Fetch one Indeed job posting by URL or job key: title, employer, location,
        pay range, job types, benefits, apply link and the full description.

        Example:
            res = client.indeed.job(url="https://www.indeed.com/viewjob?jk=add966fffa952736")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "indeed.job", dict(input), options
        )
        return parse_run_result(raw, IndeedJobData)

    def jobs(
        self, *, options: RequestOptions | None = None, **input: Unpack[IndeedJobsInput]
    ) -> RunResult[IndeedJobsData]:
        """Indeed Jobs

        Search job listings on Indeed by keyword, location, and country: title,
        company, salary, and description, up to 100 jobs per call.

        Example:
            res = client.indeed.jobs(limit=3, location="Austin, TX", query="data analyst")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "indeed.jobs", dict(input), options
        )
        return parse_run_result(raw, IndeedJobsData)

    def salaries(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[IndeedSalariesInput],
    ) -> RunResult[IndeedSalariesData]:
        """Indeed Salaries

        Fetch the salaries Indeed reports at a company, by company name or URL:
        average pay per job title with its pay period, currency and number of
        reports.

        Example:
            res = client.indeed.salaries(company="Starbucks")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "indeed.salaries", dict(input), options
        )
        return parse_run_result(raw, IndeedSalariesData)


class AsyncIndeedNamespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AsyncAnyAPI") -> None:
        self._client = client

    async def company(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[IndeedCompanyInput],
    ) -> RunResult[IndeedCompanyData]:
        """Indeed Company

        Fetch an Indeed company page by name or URL: rating and review count, CEO
        approval, size, revenue band, industry, headquarters, founding year and
        description.

        Example:
            res = client.indeed.company(company="Starbucks")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "indeed.company", dict(input), options
        )
        return parse_run_result(raw, IndeedCompanyData)

    async def company_reviews(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[IndeedCompanyReviewsInput],
    ) -> RunResult[IndeedCompanyReviewsData]:
        """Indeed Company Reviews

        Fetch a page of Indeed employee reviews for a company by name or URL:
        headline, text, rating, date and the reviewer's role and location, newest
        first. Page with cursor.

        Example:
            res = client.indeed.company_reviews(company="Starbucks")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "indeed.company_reviews", dict(input), options
        )
        return parse_run_result(raw, IndeedCompanyReviewsData)

    def iter_company_reviews(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[IndeedCompanyReviewsInput],
    ) -> AsyncPaginator[IndeedCompanyReviewsItem, IndeedCompanyReviewsData]:
        """Iterate Indeed Company Reviews results, following pagination cursors.

        Yields validated `IndeedCompanyReviewsItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "indeed.company_reviews",
            dict(input),
            "items",
            item_model=IndeedCompanyReviewsItem,
            data_model=IndeedCompanyReviewsData,
            bare=False,
            options=options,
        )

    async def job(
        self, *, options: RequestOptions | None = None, **input: Unpack[IndeedJobInput]
    ) -> RunResult[IndeedJobData]:
        """Indeed Job

        Fetch one Indeed job posting by URL or job key: title, employer, location,
        pay range, job types, benefits, apply link and the full description.

        Example:
            res = client.indeed.job(url="https://www.indeed.com/viewjob?jk=add966fffa952736")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "indeed.job", dict(input), options
        )
        return parse_run_result(raw, IndeedJobData)

    async def jobs(
        self, *, options: RequestOptions | None = None, **input: Unpack[IndeedJobsInput]
    ) -> RunResult[IndeedJobsData]:
        """Indeed Jobs

        Search job listings on Indeed by keyword, location, and country: title,
        company, salary, and description, up to 100 jobs per call.

        Example:
            res = client.indeed.jobs(limit=3, location="Austin, TX", query="data analyst")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "indeed.jobs", dict(input), options
        )
        return parse_run_result(raw, IndeedJobsData)

    async def salaries(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[IndeedSalariesInput],
    ) -> RunResult[IndeedSalariesData]:
        """Indeed Salaries

        Fetch the salaries Indeed reports at a company, by company name or URL:
        average pay per job title with its pay period, currency and number of
        reports.

        Example:
            res = client.indeed.salaries(company="Starbucks")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "indeed.salaries", dict(input), options
        )
        return parse_run_result(raw, IndeedSalariesData)
