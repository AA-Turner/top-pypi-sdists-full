from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminSecurityInfo")


@_attrs_define
class AdminSecurityInfo:
    """Account-security facts sourced from Keycloak. Until the Keycloak admin read is wired these are conservative defaults
    (mfa false, no session data).

        Attributes:
            mfa_enabled (bool):
            active_sessions (int):
            passkeys (int):
            last_login_at (datetime.datetime | None | Unset):
            last_login_ip (str | Unset):
    """

    mfa_enabled: bool
    active_sessions: int
    passkeys: int
    last_login_at: datetime.datetime | None | Unset = UNSET
    last_login_ip: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        mfa_enabled = self.mfa_enabled

        active_sessions = self.active_sessions

        passkeys = self.passkeys

        last_login_at: None | str | Unset
        if isinstance(self.last_login_at, Unset):
            last_login_at = UNSET
        elif isinstance(self.last_login_at, datetime.datetime):
            last_login_at = self.last_login_at.isoformat()
        else:
            last_login_at = self.last_login_at

        last_login_ip = self.last_login_ip

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "mfa_enabled": mfa_enabled,
                "active_sessions": active_sessions,
                "passkeys": passkeys,
            }
        )
        if last_login_at is not UNSET:
            field_dict["last_login_at"] = last_login_at
        if last_login_ip is not UNSET:
            field_dict["last_login_ip"] = last_login_ip

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        mfa_enabled = d.pop("mfa_enabled")

        active_sessions = d.pop("active_sessions")

        passkeys = d.pop("passkeys")

        def _parse_last_login_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_login_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_login_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_login_at = _parse_last_login_at(d.pop("last_login_at", UNSET))

        last_login_ip = d.pop("last_login_ip", UNSET)

        admin_security_info = cls(
            mfa_enabled=mfa_enabled,
            active_sessions=active_sessions,
            passkeys=passkeys,
            last_login_at=last_login_at,
            last_login_ip=last_login_ip,
        )

        admin_security_info.additional_properties = d
        return admin_security_info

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
