from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.transfer_platform_group_group import TransferPlatformGroupGroup

if TYPE_CHECKING:
    from ..models.transfer_platform import TransferPlatform


T = TypeVar("T", bound="TransferPlatformGroup")


@_attrs_define
class TransferPlatformGroup:
    """
    Attributes:
        group (TransferPlatformGroupGroup):
        platforms (list[TransferPlatform]):
    """

    group: TransferPlatformGroupGroup
    platforms: list[TransferPlatform]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        group = self.group.value

        platforms = []
        for platforms_item_data in self.platforms:
            platforms_item = platforms_item_data.to_dict()
            platforms.append(platforms_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "group": group,
                "platforms": platforms,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.transfer_platform import TransferPlatform  # noqa: PLC0415

        d = dict(src_dict)
        group = TransferPlatformGroupGroup(d.pop("group"))

        platforms = []
        _platforms = d.pop("platforms")
        for platforms_item_data in _platforms:
            platforms_item = TransferPlatform.from_dict(platforms_item_data)

            platforms.append(platforms_item)

        transfer_platform_group = cls(
            group=group,
            platforms=platforms,
        )

        transfer_platform_group.additional_properties = d
        return transfer_platform_group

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
