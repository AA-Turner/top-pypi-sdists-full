from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="OrgSsoConnectionType0")


@_attrs_define
class OrgSsoConnectionType0:
    """
    Attributes:
        display_name (str):
        idp_entity_id (str):
        sso_url (str):
        signing_certificate (str):
        email_attribute (str):
        enabled (bool):
        updated_at (datetime.datetime):
    """

    display_name: str
    idp_entity_id: str
    sso_url: str
    signing_certificate: str
    email_attribute: str
    enabled: bool
    updated_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        display_name = self.display_name

        idp_entity_id = self.idp_entity_id

        sso_url = self.sso_url

        signing_certificate = self.signing_certificate

        email_attribute = self.email_attribute

        enabled = self.enabled

        updated_at = self.updated_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "display_name": display_name,
                "idp_entity_id": idp_entity_id,
                "sso_url": sso_url,
                "signing_certificate": signing_certificate,
                "email_attribute": email_attribute,
                "enabled": enabled,
                "updated_at": updated_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        display_name = d.pop("display_name")

        idp_entity_id = d.pop("idp_entity_id")

        sso_url = d.pop("sso_url")

        signing_certificate = d.pop("signing_certificate")

        email_attribute = d.pop("email_attribute")

        enabled = d.pop("enabled")

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        org_sso_connection_type_0 = cls(
            display_name=display_name,
            idp_entity_id=idp_entity_id,
            sso_url=sso_url,
            signing_certificate=signing_certificate,
            email_attribute=email_attribute,
            enabled=enabled,
            updated_at=updated_at,
        )

        org_sso_connection_type_0.additional_properties = d
        return org_sso_connection_type_0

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
