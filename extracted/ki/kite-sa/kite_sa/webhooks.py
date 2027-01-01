"""Verify and parse webhook deliveries. Standard library only.

    from kite_sa.webhooks import SIGNATURE_HEADER, WebhookError, parse_event

    try:
        event = parse_event(request.headers[SIGNATURE_HEADER], raw_body, secret)
    except WebhookError:
        abort(400)  # log the error's reason, never send it back
    if event["type"] == "listing.created":
        ...

Pass the raw body exactly as received, before any JSON parsing.
``verify_signature`` checks the signature alone.
"""

from __future__ import annotations

import hashlib
import hmac
import math
import time
from dataclasses import dataclass
import json
from typing import Any, Dict, List, Literal, Optional, Sequence, TypedDict, Union

__all__ = [
    "SIGNATURE_HEADER",
    "TOLERANCE_SECONDS",
    "WEBHOOK_EVENT_TYPES",
    "VerifyResult",
    "WebhookError",
    "WebhookEvent",
    "WebhookEventType",
    "WebhookListingData",
    "WebhookPriceChangedListingData",
    "WebhookUpdatedListingData",
    "ListingCreatedEvent",
    "ListingPriceChangedEvent",
    "ListingUpdatedEvent",
    "ListingDelistedEvent",
    "ListingRelistedEvent",
    "parse_event",
    "verify_signature",
]

#: Header Kite signs each delivery with. Deliveries also carry the deprecated
#: ``Darak-Signature`` with the same value; either verifies.
SIGNATURE_HEADER = "Kite-Signature"
#: How old a signature may be, in seconds, before it is rejected.
TOLERANCE_SECONDS = 300


@dataclass(frozen=True)
class VerifyResult:
    valid: bool
    #: "malformed", "no_match" or "too_old"; for your logs, never for the sender.
    reason: Optional[str] = None

    def __bool__(self) -> bool:
        return self.valid


def verify_signature(
    header: Optional[str],
    body: Union[str, bytes],
    secret: Union[str, Sequence[str]],
    *,
    tolerance_seconds: float = TOLERANCE_SECONDS,
    now: Optional[float] = None,
) -> VerifyResult:
    """Checks a ``Kite-Signature`` header (``t=<unix>,v1=<hex>``) against the raw body.

    The signature is HMAC-SHA256 of ``f"{t}.{body}"`` under the endpoint's
    signing secret, compared in constant time. ``secret`` may be a list so a
    rotation can overlap: the old secret keeps verifying until the deploy
    carrying the new one is through. During a rotation overlap the header has a
    ``v1`` entry per live secret; the signature is valid if any of them matches.
    """
    if not header:
        return VerifyResult(False, "malformed")
    parts = {}
    # After a secret rotation the header carries one ``v1`` per live secret
    # (new first) until the overlap ends; any of them may match.
    v1s = []
    for piece in header.split(","):
        key, sep, value = piece.strip().partition("=")
        if not sep:
            continue
        if key == "v1":
            if value:
                v1s.append(value)
        else:
            parts.setdefault(key, value)
    try:
        t = int(parts["t"])
    except (KeyError, ValueError):
        return VerifyResult(False, "malformed")
    if not v1s:
        return VerifyResult(False, "malformed")

    # Age first and independently of the secret: a genuine but stale signature
    # is a replay, not an authentication failure.
    current = time.time() if now is None else now
    if not math.isfinite(current) or abs(current - t) > tolerance_seconds:
        return VerifyResult(False, "too_old")

    payload = body.encode() if isinstance(body, str) else body
    signed = f"{t}.".encode() + payload
    secrets = [secret] if isinstance(secret, str) else list(secret)
    for s in secrets:
        expected = hmac.new(s.encode(), signed, hashlib.sha256).hexdigest()
        if any(hmac.compare_digest(expected.encode(), v1.encode()) for v1 in v1s):
            return VerifyResult(True)
    return VerifyResult(False, "no_match")


# Event types. These mirror the ``webhooks`` section of the API's OpenAPI
# document (the ``Webhook*`` component schemas); tests/test_webhooks.py fails if
# they drift from it.

WebhookEventType = Literal[
    "listing.created",
    "listing.price_changed",
    "listing.updated",
    "listing.delisted",
    "listing.relisted",
    "project.created",
    "project.licence_issued",
    "project.status_changed",
    "project.price_changed",
    "project.sold_out",
    "project.handover_changed",
    "project.withdrawn_from_sale",
    "project.returned_to_sale",
    "registered_deals.quarter_published",
    "registered_rents.quarter_published",
    "property_index.release_published",
]
WEBHOOK_EVENT_TYPES = (
    "listing.created",
    "listing.price_changed",
    "listing.updated",
    "listing.delisted",
    "listing.relisted",
    "project.created",
    "project.licence_issued",
    "project.status_changed",
    "project.price_changed",
    "project.sold_out",
    "project.handover_changed",
    "project.withdrawn_from_sale",
    "project.returned_to_sale",
    "registered_deals.quarter_published",
    "registered_rents.quarter_published",
    "property_index.release_published",
)


class WebhookListingData(TypedDict):
    """The listing as it stands when the event is built. Prices are SAR; a rent is per year."""

    listing_id: int
    city: Optional[str]
    neighborhood_en: Optional[str]
    neighborhood_ar: Optional[str]
    listing_type: Optional[str]
    listing_category: Optional[str]
    property_type: Optional[str]
    price_yearly_sar: Optional[float]
    price_as_posted_sar: Optional[float]
    rent_frequency: Optional[str]
    bedrooms: Optional[float]
    bathrooms: Optional[float]
    area_sqm: Optional[float]
    lat: Optional[float]
    lng: Optional[float]
    url: str


class WebhookPriceChangedListingData(WebhookListingData):
    previous_price_yearly_sar: Optional[float]


class WebhookUpdatedListingData(WebhookListingData):
    changed_fields: List[str]
    previous_attributes: Dict[str, Any]


class WebhookProjectTown(TypedDict):
    slug: str
    name_en: str
    name_ar: str


class WebhookProjectData(TypedDict):
    """The project as the API serves it when the event is built, and the source the change was seen on."""

    project_id: int
    name_ar: Optional[str]
    name_en: Optional[str]
    developer: Optional[str]
    city: Optional[str]
    town: Optional[WebhookProjectTown]
    neighborhood_en: Optional[str]
    neighborhood_ar: Optional[str]
    occurred_on: str
    source: str
    url: Optional[str]


class WebhookProjectLicence(TypedDict):
    number: str
    valid_from: Optional[str]
    valid_to: Optional[str]


class WebhookProjectPreviousLicence(TypedDict):
    number: str
    valid_to: Optional[str]


class WebhookProjectLicenceData(WebhookProjectData):
    licence: WebhookProjectLicence
    renewal: bool
    previous_licence: Optional[WebhookProjectPreviousLicence]


class WebhookProjectStatusData(WebhookProjectData):
    status: str
    previous_status: str


class WebhookProjectPriceData(WebhookProjectData):
    starting_price_sar: int
    previous_starting_price_sar: int
    change_pct: float


class WebhookProjectSoldOutData(WebhookProjectData):
    via: Literal["status", "available_units"]
    previous_available_units: Optional[float]


class WebhookProjectHandoverData(WebhookProjectData):
    handover_date: str
    previous_handover_date: str
    slip_days: int


class WebhookProjectWithdrawnData(WebhookProjectData):
    previous_available_units: Optional[float]
    booked_change: Optional[float]


class WebhookProjectReturnedData(WebhookProjectData):
    available_units: int


class _WebhookQuarterData(TypedDict):
    city: str
    city_name_en: str
    city_name_ar: str
    quarter: str
    period_start: str
    period_end: str


class WebhookRegisteredDealsQuarterData(_WebhookQuarterData):
    """The city and the quarter of registered deals now served for it."""

    dataset: Literal["moj_transactions"]
    deals: int


class WebhookRegisteredRentsQuarterData(_WebhookQuarterData):
    """The city and the quarter of registered rents now served for it."""

    dataset: Literal["rega_rent_index"]
    contracts: int
    neighborhoods: int


class WebhookPropertyIndexReleaseData(TypedDict):
    """The published release, as GET /market/property-index describes it."""

    release: str
    revision: int
    published_at: str
    methodology_version: str
    headline: Optional[str]
    revision_note: Optional[str]
    url: str


# ``test`` is present (and True) only on test events, hence total=False bases.
class _TestFlag(TypedDict, total=False):
    test: Literal[True]


class ListingCreatedEvent(_TestFlag):
    id: str
    type: Literal["listing.created"]
    created: str
    data: WebhookListingData


class ListingPriceChangedEvent(_TestFlag):
    id: str
    type: Literal["listing.price_changed"]
    created: str
    data: WebhookPriceChangedListingData


class ListingUpdatedEvent(_TestFlag):
    id: str
    type: Literal["listing.updated"]
    created: str
    data: WebhookUpdatedListingData


class ListingDelistedEvent(_TestFlag):
    id: str
    type: Literal["listing.delisted"]
    created: str
    data: WebhookListingData


class ListingRelistedEvent(_TestFlag):
    id: str
    type: Literal["listing.relisted"]
    created: str
    data: WebhookListingData


class ProjectCreatedEvent(_TestFlag):
    id: str
    type: Literal["project.created"]
    created: str
    data: WebhookProjectData


class ProjectLicenceIssuedEvent(_TestFlag):
    id: str
    type: Literal["project.licence_issued"]
    created: str
    data: WebhookProjectLicenceData


class ProjectStatusChangedEvent(_TestFlag):
    id: str
    type: Literal["project.status_changed"]
    created: str
    data: WebhookProjectStatusData


class ProjectPriceChangedEvent(_TestFlag):
    id: str
    type: Literal["project.price_changed"]
    created: str
    data: WebhookProjectPriceData


class ProjectSoldOutEvent(_TestFlag):
    id: str
    type: Literal["project.sold_out"]
    created: str
    data: WebhookProjectSoldOutData


class ProjectHandoverChangedEvent(_TestFlag):
    id: str
    type: Literal["project.handover_changed"]
    created: str
    data: WebhookProjectHandoverData


class ProjectWithdrawnFromSaleEvent(_TestFlag):
    id: str
    type: Literal["project.withdrawn_from_sale"]
    created: str
    data: WebhookProjectWithdrawnData


class ProjectReturnedToSaleEvent(_TestFlag):
    id: str
    type: Literal["project.returned_to_sale"]
    created: str
    data: WebhookProjectReturnedData


class RegisteredDealsQuarterPublishedEvent(_TestFlag):
    id: str
    type: Literal["registered_deals.quarter_published"]
    created: str
    data: WebhookRegisteredDealsQuarterData


class RegisteredRentsQuarterPublishedEvent(_TestFlag):
    id: str
    type: Literal["registered_rents.quarter_published"]
    created: str
    data: WebhookRegisteredRentsQuarterData


class PropertyIndexReleasePublishedEvent(_TestFlag):
    id: str
    type: Literal["property_index.release_published"]
    created: str
    data: WebhookPropertyIndexReleaseData


WebhookEvent = Union[
    ListingCreatedEvent,
    ListingPriceChangedEvent,
    ListingUpdatedEvent,
    ListingDelistedEvent,
    ListingRelistedEvent,
    ProjectCreatedEvent,
    ProjectLicenceIssuedEvent,
    ProjectStatusChangedEvent,
    ProjectPriceChangedEvent,
    ProjectSoldOutEvent,
    ProjectHandoverChangedEvent,
    ProjectWithdrawnFromSaleEvent,
    ProjectReturnedToSaleEvent,
    RegisteredDealsQuarterPublishedEvent,
    RegisteredRentsQuarterPublishedEvent,
    PropertyIndexReleasePublishedEvent,
]


class WebhookError(ValueError):
    """A delivery that failed verification or isn't an event this SDK knows.

    ``reason`` is ``"malformed"``, ``"no_match"``, ``"too_old"``, ``"invalid_json"``
    or ``"unknown_type"``: for your logs, never for the sender.
    """

    def __init__(self, reason: str, message: str) -> None:
        super().__init__(message)
        self.reason = reason


def parse_event(
    header: Optional[str],
    body: Union[str, bytes],
    secret: Union[str, Sequence[str]],
    *,
    tolerance_seconds: float = TOLERANCE_SECONDS,
    now: Optional[float] = None,
) -> WebhookEvent:
    """Verifies a delivery with ``verify_signature`` and returns its parsed event.

    Raises ``WebhookError`` when the signature doesn't verify, the body isn't a
    JSON object, or its ``type`` is not one of ``WEBHOOK_EVENT_TYPES`` (a newer
    event type than this SDK knows: answer 2xx and ignore it, or upgrade). Test
    events carry ``"test": True``; deduplicate on ``event["id"]``, which is the
    ``Kite-Event-Id`` header.
    """
    result = verify_signature(header, body, secret, tolerance_seconds=tolerance_seconds, now=now)
    if not result:
        raise WebhookError(result.reason or "no_match", f"Invalid webhook signature ({result.reason}).")
    try:
        event = json.loads(body)
    except ValueError as e:
        raise WebhookError("invalid_json", "Webhook body is not valid JSON.") from e
    if not isinstance(event, dict) or not isinstance(event.get("data"), dict):
        raise WebhookError("invalid_json", "Webhook body is not an event object.")
    if event.get("type") not in WEBHOOK_EVENT_TYPES:
        raise WebhookError("unknown_type", f"Unknown webhook event type: {event.get('type')!r}.")
    return event  # type: ignore[return-value]
