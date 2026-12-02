from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.member_client_access_clients_item import MemberClientAccessClientsItem


T = TypeVar("T", bound="MemberClientAccess")


@_attrs_define
class MemberClientAccess:
    """Which client accounts a team member of a reseller or agency may reach (ANS-147). Unlimited (the default), a member
    reaches the organisation and every client account under it. Limited, they reach the organisation plus the named
    client accounts (and their own sub-accounts) only, and they cannot invite, remove or re-role members, change
    anyone's client access, or create API keys.

        Attributes:
            user_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            limited (bool):
            client_org_ids (list[UUID]): The named client accounts, sorted. Empty when not limited.
            clients (list[MemberClientAccessClientsItem]): The named client accounts that still exist, with their names.
    """

    user_id: UUID
    limited: bool
    client_org_ids: list[UUID]
    clients: list[MemberClientAccessClientsItem]

    def to_dict(self) -> dict[str, Any]:
        user_id = str(self.user_id)

        limited = self.limited

        client_org_ids = []
        for client_org_ids_item_data in self.client_org_ids:
            client_org_ids_item = str(client_org_ids_item_data)
            client_org_ids.append(client_org_ids_item)

        clients = []
        for clients_item_data in self.clients:
            clients_item = clients_item_data.to_dict()
            clients.append(clients_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "user_id": user_id,
                "limited": limited,
                "client_org_ids": client_org_ids,
                "clients": clients,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.member_client_access_clients_item import MemberClientAccessClientsItem  # noqa: PLC0415

        d = dict(src_dict)
        user_id = UUID(d.pop("user_id"))

        limited = d.pop("limited")

        client_org_ids = []
        _client_org_ids = d.pop("client_org_ids")
        for client_org_ids_item_data in _client_org_ids:
            client_org_ids_item = UUID(client_org_ids_item_data)

            client_org_ids.append(client_org_ids_item)

        clients = []
        _clients = d.pop("clients")
        for clients_item_data in _clients:
            clients_item = MemberClientAccessClientsItem.from_dict(clients_item_data)

            clients.append(clients_item)

        member_client_access = cls(
            user_id=user_id,
            limited=limited,
            client_org_ids=client_org_ids,
            clients=clients,
        )

        return member_client_access
