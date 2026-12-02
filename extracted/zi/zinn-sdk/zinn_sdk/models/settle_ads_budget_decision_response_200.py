from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_budget_decision import AdsBudgetDecision
    from ..models.ads_change import AdsChange


T = TypeVar("T", bound="SettleAdsBudgetDecisionResponse200")


@_attrs_define
class SettleAdsBudgetDecisionResponse200:
    """
    Attributes:
        data (AdsBudgetDecision): The customer's own budget for one campaign (za-84, docs/1006 §84).
        change (AdsChange | None):
    """

    data: AdsBudgetDecision
    change: AdsChange | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.ads_change import AdsChange  # noqa: PLC0415

        data = self.data.to_dict()

        change: dict[str, Any] | None
        if isinstance(self.change, AdsChange):
            change = self.change.to_dict()
        else:
            change = self.change

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "change": change,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_budget_decision import AdsBudgetDecision  # noqa: PLC0415
        from ..models.ads_change import AdsChange  # noqa: PLC0415

        d = dict(src_dict)
        data = AdsBudgetDecision.from_dict(d.pop("data"))

        def _parse_change(data: object) -> AdsChange | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                change_type_0 = AdsChange.from_dict(data)

                return change_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsChange | None, data)

        change = _parse_change(d.pop("change"))

        settle_ads_budget_decision_response_200 = cls(
            data=data,
            change=change,
        )

        settle_ads_budget_decision_response_200.additional_properties = d
        return settle_ads_budget_decision_response_200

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
