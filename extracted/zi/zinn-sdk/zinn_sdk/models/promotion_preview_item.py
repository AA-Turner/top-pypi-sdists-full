from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.promotion_preview_item_conditions_item import PromotionPreviewItemConditionsItem

if TYPE_CHECKING:
    from ..models.promotion_preview_item_tier_type_1 import PromotionPreviewItemTierType1


T = TypeVar("T", bound="PromotionPreviewItem")


@_attrs_define
class PromotionPreviewItem:
    """
    Attributes:
        key (str):
        code (None | str): The code that also claims this offer (typed or by the claim link).
        headline (str): Translated into `locale`, English fallback.
        free_months (int):
        after_paid_months (int): Paid months that come before the free ones.
        tier (None | PromotionPreviewItemTierType1):
        claim_within_days (int | None): For a move-in offer, the days from the start in which a site must move in.
        conditions (list[PromotionPreviewItemConditionsItem]): Still to meet; empty = the plan qualifies as bought.
            `monthly`: free months need monthly billing. `store_site`: put a store app (WooCommerce, PrestaShop, ...) on it.
            `migration`: move a site in within `claim_within_days`.
    """

    key: str
    code: None | str
    headline: str
    free_months: int
    after_paid_months: int
    tier: None | PromotionPreviewItemTierType1
    claim_within_days: int | None
    conditions: list[PromotionPreviewItemConditionsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.promotion_preview_item_tier_type_1 import PromotionPreviewItemTierType1  # noqa: PLC0415

        key = self.key

        code: None | str
        code = self.code

        headline = self.headline

        free_months = self.free_months

        after_paid_months = self.after_paid_months

        tier: dict[str, Any] | None
        if isinstance(self.tier, PromotionPreviewItemTierType1):
            tier = self.tier.to_dict()
        else:
            tier = self.tier

        claim_within_days: int | None
        claim_within_days = self.claim_within_days

        conditions = []
        for conditions_item_data in self.conditions:
            conditions_item = conditions_item_data.value
            conditions.append(conditions_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "code": code,
                "headline": headline,
                "free_months": free_months,
                "after_paid_months": after_paid_months,
                "tier": tier,
                "claim_within_days": claim_within_days,
                "conditions": conditions,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.promotion_preview_item_tier_type_1 import PromotionPreviewItemTierType1  # noqa: PLC0415

        d = dict(src_dict)
        key = d.pop("key")

        def _parse_code(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        code = _parse_code(d.pop("code"))

        headline = d.pop("headline")

        free_months = d.pop("free_months")

        after_paid_months = d.pop("after_paid_months")

        def _parse_tier(data: object) -> None | PromotionPreviewItemTierType1:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                tier_type_1 = PromotionPreviewItemTierType1.from_dict(data)

                return tier_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | PromotionPreviewItemTierType1, data)

        tier = _parse_tier(d.pop("tier"))

        def _parse_claim_within_days(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        claim_within_days = _parse_claim_within_days(d.pop("claim_within_days"))

        conditions = []
        _conditions = d.pop("conditions")
        for conditions_item_data in _conditions:
            conditions_item = PromotionPreviewItemConditionsItem(conditions_item_data)

            conditions.append(conditions_item)

        promotion_preview_item = cls(
            key=key,
            code=code,
            headline=headline,
            free_months=free_months,
            after_paid_months=after_paid_months,
            tier=tier,
            claim_within_days=claim_within_days,
            conditions=conditions,
        )

        promotion_preview_item.additional_properties = d
        return promotion_preview_item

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
