"""Customer-safe discovery models shared by the handwritten SDK methods."""

from __future__ import annotations

from typing import Annotated, Any, Literal, cast

from pydantic import BaseModel, ConfigDict, Field, field_validator


class RateOffer(BaseModel):
    """The per-unit USD price at each value of one input field, and how units are billed."""

    model_config = ConfigDict(
        extra="ignore", strict=True, populate_by_name=True, allow_inf_nan=False
    )

    field: str
    per_unit_usd: dict[str, Annotated[float, Field(ge=0)]] = Field(alias="perUnitUsd")
    billed_unit: str = Field(alias="billedUnit")
    billed_per_unit: int = Field(alias="billedPerUnit", ge=0)
    added_billed_units: int = Field(alias="addedBilledUnits", ge=0)


class FilePrice(BaseModel):
    """An alternative file charge; the call pays the lower of this and the offer's maximum."""

    model_config = ConfigDict(
        extra="ignore", strict=True, populate_by_name=True, allow_inf_nan=False
    )

    base_usd: float = Field(alias="baseUsd", ge=0)
    per_gb_usd: float = Field(alias="perGbUsd", ge=0)


class FlatPricingOffer(BaseModel):
    """A fixed, per-request discovery offer."""

    model_config = ConfigDict(
        extra="ignore", strict=True, populate_by_name=True, allow_inf_nan=False
    )

    model: Literal["flat"]
    unit: Literal["request"]
    #: USD billed for ONE request.
    max_usd: float = Field(alias="maxUsd", ge=0)
    #: The same maximum quoted per 1,000 requests, read from the gateway as published.
    max_per1k_usd: float = Field(alias="maxPer1kUsd", ge=0)
    file_price: FilePrice | None = Field(default=None, alias="filePrice")


class LinearPricingOffer(BaseModel):
    """A capped base-plus-unit discovery offer."""

    model_config = ConfigDict(
        extra="ignore", strict=True, populate_by_name=True, allow_inf_nan=False
    )

    model: Literal["linear"]
    unit: str = Field(min_length=1)
    base_usd: float = Field(alias="baseUsd", ge=0)
    per_unit_usd: float = Field(alias="perUnitUsd", ge=0)
    #: USD billed for ONE request at the cap.
    max_usd: float = Field(alias="maxUsd", ge=0)
    #: The same maximum quoted per 1,000 requests, read from the gateway as published.
    max_per1k_usd: float = Field(alias="maxPer1kUsd", ge=0)
    rates: RateOffer | None = None
    file_price: FilePrice | None = Field(default=None, alias="filePrice")


PricingOffer = Annotated[
    FlatPricingOffer | LinearPricingOffer, Field(discriminator="model")
]


class DiscoveryPricing(BaseModel):
    model_config = ConfigDict(
        extra="ignore", strict=True, populate_by_name=True, allow_inf_nan=False
    )

    from_offer: PricingOffer = Field(alias="from")
    failover_max_usd: float = Field(alias="failoverMaxUsd", ge=0)
    #: The failover ceiling per 1,000 requests, read from the gateway as published.
    failover_max_per1k_usd: float = Field(alias="failoverMaxPer1kUsd", ge=0)


class DiscoveryExecution(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True)

    mode: Literal["sync", "durable"]


class DiscoverySource(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True, populate_by_name=True)

    id: str
    name: str
    kind: Literal["anonymous", "brand"]
    artwork_key: str = Field(alias="artworkKey")


class LaneHealth(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True, populate_by_name=True)

    window: str
    uptime_pct: float = Field(alias="uptimePct", ge=0, le=100)
    latency_p50_ms: int = Field(alias="latencyP50Ms", ge=0)
    uptime_sample: int = Field(alias="uptimeSample", ge=0)
    latency_sample: int = Field(alias="latencySample", ge=0)
    requests: int = Field(ge=0)
    served_requests: int = Field(alias="servedRequests", ge=0)


class FieldFill(BaseModel):
    """One field's count: records served while it was in the schema, and how many filled it."""

    model_config = ConfigDict(extra="ignore", strict=True)

    field: str
    records: int = Field(ge=0)
    filled: int = Field(ge=0)


class SourceFills(BaseModel):
    """What one source returned to customers over a trailing window, per field.

    Detail only (``describe``). A field is filled when present and not null, "", [] or {};
    0 and false fill. ``since`` is the observation start, a UTC day as YYYY-MM-DD.
    """

    model_config = ConfigDict(extra="ignore", strict=True)

    window: str
    since: str
    unit: str
    records: int = Field(ge=0)
    fields: list[FieldFill]


ObservedCapabilityName = Literal["redirect_links", "page_depth"]
_KNOWN_CAPABILITIES = frozenset(("redirect_links", "page_depth"))


class ObservedCapability(BaseModel):
    """One capability's count on a source: ``attempts`` answers seen, ``matched`` showing it.

    ``redirect_links``: matched answers held a Google redirect link in place of the
    destination (only answers with at least one result count). ``page_depth``: ``bucket``
    is the page asked for ("1", "2-5", "6-10", "11-30", "31+"), matched answers were found
    with at least one record, and ``condition`` names input conditions that held, such as
    "has_site_operator" for a query with a ``site:`` operator.
    """

    model_config = ConfigDict(extra="ignore", strict=True)

    capability: ObservedCapabilityName
    condition: str | None = None
    bucket: str | None = None
    attempts: int = Field(ge=0)
    matched: int = Field(ge=0)


def _is_known_or_invalid(item: object) -> bool:
    """Keep known capabilities, and malformed entries so validation rejects them."""
    if not isinstance(item, dict):
        return True
    name = cast("dict[str, object]", item).get("capability")
    return not isinstance(name, str) or name in _KNOWN_CAPABILITIES


class SourceObserved(BaseModel):
    """Measured capabilities of one source over a trailing window. Detail only (``describe``).

    Capability names this SDK does not know are dropped, so new measurements need no release.
    """

    model_config = ConfigDict(extra="ignore", strict=True)

    window: str
    since: str
    capabilities: list[ObservedCapability]

    @field_validator("capabilities", mode="before")
    @classmethod
    def _drop_unknown(cls, value: object) -> object:
        if not isinstance(value, list):
            return value
        return [item for item in cast("list[object]", value) if _is_known_or_invalid(item)]


class DiscoveryLane(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True, populate_by_name=True)

    pricing: PricingOffer
    source: DiscoverySource
    health: LaneHealth | None = None
    #: Detail-only measured per-field fill counts; None when absent.
    fills: SourceFills | None = None
    #: Detail-only measured capabilities; None when absent.
    observed: SourceObserved | None = None


class DiscoveryLatency(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True, populate_by_name=True)

    window: str
    p50_ms: int = Field(alias="p50Ms", ge=0)
    p95_ms: int = Field(alias="p95Ms", ge=0)
    p99_ms: int = Field(alias="p99Ms", ge=0)
    sample: int = Field(ge=1)
    basis: Literal["service_time_excludes_caller_requested_delay"]


class CatalogEntry(BaseModel):
    """One customer-safe API returned by ``catalog`` or ``describe``."""

    model_config = ConfigDict(extra="ignore", strict=True, populate_by_name=True)

    id: str
    slug: str
    name: str
    category: str
    description: str
    method: Literal["POST"]
    path: str = Field(min_length=2, pattern=r"^/[^/]")
    execution: DiscoveryExecution
    provider: Literal["AnyAPI"]
    pricing: DiscoveryPricing
    lanes: list[DiscoveryLane]
    heavy: bool = False
    try_eligible: bool = Field(alias="tryEligible")
    try_max_items: int | None = Field(default=None, alias="tryMaxItems", ge=1)
    failover: bool | None = None
    excludes_caller_delay: bool | None = Field(
        default=None, alias="excludesCallerDelay"
    )
    input_schema: dict[str, Any] | None = Field(default=None, alias="inputSchema")
    output_schema: dict[str, Any] | None = Field(default=None, alias="outputSchema")
    latency: DiscoveryLatency | None = None


class HighlightField(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True)

    path: str
    type: str
    why: str | None = None


class CatalogSearchResult(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True, populate_by_name=True)

    slug: str
    platform_id: str = Field(alias="platformId")
    name: str
    description: str
    category: str
    method: Literal["POST"]
    path: str = Field(min_length=2, pattern=r"^/[^/]")
    execution: DiscoveryExecution
    provider: Literal["AnyAPI"]
    pricing: DiscoveryPricing
    try_max_items: int | None = Field(default=None, alias="tryMaxItems", ge=1)
    failover: bool
    excludes_caller_delay: bool | None = Field(
        default=None, alias="excludesCallerDelay"
    )
    relevance: float = Field(gt=0, le=1)
    highlight_fields: list[HighlightField] | None = Field(
        default=None, alias="highlightFields"
    )


class CatalogSearchResults(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True)

    results: list[CatalogSearchResult]
    total: int = Field(ge=0)
    ranking: Literal["semantic", "keyword"]
