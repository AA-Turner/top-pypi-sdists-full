from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="DnsResolverAnswer")


@_attrs_define
class DnsResolverAnswer:
    """
    Attributes:
        server (str): The resolver address, or the authoritative nameserver names asked. Example: 1.1.1.1.
        answered (bool): `false` when it could not be asked (timeout, SERVFAIL, no address).
        values (list[str]): The record set it returned, as it printed it (empty when none).
        ttl (int | None): Seconds the answer may still be cached, when known.
    """

    server: str
    answered: bool
    values: list[str]
    ttl: int | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        server = self.server

        answered = self.answered

        values = self.values

        ttl: int | None
        ttl = self.ttl

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "server": server,
                "answered": answered,
                "values": values,
                "ttl": ttl,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        server = d.pop("server")

        answered = d.pop("answered")

        values = cast(list[str], d.pop("values"))

        def _parse_ttl(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        ttl = _parse_ttl(d.pop("ttl"))

        dns_resolver_answer = cls(
            server=server,
            answered=answered,
            values=values,
            ttl=ttl,
        )

        dns_resolver_answer.additional_properties = d
        return dns_resolver_answer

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
