from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

T = TypeVar("T", bound="ResellerAiClient")


@_attrs_define
class ResellerAiClient:
    """
    Attributes:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        name (str):
        balance_micros (int): The client's OWN AI credit, USD micros. Their money, not yours.
        status (str):
    """

    org_id: UUID
    name: str
    balance_micros: int
    status: str

    def to_dict(self) -> dict[str, Any]:
        org_id = str(self.org_id)

        name = self.name

        balance_micros = self.balance_micros

        status = self.status

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "org_id": org_id,
                "name": name,
                "balance_micros": balance_micros,
                "status": status,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        org_id = UUID(d.pop("org_id"))

        name = d.pop("name")

        balance_micros = d.pop("balance_micros")

        status = d.pop("status")

        reseller_ai_client = cls(
            org_id=org_id,
            name=name,
            balance_micros=balance_micros,
            status=status,
        )

        return reseller_ai_client
