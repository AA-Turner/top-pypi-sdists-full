from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="OrgSsoInput")


@_attrs_define
class OrgSsoInput:
    """An org's SAML identity provider - public metadata only (DAY-1005).

    Attributes:
        display_name (str):
        idp_entity_id (str): The identity provider's entity ID (issuer).
        sso_url (str): The identity provider's SAML sign-on URL (https).
        signing_certificate (str): The identity provider's X.509 signing certificate, PEM or base64. One certificate,
            not a chain.
        email_attribute (str | Unset):  Default: 'email'.
        enabled (bool | Unset):  Default: True.
    """

    display_name: str
    idp_entity_id: str
    sso_url: str
    signing_certificate: str
    email_attribute: str | Unset = "email"
    enabled: bool | Unset = True
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        display_name = self.display_name

        idp_entity_id = self.idp_entity_id

        sso_url = self.sso_url

        signing_certificate = self.signing_certificate

        email_attribute = self.email_attribute

        enabled = self.enabled

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "display_name": display_name,
                "idp_entity_id": idp_entity_id,
                "sso_url": sso_url,
                "signing_certificate": signing_certificate,
            }
        )
        if email_attribute is not UNSET:
            field_dict["email_attribute"] = email_attribute
        if enabled is not UNSET:
            field_dict["enabled"] = enabled

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        display_name = d.pop("display_name")

        idp_entity_id = d.pop("idp_entity_id")

        sso_url = d.pop("sso_url")

        signing_certificate = d.pop("signing_certificate")

        email_attribute = d.pop("email_attribute", UNSET)

        enabled = d.pop("enabled", UNSET)

        org_sso_input = cls(
            display_name=display_name,
            idp_entity_id=idp_entity_id,
            sso_url=sso_url,
            signing_certificate=signing_certificate,
            email_attribute=email_attribute,
            enabled=enabled,
        )

        org_sso_input.additional_properties = d
        return org_sso_input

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
