from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.waap_domain import WaapDomain


T = TypeVar("T", bound="WaapDomainList")


@_attrs_define
class WaapDomainList:
    """
    Attributes:
        domains (list[WaapDomain]):
        connected (bool): `false` when the organisation has no account connected for this service: the list is then
            empty and the remedy is the Connections screen. `true` when an account is connected, so an empty list really
            means nothing is there (P6e-076; a 200, never a 503, because nothing is unavailable).
    """

    domains: list[WaapDomain]
    connected: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        domains = []
        for domains_item_data in self.domains:
            domains_item = domains_item_data.to_dict()
            domains.append(domains_item)

        connected = self.connected

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "domains": domains,
                "connected": connected,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.waap_domain import WaapDomain  # noqa: PLC0415

        d = dict(src_dict)
        domains = []
        _domains = d.pop("domains")
        for domains_item_data in _domains:
            domains_item = WaapDomain.from_dict(domains_item_data)

            domains.append(domains_item)

        connected = d.pop("connected")

        waap_domain_list = cls(
            domains=domains,
            connected=connected,
        )

        waap_domain_list.additional_properties = d
        return waap_domain_list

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
