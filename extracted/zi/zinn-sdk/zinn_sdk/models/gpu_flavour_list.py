from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.gpu_flavour import GpuFlavour


T = TypeVar("T", bound="GpuFlavourList")


@_attrs_define
class GpuFlavourList:
    """
    Attributes:
        flavours (list[GpuFlavour]):
        connected (bool): `false` when the organisation has no account connected for this service: the list is then
            empty and the remedy is the Connections screen. `true` when an account is connected, so an empty list really
            means nothing is there (P6e-076; a 200, never a 503, because nothing is unavailable).
    """

    flavours: list[GpuFlavour]
    connected: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        flavours = []
        for flavours_item_data in self.flavours:
            flavours_item = flavours_item_data.to_dict()
            flavours.append(flavours_item)

        connected = self.connected

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "flavours": flavours,
                "connected": connected,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.gpu_flavour import GpuFlavour  # noqa: PLC0415

        d = dict(src_dict)
        flavours = []
        _flavours = d.pop("flavours")
        for flavours_item_data in _flavours:
            flavours_item = GpuFlavour.from_dict(flavours_item_data)

            flavours.append(flavours_item)

        connected = d.pop("connected")

        gpu_flavour_list = cls(
            flavours=flavours,
            connected=connected,
        )

        gpu_flavour_list.additional_properties = d
        return gpu_flavour_list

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
