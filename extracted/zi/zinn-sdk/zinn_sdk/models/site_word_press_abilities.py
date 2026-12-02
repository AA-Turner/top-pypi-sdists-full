from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.site_word_press_abilities_abilities_item import SiteWordPressAbilitiesAbilitiesItem
    from ..models.site_word_press_abilities_servers import SiteWordPressAbilitiesServers


T = TypeVar("T", bound="SiteWordPressAbilities")


@_attrs_define
class SiteWordPressAbilities:
    """
    Attributes:
        abilities (list[SiteWordPressAbilitiesAbilitiesItem]):
        servers (SiteWordPressAbilitiesServers): Plugin server id -> whether it answered.
    """

    abilities: list[SiteWordPressAbilitiesAbilitiesItem]
    servers: SiteWordPressAbilitiesServers
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        abilities = []
        for abilities_item_data in self.abilities:
            abilities_item = abilities_item_data.to_dict()
            abilities.append(abilities_item)

        servers = self.servers.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "abilities": abilities,
                "servers": servers,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_word_press_abilities_abilities_item import SiteWordPressAbilitiesAbilitiesItem  # noqa: PLC0415
        from ..models.site_word_press_abilities_servers import SiteWordPressAbilitiesServers  # noqa: PLC0415

        d = dict(src_dict)
        abilities = []
        _abilities = d.pop("abilities")
        for abilities_item_data in _abilities:
            abilities_item = SiteWordPressAbilitiesAbilitiesItem.from_dict(abilities_item_data)

            abilities.append(abilities_item)

        servers = SiteWordPressAbilitiesServers.from_dict(d.pop("servers"))

        site_word_press_abilities = cls(
            abilities=abilities,
            servers=servers,
        )

        site_word_press_abilities.additional_properties = d
        return site_word_press_abilities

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
