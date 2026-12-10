from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="OrgSsoServiceProvider")


@_attrs_define
class OrgSsoServiceProvider:
    """
    Attributes:
        sp_entity_id (str):
        acs_url (str):
        sp_metadata_url (str):
        idp_hint (str):
    """

    sp_entity_id: str
    acs_url: str
    sp_metadata_url: str
    idp_hint: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        sp_entity_id = self.sp_entity_id

        acs_url = self.acs_url

        sp_metadata_url = self.sp_metadata_url

        idp_hint = self.idp_hint

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "sp_entity_id": sp_entity_id,
                "acs_url": acs_url,
                "sp_metadata_url": sp_metadata_url,
                "idp_hint": idp_hint,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        sp_entity_id = d.pop("sp_entity_id")

        acs_url = d.pop("acs_url")

        sp_metadata_url = d.pop("sp_metadata_url")

        idp_hint = d.pop("idp_hint")

        org_sso_service_provider = cls(
            sp_entity_id=sp_entity_id,
            acs_url=acs_url,
            sp_metadata_url=sp_metadata_url,
            idp_hint=idp_hint,
        )

        org_sso_service_provider.additional_properties = d
        return org_sso_service_provider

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
