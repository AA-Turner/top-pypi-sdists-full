from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.registry_data import RegistryData


T = TypeVar("T", bound="PublicCheckoutRequestRegistryData")


@_attrs_define
class PublicCheckoutRequestRegistryData:
    """Q10 — `domain_name` → the fields that domain's registry demands beyond the registrant (`getTldRequirements` lists
    them per extension: ID / tax / company numbers, `.us` nexus, `.ca` legal type, registry acceptances …). Every
    `domain_register` / `domain_transfer` line is checked against its extension BEFORE anything is placed; a missing or
    invalid value is `422 REGISTRY_DATA_REQUIRED` with one `details[]` entry per problem (`domain`, `field`, `code`).
    Keys an extension does not declare are dropped. Write-only: never echoed on an order.

    """

    additional_properties: dict[str, RegistryData] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        for prop_name, prop in self.additional_properties.items():
            field_dict[prop_name] = prop.to_dict()

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.registry_data import RegistryData  # noqa: PLC0415

        d = dict(src_dict)
        public_checkout_request_registry_data = cls()

        additional_properties = {}
        for prop_name, prop_dict in d.items():
            additional_property = RegistryData.from_dict(prop_dict)

            additional_properties[prop_name] = additional_property

        public_checkout_request_registry_data.additional_properties = additional_properties
        return public_checkout_request_registry_data

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> RegistryData:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: RegistryData) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
