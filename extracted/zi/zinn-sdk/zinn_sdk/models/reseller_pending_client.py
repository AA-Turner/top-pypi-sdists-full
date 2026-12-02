from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ResellerPendingClient")


@_attrs_define
class ResellerPendingClient:
    """
    Attributes:
        client_org_id (UUID):
        client_name (str):
        since (datetime.datetime):
    """

    client_org_id: UUID
    client_name: str
    since: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        client_org_id = str(self.client_org_id)

        client_name = self.client_name

        since = self.since.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "client_org_id": client_org_id,
                "client_name": client_name,
                "since": since,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        client_org_id = UUID(d.pop("client_org_id"))

        client_name = d.pop("client_name")

        since = datetime.datetime.fromisoformat(d.pop("since"))

        reseller_pending_client = cls(
            client_org_id=client_org_id,
            client_name=client_name,
            since=since,
        )

        reseller_pending_client.additional_properties = d
        return reseller_pending_client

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
