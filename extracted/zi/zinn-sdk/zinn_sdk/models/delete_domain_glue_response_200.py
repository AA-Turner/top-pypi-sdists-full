from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.glue_registry_state import GlueRegistryState


T = TypeVar("T", bound="DeleteDomainGlueResponse200")


@_attrs_define
class DeleteDomainGlueResponse200:
    """
    Attributes:
        host (str):
        registry (GlueRegistryState): What the REGISTRY itself publishes for a nameserver host, read over RDAP on every
            call (the registrar's account list can differ: measured 2026-10-19, a deleted host lingered at the registry).
            `unknown` (no RDAP service for the TLD, a timeout) is never `absent`.
    """

    host: str
    registry: GlueRegistryState
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        host = self.host

        registry = self.registry.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "host": host,
                "registry": registry,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.glue_registry_state import GlueRegistryState  # noqa: PLC0415

        d = dict(src_dict)
        host = d.pop("host")

        registry = GlueRegistryState.from_dict(d.pop("registry"))

        delete_domain_glue_response_200 = cls(
            host=host,
            registry=registry,
        )

        delete_domain_glue_response_200.additional_properties = d
        return delete_domain_glue_response_200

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
