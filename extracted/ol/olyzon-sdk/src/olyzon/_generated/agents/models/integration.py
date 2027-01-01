from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="Integration")


@_attrs_define
class Integration:
    """A toolkit the agent can use, for the session's person. Its `org` and
    `userId` are the session's: the policies compare `userId` with the
    caller's, so that no level reaches another person's accounts.

        Attributes:
            slug (str): A toolkit's slug, as Composio names it: `gmail`, `googlecalendar`.
            name (str):
            no_auth (bool): It needs no account: the agent uses it without a connection.
            connected (bool): The person has an active connection to it.
            org (str): The workspace (Clerk org) of the person.
            user_id (str): The person whose connections these are: the session's subject.
            logo_url (str | Unset):
    """

    slug: str
    name: str
    no_auth: bool
    connected: bool
    org: str
    user_id: str
    logo_url: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        slug = self.slug

        name = self.name

        no_auth = self.no_auth

        connected = self.connected

        org = self.org

        user_id = self.user_id

        logo_url = self.logo_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "slug": slug,
                "name": name,
                "noAuth": no_auth,
                "connected": connected,
                "org": org,
                "userId": user_id,
            }
        )
        if logo_url is not UNSET:
            field_dict["logoUrl"] = logo_url

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        slug = d.pop("slug")

        name = d.pop("name")

        no_auth = d.pop("noAuth")

        connected = d.pop("connected")

        org = d.pop("org")

        user_id = d.pop("userId")

        logo_url = d.pop("logoUrl", UNSET)

        integration = cls(
            slug=slug,
            name=name,
            no_auth=no_auth,
            connected=connected,
            org=org,
            user_id=user_id,
            logo_url=logo_url,
        )

        integration.additional_properties = d
        return integration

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
