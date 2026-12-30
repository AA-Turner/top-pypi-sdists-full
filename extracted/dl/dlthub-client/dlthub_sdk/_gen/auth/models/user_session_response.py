from __future__ import annotations

# Python internals
from collections.abc import Mapping
from typing import Any, Self, TypeVar
from uuid import UUID

# Other libraries
from attrs import define as _attrs_define, field as _attrs_field

T = TypeVar("T", bound="UserSessionResponse")


@_attrs_define
class UserSessionResponse:
    """
    Attributes:
        email (str):
        id (UUID):
        jwt (str):
        refresh_token (str):
    """

    email: str
    id: UUID
    jwt: str
    refresh_token: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        email = self.email

        id = str(self.id)

        jwt = self.jwt

        refresh_token = self.refresh_token

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "email": email,
                "id": id,
                "jwt": jwt,
                "refresh_token": refresh_token,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        d = dict(src_dict)
        email = d.pop("email")

        id = UUID(d.pop("id"))

        jwt = d.pop("jwt")

        refresh_token = d.pop("refresh_token")

        user_session_response = cls(
            email=email,
            id=id,
            jwt=jwt,
            refresh_token=refresh_token,
        )

        user_session_response.additional_properties = d
        return user_session_response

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
