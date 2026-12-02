from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="LaunchNetworkCardLaunchOn")


@_attrs_define
class LaunchNetworkCardLaunchOn:
    """
    Attributes:
        domain (str):  Example: thelaunchdirectory.com.
        name (str):  Example: The Launch Directory.
        url (str):
        flagship (bool):
    """

    domain: str
    name: str
    url: str
    flagship: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        domain = self.domain

        name = self.name

        url = self.url

        flagship = self.flagship

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "domain": domain,
                "name": name,
                "url": url,
                "flagship": flagship,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        domain = d.pop("domain")

        name = d.pop("name")

        url = d.pop("url")

        flagship = d.pop("flagship")

        launch_network_card_launch_on = cls(
            domain=domain,
            name=name,
            url=url,
            flagship=flagship,
        )

        launch_network_card_launch_on.additional_properties = d
        return launch_network_card_launch_on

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
