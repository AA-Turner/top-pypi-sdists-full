from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.language import Language
from ..types import UNSET, Unset

T = TypeVar("T", bound="Profile")


@_attrs_define
class Profile:
    """The signed-in person's profile. Live (`@live`): a change made through
    this API is published to them, in each of their workspaces of this
    region, and to those workspaces' members as a change of the member.

        Attributes:
            id (str): A person's ID: Clerk's user ID.
            language (Language): The language a person reads the platform in: what notifications render
                their messages in. English unless they chose French.
            version (int): When Clerk last changed it, in milliseconds since the epoch: it grows at
                each change, so that a client hearing of changes (live updates) ignores
                one older than what it read. Never an `ETag`: the last write wins
                (docs/adr/0001).
            first_name (str | Unset):
            last_name (str | Unset):
            email (str | Unset): Their primary email, read-only.
            image_url (str | Unset):
            phone_number (str | Unset): A phone number, in E.164: the person's own, kept in their Clerk user's
                private metadata, which only this service writes. Only the countries
                notifications texts: the United States and Canada (`+1`, the North
                American plan) and France (`+33`).
    """

    id: str
    language: Language
    version: int
    first_name: str | Unset = UNSET
    last_name: str | Unset = UNSET
    email: str | Unset = UNSET
    image_url: str | Unset = UNSET
    phone_number: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        language = self.language.value

        version = self.version

        first_name = self.first_name

        last_name = self.last_name

        email = self.email

        image_url = self.image_url

        phone_number = self.phone_number

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "language": language,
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
        if phone_number is not UNSET:
            field_dict["phoneNumber"] = phone_number

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        language = Language(d.pop("language"))

        version = d.pop("version")

        first_name = d.pop("firstName", UNSET)

        last_name = d.pop("lastName", UNSET)

        email = d.pop("email", UNSET)

        image_url = d.pop("imageUrl", UNSET)

        phone_number = d.pop("phoneNumber", UNSET)

        profile = cls(
            id=id,
            language=language,
            version=version,
            first_name=first_name,
            last_name=last_name,
            email=email,
            image_url=image_url,
            phone_number=phone_number,
        )

        profile.additional_properties = d
        return profile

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
