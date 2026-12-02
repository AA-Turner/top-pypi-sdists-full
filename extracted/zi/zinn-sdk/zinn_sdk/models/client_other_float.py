from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ClientOtherFloat")


@_attrs_define
class ClientOtherFloat:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        reseller_org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        currency (str):
        balance_minor (int):
        updated_at (datetime.datetime):
    """

    id: UUID
    reseller_org_id: UUID
    currency: str
    balance_minor: int
    updated_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        reseller_org_id = str(self.reseller_org_id)

        currency = self.currency

        balance_minor = self.balance_minor

        updated_at = self.updated_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "reseller_org_id": reseller_org_id,
                "currency": currency,
                "balance_minor": balance_minor,
                "updated_at": updated_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        reseller_org_id = UUID(d.pop("reseller_org_id"))

        currency = d.pop("currency")

        balance_minor = d.pop("balance_minor")

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        client_other_float = cls(
            id=id,
            reseller_org_id=reseller_org_id,
            currency=currency,
            balance_minor=balance_minor,
            updated_at=updated_at,
        )

        client_other_float.additional_properties = d
        return client_other_float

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
