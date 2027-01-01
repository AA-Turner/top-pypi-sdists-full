from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="NewProfileApiKey")


@_attrs_define
class NewProfileApiKey:
    """A person's API key to create.

    Attributes:
        name (str): What a key is called, for the people who see it listed. Not blank.
        scopes (list[str] | Unset): From `GET /v1/profile/api-keys/scopes`: what the key may do, within
            what its person holds. Absent or empty: everything its person holds,
            or, from a first-party app, everything the person granted the app.
        expires_in_days (int | Unset): How many days a key lasts: mandatory, at most a year.
    """

    name: str
    scopes: list[str] | Unset = UNSET
    expires_in_days: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        scopes: list[str] | Unset = UNSET
        if not isinstance(self.scopes, Unset):
            scopes = self.scopes

        expires_in_days = self.expires_in_days

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
            }
        )
        if scopes is not UNSET:
            field_dict["scopes"] = scopes
        if expires_in_days is not UNSET:
            field_dict["expiresInDays"] = expires_in_days

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        scopes = cast(list[str], d.pop("scopes", UNSET))

        expires_in_days = d.pop("expiresInDays", UNSET)

        new_profile_api_key = cls(
            name=name,
            scopes=scopes,
            expires_in_days=expires_in_days,
        )

        new_profile_api_key.additional_properties = d
        return new_profile_api_key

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
