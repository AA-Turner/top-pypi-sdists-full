from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="MemberClientAccessChange")


@_attrs_define
class MemberClientAccessChange:
    """
    Attributes:
        limited (bool): `false` lifts the limit (the member reaches every client account again). `true` limits them to
            `client_org_ids`; an empty list means the organisation only, never "no limit".
        client_org_ids (list[UUID] | Unset): Client accounts of this organisation (any depth below it).
    """

    limited: bool
    client_org_ids: list[UUID] | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        limited = self.limited

        client_org_ids: list[str] | Unset = UNSET
        if not isinstance(self.client_org_ids, Unset):
            client_org_ids = []
            for client_org_ids_item_data in self.client_org_ids:
                client_org_ids_item = str(client_org_ids_item_data)
                client_org_ids.append(client_org_ids_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "limited": limited,
            }
        )
        if client_org_ids is not UNSET:
            field_dict["client_org_ids"] = client_org_ids

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        limited = d.pop("limited")

        _client_org_ids = d.pop("client_org_ids", UNSET)
        client_org_ids: list[UUID] | Unset = UNSET
        if _client_org_ids is not UNSET:
            client_org_ids = []
            for client_org_ids_item_data in _client_org_ids:
                client_org_ids_item = UUID(client_org_ids_item_data)

                client_org_ids.append(client_org_ids_item)

        member_client_access_change = cls(
            limited=limited,
            client_org_ids=client_org_ids,
        )

        return member_client_access_change
