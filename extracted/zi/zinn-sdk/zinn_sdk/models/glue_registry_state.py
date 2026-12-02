from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.glue_registry_state_state import GlueRegistryStateState

T = TypeVar("T", bound="GlueRegistryState")


@_attrs_define
class GlueRegistryState:
    """What the REGISTRY itself publishes for a nameserver host, read over RDAP on every call (the registrar's account list
    can differ: measured 2026-10-19, a deleted host lingered at the registry). `unknown` (no RDAP service for the TLD, a
    timeout) is never `absent`.

        Attributes:
            state (GlueRegistryStateState):
            ipv4 (list[str]):
            ipv6 (list[str]):
    """

    state: GlueRegistryStateState
    ipv4: list[str]
    ipv6: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        state = self.state.value

        ipv4 = self.ipv4

        ipv6 = self.ipv6

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "state": state,
                "ipv4": ipv4,
                "ipv6": ipv6,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        state = GlueRegistryStateState(d.pop("state"))

        ipv4 = cast(list[str], d.pop("ipv4"))

        ipv6 = cast(list[str], d.pop("ipv6"))

        glue_registry_state = cls(
            state=state,
            ipv4=ipv4,
            ipv6=ipv6,
        )

        glue_registry_state.additional_properties = d
        return glue_registry_state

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
