from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.role import Role
from ..types import UNSET, Unset

T = TypeVar("T", bound="Member")


@_attrs_define
class Member:
    """A member of the session's workspace. Live (`@live`): a change of their
    role, their removal, or of their names or picture (their profile), made
    through this API, is published to the workspace's members.

        Attributes:
            user_id (str): A person's ID: Clerk's user ID.
            role (Role): A role in a workspace: Clerk's two.
            joined_at (datetime.datetime): When they joined the workspace.
            version (int): When Clerk last changed it, in milliseconds since the epoch: it grows at
                each change, so that a client hearing of changes (live updates) ignores
                one older than what it read. Never an `ETag`: the last write wins
                (docs/adr/0001).
            first_name (str | Unset):
            last_name (str | Unset):
            email (str | Unset): Their primary email, when it is one (not a phone or a username).
            image_url (str | Unset):
    """

    user_id: str
    role: Role
    joined_at: datetime.datetime
    version: int
    first_name: str | Unset = UNSET
    last_name: str | Unset = UNSET
    email: str | Unset = UNSET
    image_url: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        user_id = self.user_id

        role = self.role.value

        joined_at = self.joined_at.isoformat()

        version = self.version

        first_name = self.first_name

        last_name = self.last_name

        email = self.email

        image_url = self.image_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "userId": user_id,
                "role": role,
                "joinedAt": joined_at,
                "version": version,
            }
        )
        if first_name is not UNSET:
            field_dict["firstName"] = first_name
        if last_name is not UNSET:
            field_dict["lastName"] = last_name
        if email is not UNSET:
            field_dict["email"] = email
        if image_url is not UNSET:
            field_dict["imageUrl"] = image_url

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        user_id = d.pop("userId")

        role = Role(d.pop("role"))

        joined_at = datetime.datetime.fromisoformat(d.pop("joinedAt"))

        version = d.pop("version")

        first_name = d.pop("firstName", UNSET)

        last_name = d.pop("lastName", UNSET)

        email = d.pop("email", UNSET)

        image_url = d.pop("imageUrl", UNSET)

        member = cls(
            user_id=user_id,
            role=role,
            joined_at=joined_at,
            version=version,
            first_name=first_name,
            last_name=last_name,
            email=email,
            image_url=image_url,
        )

        member.additional_properties = d
        return member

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
