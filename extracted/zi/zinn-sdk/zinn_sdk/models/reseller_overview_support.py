from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ResellerOverviewSupport")


@_attrs_define
class ResellerOverviewSupport:
    """
    Attributes:
        client_support_url (str):
        client_status_url (str):
        clients_reach_you_not_zinn (bool): Your clients reach you, never us; you escalate to us. So an unset support URL
            leaves them with nowhere to go.
        gap (bool):
        manage_route (str):
    """

    client_support_url: str
    client_status_url: str
    clients_reach_you_not_zinn: bool
    gap: bool
    manage_route: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        client_support_url = self.client_support_url

        client_status_url = self.client_status_url

        clients_reach_you_not_zinn = self.clients_reach_you_not_zinn

        gap = self.gap

        manage_route = self.manage_route

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "client_support_url": client_support_url,
                "client_status_url": client_status_url,
                "clients_reach_you_not_zinn": clients_reach_you_not_zinn,
                "gap": gap,
                "manage_route": manage_route,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        client_support_url = d.pop("client_support_url")

        client_status_url = d.pop("client_status_url")

        clients_reach_you_not_zinn = d.pop("clients_reach_you_not_zinn")

        gap = d.pop("gap")

        manage_route = d.pop("manage_route")

        reseller_overview_support = cls(
            client_support_url=client_support_url,
            client_status_url=client_status_url,
            clients_reach_you_not_zinn=clients_reach_you_not_zinn,
            gap=gap,
            manage_route=manage_route,
        )

        reseller_overview_support.additional_properties = d
        return reseller_overview_support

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
