from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.coupon_quote_offer_tier_type_1 import CouponQuoteOfferTierType1


T = TypeVar("T", bound="CouponQuoteOffer")


@_attrs_define
class CouponQuoteOffer:
    """
    Attributes:
        key (str):
        headline (str): The promotion's source-language headline.
        auto_apply (bool): True when the offer applies without the code (the code is an alternative).
        free_months (int):
        after_paid_months (int): Paid months that come before the free ones (0 = free from the start).
        tier (CouponQuoteOfferTierType1 | None):
        requires_store (bool):
        requires_migration (bool):
    """

    key: str
    headline: str
    auto_apply: bool
    free_months: int
    after_paid_months: int
    tier: CouponQuoteOfferTierType1 | None
    requires_store: bool
    requires_migration: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.coupon_quote_offer_tier_type_1 import CouponQuoteOfferTierType1  # noqa: PLC0415

        key = self.key

        headline = self.headline

        auto_apply = self.auto_apply

        free_months = self.free_months

        after_paid_months = self.after_paid_months

        tier: dict[str, Any] | None
        if isinstance(self.tier, CouponQuoteOfferTierType1):
            tier = self.tier.to_dict()
        else:
            tier = self.tier

        requires_store = self.requires_store

        requires_migration = self.requires_migration

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "headline": headline,
                "auto_apply": auto_apply,
                "free_months": free_months,
                "after_paid_months": after_paid_months,
                "tier": tier,
                "requires_store": requires_store,
                "requires_migration": requires_migration,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.coupon_quote_offer_tier_type_1 import CouponQuoteOfferTierType1  # noqa: PLC0415

        d = dict(src_dict)
        key = d.pop("key")

        headline = d.pop("headline")

        auto_apply = d.pop("auto_apply")

        free_months = d.pop("free_months")

        after_paid_months = d.pop("after_paid_months")

        def _parse_tier(data: object) -> CouponQuoteOfferTierType1 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                tier_type_1 = CouponQuoteOfferTierType1.from_dict(data)

                return tier_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(CouponQuoteOfferTierType1 | None, data)

        tier = _parse_tier(d.pop("tier"))

        requires_store = d.pop("requires_store")

        requires_migration = d.pop("requires_migration")

        coupon_quote_offer = cls(
            key=key,
            headline=headline,
            auto_apply=auto_apply,
            free_months=free_months,
            after_paid_months=after_paid_months,
            tier=tier,
            requires_store=requires_store,
            requires_migration=requires_migration,
        )

        coupon_quote_offer.additional_properties = d
        return coupon_quote_offer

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
