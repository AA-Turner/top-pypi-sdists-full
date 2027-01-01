from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..models.session_user_kind import SessionUserKind
from ..types import UNSET, Unset






T = TypeVar("T", bound="SessionUser")



@_attrs_define
class SessionUser:
    """ 
        Attributes:
            username (str):
            display_name (str):
            kind (SessionUserKind): How the session began. A `forge` session started with a connected
                forge account and can't disconnect a forge or add a passkey while one
                is registered, or remove the last passkey. A request with a personal API token and no cookie
                reports `passkey`.
            signed_in_with (str | Unset): The name of the forge a `forge` session started with, to show as it
                is. Absent for a passkey session.
     """

    username: str
    display_name: str
    kind: SessionUserKind
    signed_in_with: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        username = self.username

        display_name = self.display_name

        kind = self.kind.value

        signed_in_with = self.signed_in_with


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "username": username,
            "displayName": display_name,
            "kind": kind,
        })
        if signed_in_with is not UNSET:
            field_dict["signedInWith"] = signed_in_with

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        username = d.pop("username")

        display_name = d.pop("displayName")

        kind = SessionUserKind(d.pop("kind"))




        signed_in_with = d.pop("signedInWith", UNSET)

        session_user = cls(
            username=username,
            display_name=display_name,
            kind=kind,
            signed_in_with=signed_in_with,
        )


        session_user.additional_properties = d
        return session_user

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
