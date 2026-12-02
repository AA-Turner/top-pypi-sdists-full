from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.admin_plan import AdminPlan
    from ..models.admin_product_line import AdminProductLine


T = TypeVar("T", bound="AdminPlanCatalog")


@_attrs_define
class AdminPlanCatalog:
    """
    Attributes:
        lines (list[AdminProductLine]):
        plans (list[AdminPlan]):
        editable_limits (list[str]): Every QUOTA entitlement code, in registry order - exactly what `limits` may carry
            on `revisePlan`. Served rather than hardcoded in the console so a newly-registered quota is editable the day it
            lands and the two sides cannot drift.
    """

    lines: list[AdminProductLine]
    plans: list[AdminPlan]
    editable_limits: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        lines = []
        for lines_item_data in self.lines:
            lines_item = lines_item_data.to_dict()
            lines.append(lines_item)

        plans = []
        for plans_item_data in self.plans:
            plans_item = plans_item_data.to_dict()
            plans.append(plans_item)

        editable_limits = self.editable_limits

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "lines": lines,
                "plans": plans,
                "editable_limits": editable_limits,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_plan import AdminPlan  # noqa: PLC0415
        from ..models.admin_product_line import AdminProductLine  # noqa: PLC0415

        d = dict(src_dict)
        lines = []
        _lines = d.pop("lines")
        for lines_item_data in _lines:
            lines_item = AdminProductLine.from_dict(lines_item_data)

            lines.append(lines_item)

        plans = []
        _plans = d.pop("plans")
        for plans_item_data in _plans:
            plans_item = AdminPlan.from_dict(plans_item_data)

            plans.append(plans_item)

        editable_limits = cast(list[str], d.pop("editable_limits"))

        admin_plan_catalog = cls(
            lines=lines,
            plans=plans,
            editable_limits=editable_limits,
        )

        admin_plan_catalog.additional_properties = d
        return admin_plan_catalog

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
