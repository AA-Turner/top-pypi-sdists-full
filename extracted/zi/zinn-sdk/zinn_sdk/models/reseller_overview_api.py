from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ResellerOverviewApi")


@_attrs_define
class ResellerOverviewApi:
    """
    Attributes:
        base_url (str): Taken from this request, so it is right on every environment.
        docs_url (str):
        live_key_count (int):
        sandbox_key_count (int):
        manage_route (str):
    """

    base_url: str
    docs_url: str
    live_key_count: int
    sandbox_key_count: int
    manage_route: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        base_url = self.base_url

        docs_url = self.docs_url

        live_key_count = self.live_key_count

        sandbox_key_count = self.sandbox_key_count

        manage_route = self.manage_route

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "base_url": base_url,
                "docs_url": docs_url,
                "live_key_count": live_key_count,
                "sandbox_key_count": sandbox_key_count,
                "manage_route": manage_route,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        base_url = d.pop("base_url")

        docs_url = d.pop("docs_url")

        live_key_count = d.pop("live_key_count")

        sandbox_key_count = d.pop("sandbox_key_count")

        manage_route = d.pop("manage_route")

        reseller_overview_api = cls(
            base_url=base_url,
            docs_url=docs_url,
            live_key_count=live_key_count,
            sandbox_key_count=sandbox_key_count,
            manage_route=manage_route,
        )

        reseller_overview_api.additional_properties = d
        return reseller_overview_api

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
