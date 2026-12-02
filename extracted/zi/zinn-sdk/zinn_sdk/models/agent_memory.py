from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.agent_memory_addon import AgentMemoryAddon
    from ..models.agent_memory_unit_price_type_0 import AgentMemoryUnitPriceType0


T = TypeVar("T", bound="AgentMemory")


@_attrs_define
class AgentMemory:
    """
    Attributes:
        plan_mb (int):
        addon_gb (int): Add-on GB that count today.
        effective_mb (int): Plan + add-on — the pod's guaranteed request.
        applied_addon_mb (int): Add-on MiB the running pod was started with.
        limit_mb (int): The burst limit (twice `effective_mb`).
        max_more_gb (int):
        offered (bool):
        unit_price (AgentMemoryUnitPriceType0 | None):
        addons (list[AgentMemoryAddon]):
    """

    plan_mb: int
    addon_gb: int
    effective_mb: int
    applied_addon_mb: int
    limit_mb: int
    max_more_gb: int
    offered: bool
    unit_price: AgentMemoryUnitPriceType0 | None
    addons: list[AgentMemoryAddon]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.agent_memory_unit_price_type_0 import AgentMemoryUnitPriceType0  # noqa: PLC0415

        plan_mb = self.plan_mb

        addon_gb = self.addon_gb

        effective_mb = self.effective_mb

        applied_addon_mb = self.applied_addon_mb

        limit_mb = self.limit_mb

        max_more_gb = self.max_more_gb

        offered = self.offered

        unit_price: dict[str, Any] | None
        if isinstance(self.unit_price, AgentMemoryUnitPriceType0):
            unit_price = self.unit_price.to_dict()
        else:
            unit_price = self.unit_price

        addons = []
        for addons_item_data in self.addons:
            addons_item = addons_item_data.to_dict()
            addons.append(addons_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "plan_mb": plan_mb,
                "addon_gb": addon_gb,
                "effective_mb": effective_mb,
                "applied_addon_mb": applied_addon_mb,
                "limit_mb": limit_mb,
                "max_more_gb": max_more_gb,
                "offered": offered,
                "unit_price": unit_price,
                "addons": addons,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.agent_memory_addon import AgentMemoryAddon  # noqa: PLC0415
        from ..models.agent_memory_unit_price_type_0 import AgentMemoryUnitPriceType0  # noqa: PLC0415

        d = dict(src_dict)
        plan_mb = d.pop("plan_mb")

        addon_gb = d.pop("addon_gb")

        effective_mb = d.pop("effective_mb")

        applied_addon_mb = d.pop("applied_addon_mb")

        limit_mb = d.pop("limit_mb")

        max_more_gb = d.pop("max_more_gb")

        offered = d.pop("offered")

        def _parse_unit_price(data: object) -> AgentMemoryUnitPriceType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                unit_price_type_0 = AgentMemoryUnitPriceType0.from_dict(data)

                return unit_price_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AgentMemoryUnitPriceType0 | None, data)

        unit_price = _parse_unit_price(d.pop("unit_price"))

        addons = []
        _addons = d.pop("addons")
        for addons_item_data in _addons:
            addons_item = AgentMemoryAddon.from_dict(addons_item_data)

            addons.append(addons_item)

        agent_memory = cls(
            plan_mb=plan_mb,
            addon_gb=addon_gb,
            effective_mb=effective_mb,
            applied_addon_mb=applied_addon_mb,
            limit_mb=limit_mb,
            max_more_gb=max_more_gb,
            offered=offered,
            unit_price=unit_price,
            addons=addons,
        )

        agent_memory.additional_properties = d
        return agent_memory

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
