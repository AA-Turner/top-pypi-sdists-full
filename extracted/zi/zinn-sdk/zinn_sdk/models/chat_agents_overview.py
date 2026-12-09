from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.chat_agents_overview_sites_item import ChatAgentsOverviewSitesItem


T = TypeVar("T", bound="ChatAgentsOverview")


@_attrs_define
class ChatAgentsOverview:
    """
    Attributes:
        days (int):
        sites (list[ChatAgentsOverviewSitesItem]):
    """

    days: int
    sites: list[ChatAgentsOverviewSitesItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        days = self.days

        sites = []
        for sites_item_data in self.sites:
            sites_item = sites_item_data.to_dict()
            sites.append(sites_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "days": days,
                "sites": sites,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.chat_agents_overview_sites_item import ChatAgentsOverviewSitesItem  # noqa: PLC0415

        d = dict(src_dict)
        days = d.pop("days")

        sites = []
        _sites = d.pop("sites")
        for sites_item_data in _sites:
            sites_item = ChatAgentsOverviewSitesItem.from_dict(sites_item_data)

            sites.append(sites_item)

        chat_agents_overview = cls(
            days=days,
            sites=sites,
        )

        chat_agents_overview.additional_properties = d
        return chat_agents_overview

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
