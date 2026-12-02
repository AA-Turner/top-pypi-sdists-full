from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_payout_readiness_reasons_item import MarketplacePayoutReadinessReasonsItem

T = TypeVar("T", bound="MarketplacePayoutReadiness")


@_attrs_define
class MarketplacePayoutReadiness:
    """Whether money may leave the platform to this seller today, and every reason it may not. docs/82 §7a — the same
    computation the payout runner performs.

        Attributes:
            permitted (bool):
            reasons (list[MarketplacePayoutReadinessReasonsItem]): Every reason at once, not the first — a seller told one
                problem at a time makes one round trip per problem.
    """

    permitted: bool
    reasons: list[MarketplacePayoutReadinessReasonsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        permitted = self.permitted

        reasons = []
        for reasons_item_data in self.reasons:
            reasons_item = reasons_item_data.value
            reasons.append(reasons_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "permitted": permitted,
                "reasons": reasons,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        permitted = d.pop("permitted")

        reasons = []
        _reasons = d.pop("reasons")
        for reasons_item_data in _reasons:
            reasons_item = MarketplacePayoutReadinessReasonsItem(reasons_item_data)

            reasons.append(reasons_item)

        marketplace_payout_readiness = cls(
            permitted=permitted,
            reasons=reasons,
        )

        marketplace_payout_readiness.additional_properties = d
        return marketplace_payout_readiness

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
