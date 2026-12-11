from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.seo_autopilot_plan_binding import SeoAutopilotPlanBinding


T = TypeVar("T", bound="SeoAutopilotPlanBindings")


@_attrs_define
class SeoAutopilotPlanBindings:
    """
    Attributes:
        plans (list[SeoAutopilotPlanBinding]):
    """

    plans: list[SeoAutopilotPlanBinding]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        plans = []
        for plans_item_data in self.plans:
            plans_item = plans_item_data.to_dict()
            plans.append(plans_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "plans": plans,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_autopilot_plan_binding import SeoAutopilotPlanBinding  # noqa: PLC0415

        d = dict(src_dict)
        plans = []
        _plans = d.pop("plans")
        for plans_item_data in _plans:
            plans_item = SeoAutopilotPlanBinding.from_dict(plans_item_data)

            plans.append(plans_item)

        seo_autopilot_plan_bindings = cls(
            plans=plans,
        )

        seo_autopilot_plan_bindings.additional_properties = d
        return seo_autopilot_plan_bindings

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
