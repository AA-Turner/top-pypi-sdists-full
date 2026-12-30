# Generated - do not edit. Regenerate with: pnpm generate
"""Generated namespace module for the contact_enrichment platform."""

from __future__ import annotations

from typing import Literal, TYPE_CHECKING

from pydantic import BaseModel, ConfigDict, Field
from typing_extensions import NotRequired, Required, TypedDict, Unpack

from .._hydrate import parse_run_result
from ..types import RequestOptions, RunResult

if TYPE_CHECKING:
    from .._async_client import AsyncAnyAPI
    from .._client import AnyAPI


class ContactEnrichmentAviatoInput(TypedDict, total=False):
    """Input for Contact Enrichment - Aviato."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    linkedinUrl: NotRequired[str]
    """LinkedIn profile URL, e.g. https://www.linkedin.com/in/satyanadella."""
    personId: NotRequired[str]
    """Aviato person id, as any Aviato SKU's personId output returns it."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class ContactEnrichmentCrustdataV3Input(TypedDict, total=False):
    """Input for Contact Enrichment - Crustdata v3."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    email: NotRequired[str]
    """The person's business email address."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    linkedinUrl: NotRequired[str]
    """LinkedIn profile URL, e.g. https://www.linkedin.com/in/satyanadella. Send exactly one of linkedinUrl or email."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class ContactEnrichmentForagerInput(TypedDict, total=False):
    """Input for Contact Enrichment - Forager."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    linkedinUrl: Required[str]
    """LinkedIn profile URL, e.g. https://www.linkedin.com/in/satyanadella."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class ContactEnrichmentAviatoData(BaseModel):
    model_config = ConfigDict(extra="allow")

    emails: list[ContactEnrichmentAviatoEmail] | None = Field(
        description="Email addresses Aviato holds for the person."
    )


class ContactEnrichmentAviatoEmail(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    email: str | None = Field(description="Email address.")
    type_: str | None = Field(
        default=None, alias="type", description="work or personal."
    )


class ContactEnrichmentCrustdataV3Data(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    business_emails: list[ContactEnrichmentCrustdataV3BusinessEmail] | None = Field(
        default=None, alias="businessEmails", description="Work email addresses."
    )
    match_confidence: float | None = Field(
        default=None,
        alias="matchConfidence",
        description="Confidence from 0 to 1 that the returned person is the one asked for.",
    )
    person_id: str | None = Field(alias="personId", description="Crustdata person id.")
    personal_emails: list[ContactEnrichmentCrustdataV3PersonalEmail] | None = Field(
        default=None, alias="personalEmails", description="Personal email addresses."
    )
    phone_numbers: list[str] | None = Field(
        default=None,
        alias="phoneNumbers",
        description="Phone numbers, as Crustdata stores them.",
    )


class ContactEnrichmentCrustdataV3BusinessEmail(BaseModel):
    model_config = ConfigDict(extra="allow")

    email: str | None = Field(description="Email address.")
    status: str | None = Field(
        default=None, description="Deliverability status, e.g. deliverable or unknown."
    )


class ContactEnrichmentCrustdataV3PersonalEmail(BaseModel):
    model_config = ConfigDict(extra="allow")

    email: str | None = Field(description="Email address.")
    status: str | None = Field(
        default=None, description="Deliverability status, e.g. deliverable or unknown."
    )


class ContactEnrichmentForagerData(BaseModel):
    model_config = ConfigDict(extra="allow")

    emails: list[ContactEnrichmentForagerEmail] | None = Field(
        description="Personal email addresses Forager holds for the person."
    )


class ContactEnrichmentForagerEmail(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    email: str | None = Field(description="Email address.")
    type_: str | None = Field(
        default=None,
        alias="type",
        description="Kind of address. Forager labels every address here personal.",
    )
    validation_status: str | None = Field(
        default=None,
        alias="validationStatus",
        description="Forager's own check of the address: valid, risky, invalid or unknown.",
    )


class ContactEnrichmentNamespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AnyAPI") -> None:
        self._client = client

    def aviato(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[ContactEnrichmentAviatoInput],
    ) -> RunResult[ContactEnrichmentAviatoData]:
        """Contact Enrichment - Aviato

        Find one person's work and personal email addresses from a LinkedIn profile
        URL or an Aviato person id. Billed only when an email is found.

        Example:
            res = client.contact_enrichment.aviato(linkedinUrl="https://www.linkedin.com/in/your-contacts-profile")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "contact_enrichment.aviato", dict(input), options
        )
        return parse_run_result(raw, ContactEnrichmentAviatoData)

    def crustdata_v3(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[ContactEnrichmentCrustdataV3Input],
    ) -> RunResult[ContactEnrichmentCrustdataV3Data]:
        """Contact Enrichment - Crustdata v3

        Find one person's business emails, personal emails, and phone numbers from a
        LinkedIn profile URL or a business email, with a deliverability status on
        every email. Billed only when the person is found.

        Example:
            res = client.contact_enrichment.crustdata_v3(linkedinUrl="https://www.linkedin.com/in/your-contacts-profile")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "contact_enrichment.crustdata_v3", dict(input), options
        )
        return parse_run_result(raw, ContactEnrichmentCrustdataV3Data)

    def forager(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[ContactEnrichmentForagerInput],
    ) -> RunResult[ContactEnrichmentForagerData]:
        """Contact Enrichment - Forager

        Find one person's personal email addresses (Gmail, Outlook, iCloud and
        similar) from a LinkedIn profile URL, each with Forager's validation status.
        Billed only when an email is found.

        Example:
            res = client.contact_enrichment.forager(linkedinUrl="https://www.linkedin.com/in/your-contacts-profile")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "contact_enrichment.forager", dict(input), options
        )
        return parse_run_result(raw, ContactEnrichmentForagerData)


class AsyncContactEnrichmentNamespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AsyncAnyAPI") -> None:
        self._client = client

    async def aviato(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[ContactEnrichmentAviatoInput],
    ) -> RunResult[ContactEnrichmentAviatoData]:
        """Contact Enrichment - Aviato

        Find one person's work and personal email addresses from a LinkedIn profile
        URL or an Aviato person id. Billed only when an email is found.

        Example:
            res = client.contact_enrichment.aviato(linkedinUrl="https://www.linkedin.com/in/your-contacts-profile")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "contact_enrichment.aviato", dict(input), options
        )
        return parse_run_result(raw, ContactEnrichmentAviatoData)

    async def crustdata_v3(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[ContactEnrichmentCrustdataV3Input],
    ) -> RunResult[ContactEnrichmentCrustdataV3Data]:
        """Contact Enrichment - Crustdata v3

        Find one person's business emails, personal emails, and phone numbers from a
        LinkedIn profile URL or a business email, with a deliverability status on
        every email. Billed only when the person is found.

        Example:
            res = client.contact_enrichment.crustdata_v3(linkedinUrl="https://www.linkedin.com/in/your-contacts-profile")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "contact_enrichment.crustdata_v3", dict(input), options
        )
        return parse_run_result(raw, ContactEnrichmentCrustdataV3Data)

    async def forager(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[ContactEnrichmentForagerInput],
    ) -> RunResult[ContactEnrichmentForagerData]:
        """Contact Enrichment - Forager

        Find one person's personal email addresses (Gmail, Outlook, iCloud and
        similar) from a LinkedIn profile URL, each with Forager's validation status.
        Billed only when an email is found.

        Example:
            res = client.contact_enrichment.forager(linkedinUrl="https://www.linkedin.com/in/your-contacts-profile")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "contact_enrichment.forager", dict(input), options
        )
        return parse_run_result(raw, ContactEnrichmentForagerData)
