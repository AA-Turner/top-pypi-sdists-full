from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ci_host_inventory_component import CiHostInventoryComponent


T = TypeVar("T", bound="CiHostInventoryInput")


@_attrs_define
class CiHostInventoryInput:
    """The same document shape the worker collector (`zinn_inventory.py`) produces, so one ingest serves every estate and a
    rule fixed in it is fixed for all four at once.

        Attributes:
            hostname (str):  Example: zinn-ci-h7.
            components (list[CiHostInventoryComponent]):
            available_known (bool | Unset): ⛔ A fact about this RUN, not about any component. `false` ⇒ the repositories
                were not read and every stored `available_version` is left alone. Default: False.
    """

    hostname: str
    components: list[CiHostInventoryComponent]
    available_known: bool | Unset = False
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        hostname = self.hostname

        components = []
        for components_item_data in self.components:
            components_item = components_item_data.to_dict()
            components.append(components_item)

        available_known = self.available_known

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "hostname": hostname,
                "components": components,
            }
        )
        if available_known is not UNSET:
            field_dict["available_known"] = available_known

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ci_host_inventory_component import CiHostInventoryComponent  # noqa: PLC0415

        d = dict(src_dict)
        hostname = d.pop("hostname")

        components = []
        _components = d.pop("components")
        for components_item_data in _components:
            components_item = CiHostInventoryComponent.from_dict(components_item_data)

            components.append(components_item)

        available_known = d.pop("available_known", UNSET)

        ci_host_inventory_input = cls(
            hostname=hostname,
            components=components,
            available_known=available_known,
        )

        ci_host_inventory_input.additional_properties = d
        return ci_host_inventory_input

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
