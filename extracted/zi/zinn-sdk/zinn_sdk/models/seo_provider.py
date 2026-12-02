from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SeoProvider")


@_attrs_define
class SeoProvider:
    """
    Attributes:
        provider (str): The identifier used when connecting a key, e.g. `seo_ahrefs`.
        name (str): The provider's display name.
        connected (bool): Whether a working client can be built from your stored credential right now. Measured rather
            than recorded — a key revoked at the provider reports false.
        platform_available (bool): Whether Zinn® holds its own account with this provider AND your plan or add-on lets
            you draw on it. False for providers Zinn® holds no account with at all, in which case connecting your own key is
            the only route.
        capabilities (list[str]): Which metrics this provider can supply.
    """

    provider: str
    name: str
    connected: bool
    platform_available: bool
    capabilities: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        provider = self.provider

        name = self.name

        connected = self.connected

        platform_available = self.platform_available

        capabilities = self.capabilities

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "provider": provider,
                "name": name,
                "connected": connected,
                "platform_available": platform_available,
                "capabilities": capabilities,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        provider = d.pop("provider")

        name = d.pop("name")

        connected = d.pop("connected")

        platform_available = d.pop("platform_available")

        capabilities = cast(list[str], d.pop("capabilities"))

        seo_provider = cls(
            provider=provider,
            name=name,
            connected=connected,
            platform_available=platform_available,
            capabilities=capabilities,
        )

        seo_provider.additional_properties = d
        return seo_provider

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
