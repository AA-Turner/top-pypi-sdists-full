from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.sla_period import SlaPeriod
    from ..models.sla_policy import SlaPolicy


T = TypeVar("T", bound="SlaPeriodList")


@_attrs_define
class SlaPeriodList:
    """
    Attributes:
        policy (SlaPolicy):
        periods (list[SlaPeriod]):
    """

    policy: SlaPolicy
    periods: list[SlaPeriod]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        policy = self.policy.to_dict()

        periods = []
        for periods_item_data in self.periods:
            periods_item = periods_item_data.to_dict()
            periods.append(periods_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "policy": policy,
                "periods": periods,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.sla_period import SlaPeriod  # noqa: PLC0415
        from ..models.sla_policy import SlaPolicy  # noqa: PLC0415

        d = dict(src_dict)
        policy = SlaPolicy.from_dict(d.pop("policy"))

        periods = []
        _periods = d.pop("periods")
        for periods_item_data in _periods:
            periods_item = SlaPeriod.from_dict(periods_item_data)

            periods.append(periods_item)

        sla_period_list = cls(
            policy=policy,
            periods=periods,
        )

        sla_period_list.additional_properties = d
        return sla_period_list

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
