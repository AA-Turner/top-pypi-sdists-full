from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.integration_connection import IntegrationConnection


T = TypeVar("T", bound="IntegrationDetails")


@_attrs_define
class IntegrationDetails:
    """A toolkit, with the person's accounts of it.

    Attributes:
        slug (str): A toolkit's slug, as Composio names it: `gmail`, `googlecalendar`.
        name (str):
        no_auth (bool): It needs no account: the agent uses it without a connection.
        connected (bool): The person has an active connection to it.
        org (str): The workspace (Clerk org) of the person.
        user_id (str): The person whose connections these are: the session's subject.
        connections (list[IntegrationConnection]):
        logo_url (str | Unset):
    """

    slug: str
    name: str
    no_auth: bool
    connected: bool
    org: str
    user_id: str
    connections: list[IntegrationConnection]
    logo_url: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.integration_connection import IntegrationConnection  # noqa: PLC0415

        slug = self.slug

        name = self.name

        no_auth = self.no_auth

        connected = self.connected

        org = self.org

        user_id = self.user_id

        connections = []
        for connections_item_data in self.connections:
            connections_item = connections_item_data.to_dict()
            connections.append(connections_item)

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
                "connections": connections,
            }
        )
        if logo_url is not UNSET:
            field_dict["logoUrl"] = logo_url

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.integration_connection import IntegrationConnection  # noqa: PLC0415

        d = dict(src_dict)
        slug = d.pop("slug")

        name = d.pop("name")

        no_auth = d.pop("noAuth")

        connected = d.pop("connected")

        org = d.pop("org")

        user_id = d.pop("userId")

        connections = []
        _connections = d.pop("connections")
        for connections_item_data in _connections:
            connections_item = IntegrationConnection.from_dict(connections_item_data)

            connections.append(connections_item)

        logo_url = d.pop("logoUrl", UNSET)

        integration_details = cls(
            slug=slug,
            name=name,
            no_auth=no_auth,
            connected=connected,
            org=org,
            user_id=user_id,
            connections=connections,
            logo_url=logo_url,
        )

        integration_details.additional_properties = d
        return integration_details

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
