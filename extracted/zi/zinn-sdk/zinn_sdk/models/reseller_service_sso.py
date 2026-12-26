from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ResellerServiceSso")


@_attrs_define
class ResellerServiceSso:
    """
    Attributes:
        url (str): Open this in the client's browser. The single-use ticket is in the URL fragment, so it never reaches
            a server log. Redeem once, within `expires_at`.
        expires_at (datetime.datetime):
        client_org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        account_created (bool | Unset): True when this sign-on created the client's account just in time from
            `client_email`; false when the client already had an account holder.
    """

    url: str
    expires_at: datetime.datetime
    client_org_id: UUID | Unset = UNSET
    account_created: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        url = self.url

        expires_at = self.expires_at.isoformat()

        client_org_id: str | Unset = UNSET
        if not isinstance(self.client_org_id, Unset):
            client_org_id = str(self.client_org_id)

        account_created = self.account_created

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "url": url,
                "expires_at": expires_at,
            }
        )
        if client_org_id is not UNSET:
            field_dict["client_org_id"] = client_org_id
        if account_created is not UNSET:
            field_dict["account_created"] = account_created

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        url = d.pop("url")

        expires_at = datetime.datetime.fromisoformat(d.pop("expires_at"))

        _client_org_id = d.pop("client_org_id", UNSET)
        client_org_id: UUID | Unset
        if isinstance(_client_org_id, Unset):
            client_org_id = UNSET
        else:
            client_org_id = UUID(_client_org_id)

        account_created = d.pop("account_created", UNSET)

        reseller_service_sso = cls(
            url=url,
            expires_at=expires_at,
            client_org_id=client_org_id,
            account_created=account_created,
        )

        reseller_service_sso.additional_properties = d
        return reseller_service_sso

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
