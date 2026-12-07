from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_billing_mode import MarketplaceBillingMode
from ..models.marketplace_purchase_asset_kind import MarketplacePurchaseAssetKind
from ..models.marketplace_sale_state import MarketplaceSaleState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.marketplace_link_guarantee import MarketplaceLinkGuarantee
    from ..models.marketplace_purchase_guarantee_type_0 import MarketplacePurchaseGuaranteeType0


T = TypeVar("T", bound="MarketplacePurchase")


@_attrs_define
class MarketplacePurchase:
    """One purchase, as the BUYER sees it. It carries no commission figure — to a buyer the price is the price, and what
    the platform takes from the seller is the seller's deal, not theirs.

        Attributes:
            id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
            state (MarketplaceSaleState): Where one purchased package is in its life. The terminal state is `accepted`, not
                `delivered`: delivery is the vendor's claim, acceptance is the buyer's act, and it is acceptance that ends the
                refund window and releases the money.
            listing_id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
            listing_title (str):
            package_name (str):
            amount_minor (int):
            currency (str): ISO 4217 currency code (money is minor units + this code). Example: USD.
            listed_amount_minor (int | Unset): the listed price (minor units of `listed_currency`). Equal to `amount_minor`
                unless the buyer was charged in EUR/GBP; `amount_minor`/`currency` are always what the buyer was charged.
            listed_currency (str | Unset):
            package_description (str | Unset):
            vendor_display_name (str | Unset): Always "Zinn Digital®" (merchant of record). The vendor's own name is never
                sent on a public or buyer-facing marketplace payload (owner, s1014 MKTPLACE-r1, 2026-10-31).
            asset_kind (MarketplacePurchaseAssetKind | Unset): "domain" when the buyer bought a domain (the listing type is
                the domain type), so the purchase is labelled as a domain rather than by a package name; null otherwise.
            delivery_days (int | Unset):
            revisions_included (int | Unset):
            guarantee (MarketplacePurchaseGuaranteeType0 | None | Unset): The free replacement guarantee frozen on this link
                sale ([A282]); null when not a link sale.
            revision_count (int | Unset):
            link_guarantee (MarketplaceLinkGuarantee | None | Unset): The watched page of a guaranteed link sale ([A283]);
                null before delivery or when not watched.
            billing_mode (MarketplaceBillingMode | Unset): How an offer is charged. A property of the OFFER, chosen by the
                seller from what the listing type permits — a $200 one-off audit and $150/month of link building sit side by
                side on one Zinn®. Some types genuinely cannot recur (a domain sale), which is why the type holds the permitted
                set.
            billing_interval (None | str | Unset):
            period_index (int | Unset): 0 for a one-time sale and a subscription's first period; one per renewal.
            auto_accepts (bool | Unset): Read this BEFORE `accept_by`. A null `accept_by` means two completely different
                things — not delivered yet, or this type never auto-accepts at all (an asset sale releasing on a handover
                checklist) — and a UI that inferred "no deadline" from the null date would be wrong in both directions.
            auto_accept_days (int | None | Unset):
            accept_by (datetime.datetime | None | Unset): When this purchase auto-accepts if the buyer does nothing.
            delivered_at (datetime.datetime | None | Unset):
            accepted_at (datetime.datetime | None | Unset):
            accepted_automatically (bool | Unset): Whether the timer accepted this rather than the buyer. It does NOT change
                the outcome — auto-accept has the same finality as the button, which is why the buyer must be warned before it
                fires rather than told after.
            last_revision_reason (str | Unset):
            last_revision_at (datetime.datetime | None | Unset):
            order_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            created_at (datetime.datetime | Unset):
    """

    id: UUID
    state: MarketplaceSaleState
    listing_id: UUID
    listing_title: str
    package_name: str
    amount_minor: int
    currency: str
    listed_amount_minor: int | Unset = UNSET
    listed_currency: str | Unset = UNSET
    package_description: str | Unset = UNSET
    vendor_display_name: str | Unset = UNSET
    asset_kind: MarketplacePurchaseAssetKind | Unset = UNSET
    delivery_days: int | Unset = UNSET
    revisions_included: int | Unset = UNSET
    guarantee: MarketplacePurchaseGuaranteeType0 | None | Unset = UNSET
    revision_count: int | Unset = UNSET
    link_guarantee: MarketplaceLinkGuarantee | None | Unset = UNSET
    billing_mode: MarketplaceBillingMode | Unset = UNSET
    billing_interval: None | str | Unset = UNSET
    period_index: int | Unset = UNSET
    auto_accepts: bool | Unset = UNSET
    auto_accept_days: int | None | Unset = UNSET
    accept_by: datetime.datetime | None | Unset = UNSET
    delivered_at: datetime.datetime | None | Unset = UNSET
    accepted_at: datetime.datetime | None | Unset = UNSET
    accepted_automatically: bool | Unset = UNSET
    last_revision_reason: str | Unset = UNSET
    last_revision_at: datetime.datetime | None | Unset = UNSET
    order_id: UUID | Unset = UNSET
    created_at: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.marketplace_link_guarantee import MarketplaceLinkGuarantee  # noqa: PLC0415
        from ..models.marketplace_purchase_guarantee_type_0 import MarketplacePurchaseGuaranteeType0  # noqa: PLC0415

        id = str(self.id)

        state = self.state.value

        listing_id = str(self.listing_id)

        listing_title = self.listing_title

        package_name = self.package_name

        amount_minor = self.amount_minor

        currency = self.currency

        listed_amount_minor = self.listed_amount_minor

        listed_currency = self.listed_currency

        package_description = self.package_description

        vendor_display_name = self.vendor_display_name

        asset_kind: str | Unset = UNSET
        if not isinstance(self.asset_kind, Unset):
            asset_kind = self.asset_kind.value

        delivery_days = self.delivery_days

        revisions_included = self.revisions_included

        guarantee: dict[str, Any] | None | Unset
        if isinstance(self.guarantee, Unset):
            guarantee = UNSET
        elif isinstance(self.guarantee, MarketplacePurchaseGuaranteeType0):
            guarantee = self.guarantee.to_dict()
        else:
            guarantee = self.guarantee

        revision_count = self.revision_count

        link_guarantee: dict[str, Any] | None | Unset
        if isinstance(self.link_guarantee, Unset):
            link_guarantee = UNSET
        elif isinstance(self.link_guarantee, MarketplaceLinkGuarantee):
            link_guarantee = self.link_guarantee.to_dict()
        else:
            link_guarantee = self.link_guarantee

        billing_mode: str | Unset = UNSET
        if not isinstance(self.billing_mode, Unset):
            billing_mode = self.billing_mode.value

        billing_interval: None | str | Unset
        if isinstance(self.billing_interval, Unset):
            billing_interval = UNSET
        else:
            billing_interval = self.billing_interval

        period_index = self.period_index

        auto_accepts = self.auto_accepts

        auto_accept_days: int | None | Unset
        if isinstance(self.auto_accept_days, Unset):
            auto_accept_days = UNSET
        else:
            auto_accept_days = self.auto_accept_days

        accept_by: None | str | Unset
        if isinstance(self.accept_by, Unset):
            accept_by = UNSET
        elif isinstance(self.accept_by, datetime.datetime):
            accept_by = self.accept_by.isoformat()
        else:
            accept_by = self.accept_by

        delivered_at: None | str | Unset
        if isinstance(self.delivered_at, Unset):
            delivered_at = UNSET
        elif isinstance(self.delivered_at, datetime.datetime):
            delivered_at = self.delivered_at.isoformat()
        else:
            delivered_at = self.delivered_at

        accepted_at: None | str | Unset
        if isinstance(self.accepted_at, Unset):
            accepted_at = UNSET
        elif isinstance(self.accepted_at, datetime.datetime):
            accepted_at = self.accepted_at.isoformat()
        else:
            accepted_at = self.accepted_at

        accepted_automatically = self.accepted_automatically

        last_revision_reason = self.last_revision_reason

        last_revision_at: None | str | Unset
        if isinstance(self.last_revision_at, Unset):
            last_revision_at = UNSET
        elif isinstance(self.last_revision_at, datetime.datetime):
            last_revision_at = self.last_revision_at.isoformat()
        else:
            last_revision_at = self.last_revision_at

        order_id: str | Unset = UNSET
        if not isinstance(self.order_id, Unset):
            order_id = str(self.order_id)

        created_at: str | Unset = UNSET
        if not isinstance(self.created_at, Unset):
            created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "state": state,
                "listing_id": listing_id,
                "listing_title": listing_title,
                "package_name": package_name,
                "amount_minor": amount_minor,
                "currency": currency,
            }
        )
        if listed_amount_minor is not UNSET:
            field_dict["listed_amount_minor"] = listed_amount_minor
        if listed_currency is not UNSET:
            field_dict["listed_currency"] = listed_currency
        if package_description is not UNSET:
            field_dict["package_description"] = package_description
        if vendor_display_name is not UNSET:
            field_dict["vendor_display_name"] = vendor_display_name
        if asset_kind is not UNSET:
            field_dict["asset_kind"] = asset_kind
        if delivery_days is not UNSET:
            field_dict["delivery_days"] = delivery_days
        if revisions_included is not UNSET:
            field_dict["revisions_included"] = revisions_included
        if guarantee is not UNSET:
            field_dict["guarantee"] = guarantee
        if revision_count is not UNSET:
            field_dict["revision_count"] = revision_count
        if link_guarantee is not UNSET:
            field_dict["link_guarantee"] = link_guarantee
        if billing_mode is not UNSET:
            field_dict["billing_mode"] = billing_mode
        if billing_interval is not UNSET:
            field_dict["billing_interval"] = billing_interval
        if period_index is not UNSET:
            field_dict["period_index"] = period_index
        if auto_accepts is not UNSET:
            field_dict["auto_accepts"] = auto_accepts
        if auto_accept_days is not UNSET:
            field_dict["auto_accept_days"] = auto_accept_days
        if accept_by is not UNSET:
            field_dict["accept_by"] = accept_by
        if delivered_at is not UNSET:
            field_dict["delivered_at"] = delivered_at
        if accepted_at is not UNSET:
            field_dict["accepted_at"] = accepted_at
        if accepted_automatically is not UNSET:
            field_dict["accepted_automatically"] = accepted_automatically
        if last_revision_reason is not UNSET:
            field_dict["last_revision_reason"] = last_revision_reason
        if last_revision_at is not UNSET:
            field_dict["last_revision_at"] = last_revision_at
        if order_id is not UNSET:
            field_dict["order_id"] = order_id
        if created_at is not UNSET:
            field_dict["created_at"] = created_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_link_guarantee import MarketplaceLinkGuarantee  # noqa: PLC0415
        from ..models.marketplace_purchase_guarantee_type_0 import MarketplacePurchaseGuaranteeType0  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        state = MarketplaceSaleState(d.pop("state"))

        listing_id = UUID(d.pop("listing_id"))

        listing_title = d.pop("listing_title")

        package_name = d.pop("package_name")

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        listed_amount_minor = d.pop("listed_amount_minor", UNSET)

        listed_currency = d.pop("listed_currency", UNSET)

        package_description = d.pop("package_description", UNSET)

        vendor_display_name = d.pop("vendor_display_name", UNSET)

        _asset_kind = d.pop("asset_kind", UNSET)
        asset_kind: MarketplacePurchaseAssetKind | Unset
        if isinstance(_asset_kind, Unset):
            asset_kind = UNSET
        else:
            asset_kind = MarketplacePurchaseAssetKind(_asset_kind)

        delivery_days = d.pop("delivery_days", UNSET)

        revisions_included = d.pop("revisions_included", UNSET)

        def _parse_guarantee(data: object) -> MarketplacePurchaseGuaranteeType0 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                guarantee_type_0 = MarketplacePurchaseGuaranteeType0.from_dict(data)

                return guarantee_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(MarketplacePurchaseGuaranteeType0 | None | Unset, data)

        guarantee = _parse_guarantee(d.pop("guarantee", UNSET))

        revision_count = d.pop("revision_count", UNSET)

        def _parse_link_guarantee(data: object) -> MarketplaceLinkGuarantee | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                link_guarantee_type_0 = MarketplaceLinkGuarantee.from_dict(data)

                return link_guarantee_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(MarketplaceLinkGuarantee | None | Unset, data)

        link_guarantee = _parse_link_guarantee(d.pop("link_guarantee", UNSET))

        _billing_mode = d.pop("billing_mode", UNSET)
        billing_mode: MarketplaceBillingMode | Unset
        if isinstance(_billing_mode, Unset):
            billing_mode = UNSET
        else:
            billing_mode = MarketplaceBillingMode(_billing_mode)

        def _parse_billing_interval(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        billing_interval = _parse_billing_interval(d.pop("billing_interval", UNSET))

        period_index = d.pop("period_index", UNSET)

        auto_accepts = d.pop("auto_accepts", UNSET)

        def _parse_auto_accept_days(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        auto_accept_days = _parse_auto_accept_days(d.pop("auto_accept_days", UNSET))

        def _parse_accept_by(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                accept_by_type_0 = datetime.datetime.fromisoformat(data)

                return accept_by_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        accept_by = _parse_accept_by(d.pop("accept_by", UNSET))

        def _parse_delivered_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                delivered_at_type_0 = datetime.datetime.fromisoformat(data)

                return delivered_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        delivered_at = _parse_delivered_at(d.pop("delivered_at", UNSET))

        def _parse_accepted_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                accepted_at_type_0 = datetime.datetime.fromisoformat(data)

                return accepted_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        accepted_at = _parse_accepted_at(d.pop("accepted_at", UNSET))

        accepted_automatically = d.pop("accepted_automatically", UNSET)

        last_revision_reason = d.pop("last_revision_reason", UNSET)

        def _parse_last_revision_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_revision_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_revision_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_revision_at = _parse_last_revision_at(d.pop("last_revision_at", UNSET))

        _order_id = d.pop("order_id", UNSET)
        order_id: UUID | Unset
        if isinstance(_order_id, Unset):
            order_id = UNSET
        else:
            order_id = UUID(_order_id)

        _created_at = d.pop("created_at", UNSET)
        created_at: datetime.datetime | Unset
        if isinstance(_created_at, Unset):
            created_at = UNSET
        else:
            created_at = datetime.datetime.fromisoformat(_created_at)

        marketplace_purchase = cls(
            id=id,
            state=state,
            listing_id=listing_id,
            listing_title=listing_title,
            package_name=package_name,
            amount_minor=amount_minor,
            currency=currency,
            listed_amount_minor=listed_amount_minor,
            listed_currency=listed_currency,
            package_description=package_description,
            vendor_display_name=vendor_display_name,
            asset_kind=asset_kind,
            delivery_days=delivery_days,
            revisions_included=revisions_included,
            guarantee=guarantee,
            revision_count=revision_count,
            link_guarantee=link_guarantee,
            billing_mode=billing_mode,
            billing_interval=billing_interval,
            period_index=period_index,
            auto_accepts=auto_accepts,
            auto_accept_days=auto_accept_days,
            accept_by=accept_by,
            delivered_at=delivered_at,
            accepted_at=accepted_at,
            accepted_automatically=accepted_automatically,
            last_revision_reason=last_revision_reason,
            last_revision_at=last_revision_at,
            order_id=order_id,
            created_at=created_at,
        )

        marketplace_purchase.additional_properties = d
        return marketplace_purchase

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
