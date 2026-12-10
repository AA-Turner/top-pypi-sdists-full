from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="OrgScimIssued")


@_attrs_define
class OrgScimIssued:
    """
    Attributes:
        configured (bool):
        base_url (str): The SCIM base URL for the identity provider.
        token_prefix (None | str):
        created_at (datetime.datetime | None):
        last_used_at (datetime.datetime | None):
        users_active (int):
        users_inactive (int):
        token (str): Shown once; only its hash is kept.
    """

    configured: bool
    base_url: str
    token_prefix: None | str
    created_at: datetime.datetime | None
    last_used_at: datetime.datetime | None
    users_active: int
    users_inactive: int
    token: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        configured = self.configured

        base_url = self.base_url

        token_prefix: None | str
        token_prefix = self.token_prefix

        created_at: None | str
        if isinstance(self.created_at, datetime.datetime):
            created_at = self.created_at.isoformat()
        else:
            created_at = self.created_at

        last_used_at: None | str
        if isinstance(self.last_used_at, datetime.datetime):
            last_used_at = self.last_used_at.isoformat()
        else:
            last_used_at = self.last_used_at

        users_active = self.users_active

        users_inactive = self.users_inactive

        token = self.token

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "configured": configured,
                "base_url": base_url,
                "token_prefix": token_prefix,
                "created_at": created_at,
                "last_used_at": last_used_at,
                "users_active": users_active,
                "users_inactive": users_inactive,
                "token": token,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        configured = d.pop("configured")

        base_url = d.pop("base_url")

        def _parse_token_prefix(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        token_prefix = _parse_token_prefix(d.pop("token_prefix"))

        def _parse_created_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                created_at_type_0 = datetime.datetime.fromisoformat(data)

                return created_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        created_at = _parse_created_at(d.pop("created_at"))

        def _parse_last_used_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_used_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_used_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_used_at = _parse_last_used_at(d.pop("last_used_at"))

        users_active = d.pop("users_active")

        users_inactive = d.pop("users_inactive")

        token = d.pop("token")

        org_scim_issued = cls(
            configured=configured,
            base_url=base_url,
            token_prefix=token_prefix,
            created_at=created_at,
            last_used_at=last_used_at,
            users_active=users_active,
            users_inactive=users_inactive,
            token=token,
        )

        org_scim_issued.additional_properties = d
        return org_scim_issued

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
