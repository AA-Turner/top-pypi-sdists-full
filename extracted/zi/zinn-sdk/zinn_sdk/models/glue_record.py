from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.glue_registry_state import GlueRegistryState


T = TypeVar("T", bound="GlueRecord")


@_attrs_define
class GlueRecord:
    """A nameserver host inside the domain and the address(es) the registry holds for it.

    Attributes:
        host (str):  Example: ns1.example.com.
        ipv4 (None | str | Unset): A public IPv4 address.
        ipv6 (None | str | Unset): A public IPv6 address.
        registry (GlueRegistryState | Unset): What the REGISTRY itself publishes for a nameserver host, read over RDAP
            on every call (the registrar's account list can differ: measured 2026-10-19, a deleted host lingered at the
            registry). `unknown` (no RDAP service for the TLD, a timeout) is never `absent`.
    """

    host: str
    ipv4: None | str | Unset = UNSET
    ipv6: None | str | Unset = UNSET
    registry: GlueRegistryState | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        host = self.host

        ipv4: None | str | Unset
        if isinstance(self.ipv4, Unset):
            ipv4 = UNSET
        else:
            ipv4 = self.ipv4

        ipv6: None | str | Unset
        if isinstance(self.ipv6, Unset):
            ipv6 = UNSET
        else:
            ipv6 = self.ipv6

        registry: dict[str, Any] | Unset = UNSET
        if not isinstance(self.registry, Unset):
            registry = self.registry.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "host": host,
            }
        )
        if ipv4 is not UNSET:
            field_dict["ipv4"] = ipv4
        if ipv6 is not UNSET:
            field_dict["ipv6"] = ipv6
        if registry is not UNSET:
            field_dict["registry"] = registry

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.glue_registry_state import GlueRegistryState  # noqa: PLC0415

        d = dict(src_dict)
        host = d.pop("host")

        def _parse_ipv4(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        ipv4 = _parse_ipv4(d.pop("ipv4", UNSET))

        def _parse_ipv6(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        ipv6 = _parse_ipv6(d.pop("ipv6", UNSET))

        _registry = d.pop("registry", UNSET)
        registry: GlueRegistryState | Unset
        if isinstance(_registry, Unset):
            registry = UNSET
        else:
            registry = GlueRegistryState.from_dict(_registry)

        glue_record = cls(
            host=host,
            ipv4=ipv4,
            ipv6=ipv6,
            registry=registry,
        )

        glue_record.additional_properties = d
        return glue_record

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
