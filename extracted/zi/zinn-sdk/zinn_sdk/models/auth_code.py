from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AuthCode")


@_attrs_define
class AuthCode:
    """
    Attributes:
        auth_code (str): The EPP/auth code. **A credential** — it authorizes moving the domain to another registrar. Do
            not store, log or display it beyond the confirmation that requested it.
        expires_at (datetime.datetime): How long to treat the displayed code as current. A presentation bound, not a
            promise of invalidation — most registrars do not publish a real lifetime.
    """

    auth_code: str
    expires_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        auth_code = self.auth_code

        expires_at = self.expires_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "auth_code": auth_code,
                "expires_at": expires_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        auth_code = d.pop("auth_code")

        expires_at = datetime.datetime.fromisoformat(d.pop("expires_at"))

        auth_code = cls(
            auth_code=auth_code,
            expires_at=expires_at,
        )

        auth_code.additional_properties = d
        return auth_code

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
