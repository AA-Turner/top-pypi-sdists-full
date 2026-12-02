from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="StoreConnectAuthorized")


@_attrs_define
class StoreConnectAuthorized:
    """
    Attributes:
        code (str): zouc_… — single use, ten minutes.
        redirect_to (str): The plugin's return URL; add `code` and `state`.
        site_host (str):
        expires_at (datetime.datetime):
    """

    code: str
    redirect_to: str
    site_host: str
    expires_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        redirect_to = self.redirect_to

        site_host = self.site_host

        expires_at = self.expires_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "redirect_to": redirect_to,
                "site_host": site_host,
                "expires_at": expires_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        redirect_to = d.pop("redirect_to")

        site_host = d.pop("site_host")

        expires_at = datetime.datetime.fromisoformat(d.pop("expires_at"))

        store_connect_authorized = cls(
            code=code,
            redirect_to=redirect_to,
            site_host=site_host,
            expires_at=expires_at,
        )

        store_connect_authorized.additional_properties = d
        return store_connect_authorized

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
