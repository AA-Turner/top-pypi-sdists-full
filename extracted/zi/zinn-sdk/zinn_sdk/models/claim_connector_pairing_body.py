from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ClaimConnectorPairingBody")


@_attrs_define
class ClaimConnectorPairingBody:
    """
    Attributes:
        code (str):
        site_url (str):
        username (str):
        application_password (str):
        site_name (str | Unset):
    """

    code: str
    site_url: str
    username: str
    application_password: str
    site_name: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        site_url = self.site_url

        username = self.username

        application_password = self.application_password

        site_name = self.site_name

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "site_url": site_url,
                "username": username,
                "application_password": application_password,
            }
        )
        if site_name is not UNSET:
            field_dict["site_name"] = site_name

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        site_url = d.pop("site_url")

        username = d.pop("username")

        application_password = d.pop("application_password")

        site_name = d.pop("site_name", UNSET)

        claim_connector_pairing_body = cls(
            code=code,
            site_url=site_url,
            username=username,
            application_password=application_password,
            site_name=site_name,
        )

        claim_connector_pairing_body.additional_properties = d
        return claim_connector_pairing_body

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
