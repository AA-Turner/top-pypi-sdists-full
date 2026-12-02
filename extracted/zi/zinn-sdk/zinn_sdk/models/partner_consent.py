from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="PartnerConsent")


@_attrs_define
class PartnerConsent:
    """
    Attributes:
        partner (str):
        customer_email (str):
        org_id (UUID):
        org_name (str):
        expires_at (datetime.datetime):
        scopes (list[str]): The permissions the partner would hold in this organization.
    """

    partner: str
    customer_email: str
    org_id: UUID
    org_name: str
    expires_at: datetime.datetime
    scopes: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        partner = self.partner

        customer_email = self.customer_email

        org_id = str(self.org_id)

        org_name = self.org_name

        expires_at = self.expires_at.isoformat()

        scopes = self.scopes

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "partner": partner,
                "customer_email": customer_email,
                "org_id": org_id,
                "org_name": org_name,
                "expires_at": expires_at,
                "scopes": scopes,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        partner = d.pop("partner")

        customer_email = d.pop("customer_email")

        org_id = UUID(d.pop("org_id"))

        org_name = d.pop("org_name")

        expires_at = datetime.datetime.fromisoformat(d.pop("expires_at"))

        scopes = cast(list[str], d.pop("scopes"))

        partner_consent = cls(
            partner=partner,
            customer_email=customer_email,
            org_id=org_id,
            org_name=org_name,
            expires_at=expires_at,
            scopes=scopes,
        )

        partner_consent.additional_properties = d
        return partner_consent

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
