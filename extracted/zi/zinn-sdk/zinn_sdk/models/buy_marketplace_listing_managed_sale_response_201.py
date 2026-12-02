from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_managed_sale_state_reason_type_1 import MarketplaceManagedSaleStateReasonType1
from ..models.marketplace_managed_sale_state_reason_type_2_type_1 import MarketplaceManagedSaleStateReasonType2Type1
from ..models.marketplace_managed_sale_state_reason_type_3_type_1 import MarketplaceManagedSaleStateReasonType3Type1

if TYPE_CHECKING:
    from ..models.marketplace_managed_sale_state_price_type_0 import MarketplaceManagedSaleStatePriceType0
    from ..models.marketplace_managed_sale_state_purchase_type_0 import MarketplaceManagedSaleStatePurchaseType0


T = TypeVar("T", bound="BuyMarketplaceListingManagedSaleResponse201")


@_attrs_define
class BuyMarketplaceListingManagedSaleResponse201:
    """
    Attributes:
        offered (bool):
        price (MarketplaceManagedSaleStatePriceType0 | None):
        eligible (bool):
        reason (MarketplaceManagedSaleStateReasonType1 | MarketplaceManagedSaleStateReasonType2Type1 |
            MarketplaceManagedSaleStateReasonType3Type1 | None):
        deal_desk_from_usd_minor (int): The free deal desk's threshold in US cents.
        purchase (MarketplaceManagedSaleStatePurchaseType0 | None):
        purchase_id (UUID):
        status (str):
    """

    offered: bool
    price: MarketplaceManagedSaleStatePriceType0 | None
    eligible: bool
    reason: (
        MarketplaceManagedSaleStateReasonType1
        | MarketplaceManagedSaleStateReasonType2Type1
        | MarketplaceManagedSaleStateReasonType3Type1
        | None
    )
    deal_desk_from_usd_minor: int
    purchase: MarketplaceManagedSaleStatePurchaseType0 | None
    purchase_id: UUID
    status: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.marketplace_managed_sale_state_price_type_0 import MarketplaceManagedSaleStatePriceType0  # noqa: PLC0415
        from ..models.marketplace_managed_sale_state_purchase_type_0 import MarketplaceManagedSaleStatePurchaseType0  # noqa: PLC0415

        offered = self.offered

        price: dict[str, Any] | None
        if isinstance(self.price, MarketplaceManagedSaleStatePriceType0):
            price = self.price.to_dict()
        else:
            price = self.price

        eligible = self.eligible

        reason: None | str
        if isinstance(self.reason, MarketplaceManagedSaleStateReasonType1):
            reason = self.reason.value
        elif isinstance(self.reason, MarketplaceManagedSaleStateReasonType2Type1):
            reason = self.reason.value
        elif isinstance(self.reason, MarketplaceManagedSaleStateReasonType3Type1):
            reason = self.reason.value
        else:
            reason = self.reason

        deal_desk_from_usd_minor = self.deal_desk_from_usd_minor

        purchase: dict[str, Any] | None
        if isinstance(self.purchase, MarketplaceManagedSaleStatePurchaseType0):
            purchase = self.purchase.to_dict()
        else:
            purchase = self.purchase

        purchase_id = str(self.purchase_id)

        status = self.status

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "offered": offered,
                "price": price,
                "eligible": eligible,
                "reason": reason,
                "deal_desk_from_usd_minor": deal_desk_from_usd_minor,
                "purchase": purchase,
                "purchase_id": purchase_id,
                "status": status,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_managed_sale_state_price_type_0 import MarketplaceManagedSaleStatePriceType0  # noqa: PLC0415
        from ..models.marketplace_managed_sale_state_purchase_type_0 import MarketplaceManagedSaleStatePurchaseType0  # noqa: PLC0415

        d = dict(src_dict)
        offered = d.pop("offered")

        def _parse_price(data: object) -> MarketplaceManagedSaleStatePriceType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                price_type_0 = MarketplaceManagedSaleStatePriceType0.from_dict(data)

                return price_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(MarketplaceManagedSaleStatePriceType0 | None, data)

        price = _parse_price(d.pop("price"))

        eligible = d.pop("eligible")

        def _parse_reason(
            data: object,
        ) -> (
            MarketplaceManagedSaleStateReasonType1
            | MarketplaceManagedSaleStateReasonType2Type1
            | MarketplaceManagedSaleStateReasonType3Type1
            | None
        ):
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reason_type_1 = MarketplaceManagedSaleStateReasonType1(data)

                return reason_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reason_type_2_type_1 = MarketplaceManagedSaleStateReasonType2Type1(data)

                return reason_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reason_type_3_type_1 = MarketplaceManagedSaleStateReasonType3Type1(data)

                return reason_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                MarketplaceManagedSaleStateReasonType1
                | MarketplaceManagedSaleStateReasonType2Type1
                | MarketplaceManagedSaleStateReasonType3Type1
                | None,
                data,
            )

        reason = _parse_reason(d.pop("reason"))

        deal_desk_from_usd_minor = d.pop("deal_desk_from_usd_minor")

        def _parse_purchase(data: object) -> MarketplaceManagedSaleStatePurchaseType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                purchase_type_0 = MarketplaceManagedSaleStatePurchaseType0.from_dict(data)

                return purchase_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(MarketplaceManagedSaleStatePurchaseType0 | None, data)

        purchase = _parse_purchase(d.pop("purchase"))

        purchase_id = UUID(d.pop("purchase_id"))

        status = d.pop("status")

        buy_marketplace_listing_managed_sale_response_201 = cls(
            offered=offered,
            price=price,
            eligible=eligible,
            reason=reason,
            deal_desk_from_usd_minor=deal_desk_from_usd_minor,
            purchase=purchase,
            purchase_id=purchase_id,
            status=status,
        )

        buy_marketplace_listing_managed_sale_response_201.additional_properties = d
        return buy_marketplace_listing_managed_sale_response_201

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
