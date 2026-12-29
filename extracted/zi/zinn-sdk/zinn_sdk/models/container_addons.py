from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.container_addons_addons_item import ContainerAddonsAddonsItem
    from ..models.container_addons_upgrade_to_type_1 import ContainerAddonsUpgradeToType1


T = TypeVar("T", bound="ContainerAddons")


@_attrs_define
class ContainerAddons:
    """The add-ons one Zinn® Deploy app can use.

    Attributes:
        upgrade_to (ContainerAddonsUpgradeToType1 | None): The plan a free app moves to; null on a paid app.
        addons (list[ContainerAddonsAddonsItem]):
    """

    upgrade_to: ContainerAddonsUpgradeToType1 | None
    addons: list[ContainerAddonsAddonsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.container_addons_upgrade_to_type_1 import ContainerAddonsUpgradeToType1  # noqa: PLC0415

        upgrade_to: dict[str, Any] | None
        if isinstance(self.upgrade_to, ContainerAddonsUpgradeToType1):
            upgrade_to = self.upgrade_to.to_dict()
        else:
            upgrade_to = self.upgrade_to

        addons = []
        for addons_item_data in self.addons:
            addons_item = addons_item_data.to_dict()
            addons.append(addons_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "upgrade_to": upgrade_to,
                "addons": addons,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.container_addons_addons_item import ContainerAddonsAddonsItem  # noqa: PLC0415
        from ..models.container_addons_upgrade_to_type_1 import ContainerAddonsUpgradeToType1  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_upgrade_to(data: object) -> ContainerAddonsUpgradeToType1 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                upgrade_to_type_1 = ContainerAddonsUpgradeToType1.from_dict(data)

                return upgrade_to_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ContainerAddonsUpgradeToType1 | None, data)

        upgrade_to = _parse_upgrade_to(d.pop("upgrade_to"))

        addons = []
        _addons = d.pop("addons")
        for addons_item_data in _addons:
            addons_item = ContainerAddonsAddonsItem.from_dict(addons_item_data)

            addons.append(addons_item)

        container_addons = cls(
            upgrade_to=upgrade_to,
            addons=addons,
        )

        container_addons.additional_properties = d
        return container_addons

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
