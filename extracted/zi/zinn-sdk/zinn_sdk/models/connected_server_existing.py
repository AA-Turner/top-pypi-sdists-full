from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.connected_server_existing_sites_item import ConnectedServerExistingSitesItem


T = TypeVar("T", bound="ConnectedServerExisting")


@_attrs_define
class ConnectedServerExisting:
    """ANS-049. What the agent READ on the machine (nothing is changed): the web sites its own web server serves and any
    control panel installed. Bounded and cleaned by the engine; unknown panels, bad domains and bad paths are dropped.

        Attributes:
            panels (list[str] | Unset):
            sites (list[ConnectedServerExistingSitesItem] | Unset):
    """

    panels: list[str] | Unset = UNSET
    sites: list[ConnectedServerExistingSitesItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        panels: list[str] | Unset = UNSET
        if not isinstance(self.panels, Unset):
            panels = self.panels

        sites: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.sites, Unset):
            sites = []
            for sites_item_data in self.sites:
                sites_item = sites_item_data.to_dict()
                sites.append(sites_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if panels is not UNSET:
            field_dict["panels"] = panels
        if sites is not UNSET:
            field_dict["sites"] = sites

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.connected_server_existing_sites_item import ConnectedServerExistingSitesItem  # noqa: PLC0415

        d = dict(src_dict)
        panels = cast(list[str], d.pop("panels", UNSET))

        _sites = d.pop("sites", UNSET)
        sites: list[ConnectedServerExistingSitesItem] | Unset = UNSET
        if _sites is not UNSET:
            sites = []
            for sites_item_data in _sites:
                sites_item = ConnectedServerExistingSitesItem.from_dict(sites_item_data)

                sites.append(sites_item)

        connected_server_existing = cls(
            panels=panels,
            sites=sites,
        )

        connected_server_existing.additional_properties = d
        return connected_server_existing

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
