# Generated - do not edit. Regenerate with: pnpm generate
"""Generated namespace module for the workday platform."""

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


class WorkdayJobInput(TypedDict, total=False):
    """Input for Workday Job."""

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
    """The job posting's link on a Workday careers site, as Workday Jobs returns it in url, for example https://nvidia.wd5.myworkdayjobs.com/NVIDIAExternalCareerSite/job/US-MD-Remote/Senior-Account-Manager-Fed-Health_JR2031265. Links with a language segment such as /en-US/ also work; links on myworkdaysite.com are not supported."""


class WorkdayJobsInput(TypedDict, total=False):
    """Input for Workday Jobs."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Opaque pagination cursor from a previous response's nextCursor. Omit for the first page; pass it to fetch the next page of jobs."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    limit: NotRequired[int]
    """Jobs per page (1-20, default 20). Range: 1 to 20."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: NotRequired[str]
    """Keep only jobs matching these keywords, for example software. Omit for every open job."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    url: Required[str]
    """The company's Workday careers site link, for example https://nvidia.wd5.myworkdayjobs.com/NVIDIAExternalCareerSite or https://intel.wd1.myworkdayjobs.com/en-US/External. Links on myworkdaysite.com are not supported."""


class WorkdayWebSearchJobsInput(TypedDict, total=False):
    """Input for Workday Job Web Search."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    limit: NotRequired[int]
    """Maximum number of results to return (1-10, default 10). You are billed per result returned, so a lower limit costs less. Range: 1 to 10."""
    location: NotRequired[str]
    """Optional place to narrow the search: a city, state or country, or 'remote' (e.g. 'Texas'). It is matched as words in the posting, not as a strict filter."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: Required[str]
    """Job title or other words to look for in the posting (e.g. 'registered nurse')."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class WorkdayJobData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    company: str | None = Field(
        default=None,
        description='Hiring company or legal entity as the careers site names it, for example "Workday, Inc.", or null when not given.',
    )
    country: str | None = Field(
        default=None,
        description='Country of the primary location, for example "United States of America", or null when not given.',
    )
    description: str | None = Field(
        default=None,
        description="The full job description as plain text, or null when not given.",
    )
    employment_type: str | None = Field(
        default=None,
        alias="employmentType",
        description="Employment type, for example full_time, or null when not given.",
    )
    id: str = Field(
        description="The job's requisition id on the careers site, for example JR2031265, the same id Workday Jobs returns. Populated whenever the provider has data for the entity."
    )
    location: str | None = Field(
        default=None,
        description='Primary location as the careers site lists it, for example "US, CA, Santa Clara", or null when not given.',
    )
    locations: list[str] | None = Field(
        default=None,
        description="Every location the job is open in, primary first, or null when not given.",
    )
    posted_text: str | None = Field(
        default=None,
        alias="postedText",
        description='How long ago the job was posted, as the careers site words it, for example "Posted Today", or null when not given.',
    )
    posted_utc: float | None = Field(
        default=None,
        alias="postedUtc",
        description="UTC epoch timestamp in seconds (Unix time) of the day the job was posted (midnight UTC; the careers site gives only the date), or null when not given. Multiply by 1000 for a JS Date in milliseconds.",
    )
    remote: bool | None = Field(
        default=None,
        description="Whether the job is remote, or null when the careers site does not say.",
    )
    title: str = Field(
        description="Job title. Populated whenever the provider has data for the entity."
    )
    url: str = Field(
        description="Link to the job posting, where candidates apply. Populated whenever the provider has data for the entity."
    )
    workplace_type: str | None = Field(
        default=None,
        alias="workplaceType",
        description='Workplace arrangement as the careers site words it, for example "Flex", or null when not given.',
    )


class WorkdayJobsData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    items: list[WorkdayJobsItem] = Field(
        description="Open job postings on the careers site. Populated whenever the provider has data for the entity."
    )
    next_cursor: str | None = Field(
        default=None,
        alias="nextCursor",
        description="Opaque cursor for the next page of jobs, or null when there are no more. Pass it back as cursor to continue.",
    )


class WorkdayJobsItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    id: str = Field(
        description="The job's requisition id on the careers site, for example JR2031265. Populated whenever the provider has data for the entity."
    )
    location: str | None = Field(
        default=None,
        description='Location as the careers site lists it, for example "US, CA, Santa Clara", or a count such as "3 Locations" when the job has several.',
    )
    posted_text: str | None = Field(
        default=None,
        alias="postedText",
        description='How long ago the job was posted, as the careers site words it, for example "Posted Today" or "Posted Yesterday".',
    )
    title: str = Field(
        description="Job title. Populated whenever the provider has data for the entity."
    )
    url: str = Field(
        description="Link to the job posting, where candidates apply. Populated whenever the provider has data for the entity."
    )


class WorkdayWebSearchJobsData(BaseModel):
    items: list[WorkdayWebSearchJobsItem] = Field(
        description="Open jobs that match, in the order the search engine ranks them. Populated whenever the provider has data for the entity."
    )


class WorkdayWebSearchJobsItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    company: str | None = Field(
        default=None,
        description='Hiring company or legal entity as the careers site names it, for example "Workday, Inc.", or null when not given.',
    )
    country: str | None = Field(
        default=None,
        description='Country of the primary location, for example "United States of America", or null when not given.',
    )
    description: str | None = Field(
        default=None,
        description="The full job description as plain text, or null when not given.",
    )
    employment_type: str | None = Field(
        default=None,
        alias="employmentType",
        description="Employment type, for example full_time, or null when not given.",
    )
    id: str = Field(
        description="The job's requisition id on the careers site, for example JR2031265, the same id Workday Jobs returns. Populated whenever the provider has data for the entity."
    )
    location: str | None = Field(
        default=None,
        description='Primary location as the careers site lists it, for example "US, CA, Santa Clara", or null when not given.',
    )
    locations: list[str] | None = Field(
        default=None,
        description="Every location the job is open in, primary first, or null when not given.",
    )
    posted_text: str | None = Field(
        default=None,
        alias="postedText",
        description='How long ago the job was posted, as the careers site words it, for example "Posted Today", or null when not given.',
    )
    posted_utc: float | None = Field(
        default=None,
        alias="postedUtc",
        description="UTC epoch timestamp in seconds (Unix time) of the day the job was posted (midnight UTC; the careers site gives only the date), or null when not given. Multiply by 1000 for a JS Date in milliseconds.",
    )
    remote: bool | None = Field(
        default=None,
        description="Whether the job is remote, or null when the careers site does not say.",
    )
    title: str = Field(
        description="Job title. Populated whenever the provider has data for the entity."
    )
    url: str = Field(
        description="Link to the job posting, where candidates apply. Populated whenever the provider has data for the entity."
    )
    workplace_type: str | None = Field(
        default=None,
        alias="workplaceType",
        description='Workplace arrangement as the careers site words it, for example "Flex", or null when not given.',
    )


class WorkdayNamespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AnyAPI") -> None:
        self._client = client

    def job(
        self, *, options: RequestOptions | None = None, **input: Unpack[WorkdayJobInput]
    ) -> RunResult[WorkdayJobData]:
        """Workday Job

        Fetch one job posting from a company's Workday careers site by its link:
        title, company, every location, employment type, posting date and the full
        description.

        Example:
            res = client.workday.job(url="https://nvidia.wd5.myworkdayjobs.com/NVIDIAExternalCareerSite/job/US-MD-Remote/Senior-Account-Manager-Fed-Health_JR2031265")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "workday.job", dict(input), options
        )
        return parse_run_result(raw, WorkdayJobData)

    def jobs(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[WorkdayJobsInput],
    ) -> RunResult[WorkdayJobsData]:
        """Workday Jobs

        List the open job postings on one company's Workday careers site, with
        title, location, link and how long ago each was posted, up to 20 per page.

        Example:
            res = client.workday.jobs(limit=5, query="software", url="https://nvidia.wd5.myworkdayjobs.com/NVIDIAExternalCareerSite")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "workday.jobs", dict(input), options
        )
        return parse_run_result(raw, WorkdayJobsData)

    def iter_jobs(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[WorkdayJobsInput],
    ) -> Paginator[WorkdayJobsItem, WorkdayJobsData]:
        """Iterate Workday Jobs results, following pagination cursors.

        Yields validated `WorkdayJobsItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "workday.jobs",
            dict(input),
            "items",
            item_model=WorkdayJobsItem,
            data_model=WorkdayJobsData,
            bare=False,
            options=options,
        )

    def web_search_jobs(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[WorkdayWebSearchJobsInput],
    ) -> RunResult[WorkdayWebSearchJobsData]:
        """Workday Job Web Search

        Search open jobs across all companies that hire through Workday, by keyword
        and optional place; found through a web search, each job is then read on the
        company's careers site.

        Example:
            res = client.workday.web_search_jobs(limit=3, query="warehouse supervisor")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "workday.web_search_jobs", dict(input), options
        )
        return parse_run_result(raw, WorkdayWebSearchJobsData)


class AsyncWorkdayNamespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AsyncAnyAPI") -> None:
        self._client = client

    async def job(
        self, *, options: RequestOptions | None = None, **input: Unpack[WorkdayJobInput]
    ) -> RunResult[WorkdayJobData]:
        """Workday Job

        Fetch one job posting from a company's Workday careers site by its link:
        title, company, every location, employment type, posting date and the full
        description.

        Example:
            res = client.workday.job(url="https://nvidia.wd5.myworkdayjobs.com/NVIDIAExternalCareerSite/job/US-MD-Remote/Senior-Account-Manager-Fed-Health_JR2031265")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "workday.job", dict(input), options
        )
        return parse_run_result(raw, WorkdayJobData)

    async def jobs(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[WorkdayJobsInput],
    ) -> RunResult[WorkdayJobsData]:
        """Workday Jobs

        List the open job postings on one company's Workday careers site, with
        title, location, link and how long ago each was posted, up to 20 per page.

        Example:
            res = client.workday.jobs(limit=5, query="software", url="https://nvidia.wd5.myworkdayjobs.com/NVIDIAExternalCareerSite")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "workday.jobs", dict(input), options
        )
        return parse_run_result(raw, WorkdayJobsData)

    def iter_jobs(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[WorkdayJobsInput],
    ) -> AsyncPaginator[WorkdayJobsItem, WorkdayJobsData]:
        """Iterate Workday Jobs results, following pagination cursors.

        Yields validated `WorkdayJobsItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "workday.jobs",
            dict(input),
            "items",
            item_model=WorkdayJobsItem,
            data_model=WorkdayJobsData,
            bare=False,
            options=options,
        )

    async def web_search_jobs(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[WorkdayWebSearchJobsInput],
    ) -> RunResult[WorkdayWebSearchJobsData]:
        """Workday Job Web Search

        Search open jobs across all companies that hire through Workday, by keyword
        and optional place; found through a web search, each job is then read on the
        company's careers site.

        Example:
            res = client.workday.web_search_jobs(limit=3, query="warehouse supervisor")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "workday.web_search_jobs", dict(input), options
        )
        return parse_run_result(raw, WorkdayWebSearchJobsData)
