from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SiteDomainPointingObservedType0")


@_attrs_define
class SiteDomainPointingObservedType0:
    """Null means no DNS reading is taken for this name (a name we hold no zone for, judged by visiting the site); clients
    show no observed block.

        Attributes:
            nameservers (list[str]):
            addresses (list[str] | None): Null means the resolver did not answer; an empty array means it answered and
                nothing is published. These are different and must not be rendered the same.
            www_addresses (list[str] | None):
    """

    nameservers: list[str]
    addresses: list[str] | None
    www_addresses: list[str] | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        nameservers = self.nameservers

        addresses: list[str] | None
        if isinstance(self.addresses, list):
            addresses = self.addresses

        else:
            addresses = self.addresses

        www_addresses: list[str] | None
        if isinstance(self.www_addresses, list):
            www_addresses = self.www_addresses

        else:
            www_addresses = self.www_addresses

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "nameservers": nameservers,
                "addresses": addresses,
                "www_addresses": www_addresses,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        nameservers = cast(list[str], d.pop("nameservers"))

        def _parse_addresses(data: object) -> list[str] | None:
            if data is None:
                return data
            try:
                if not isinstance(data, list):
                    raise TypeError()
                addresses_type_0 = cast(list[str], data)

                return addresses_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(list[str] | None, data)

        addresses = _parse_addresses(d.pop("addresses"))

        def _parse_www_addresses(data: object) -> list[str] | None:
            if data is None:
                return data
            try:
                if not isinstance(data, list):
                    raise TypeError()
                www_addresses_type_0 = cast(list[str], data)

                return www_addresses_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(list[str] | None, data)

        www_addresses = _parse_www_addresses(d.pop("www_addresses"))

        site_domain_pointing_observed_type_0 = cls(
            nameservers=nameservers,
            addresses=addresses,
            www_addresses=www_addresses,
        )

        site_domain_pointing_observed_type_0.additional_properties = d
        return site_domain_pointing_observed_type_0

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
