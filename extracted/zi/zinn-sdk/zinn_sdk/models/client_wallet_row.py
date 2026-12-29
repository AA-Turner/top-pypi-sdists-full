from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ClientWalletRow")


@_attrs_define
class ClientWalletRow:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        client_org_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        currency (str):
        balance_minor (int):
        updated_at (datetime.datetime):
        account_stopped (bool): The client's account is closed or stopped. They cannot top up themselves. You can still
            correct their balance, so check before you add credit.
    """

    id: UUID
    client_org_id: UUID
    currency: str
    balance_minor: int
    updated_at: datetime.datetime
    account_stopped: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        client_org_id = str(self.client_org_id)

        currency = self.currency

        balance_minor = self.balance_minor

        updated_at = self.updated_at.isoformat()

        account_stopped = self.account_stopped

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "client_org_id": client_org_id,
                "currency": currency,
                "balance_minor": balance_minor,
                "updated_at": updated_at,
                "account_stopped": account_stopped,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        client_org_id = UUID(d.pop("client_org_id"))

        currency = d.pop("currency")

        balance_minor = d.pop("balance_minor")

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        account_stopped = d.pop("account_stopped")

        client_wallet_row = cls(
            id=id,
            client_org_id=client_org_id,
            currency=currency,
            balance_minor=balance_minor,
            updated_at=updated_at,
            account_stopped=account_stopped,
        )

        client_wallet_row.additional_properties = d
        return client_wallet_row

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
