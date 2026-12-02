from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ResellerClientWalletOpen")


@_attrs_define
class ResellerClientWalletOpen:
    """A reseller opening (or adding to) a client's float. `currency` decides which float — a EUR float is not a USD one
    and there is no rate at which merging them is safe.

        Attributes:
            client_org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            currency (str):
            amount_minor (int): Strictly positive. Opening a float is a DEPOSIT; taking money off a client is a correction
                and belongs on the adjustments endpoint, which has the below-zero guard and an existing balance to check it
                against.
            reason (str): The client reads this on their own statement of account.
    """

    client_org_id: UUID
    currency: str
    amount_minor: int
    reason: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        client_org_id = str(self.client_org_id)

        currency = self.currency

        amount_minor = self.amount_minor

        reason = self.reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "client_org_id": client_org_id,
                "currency": currency,
                "amount_minor": amount_minor,
                "reason": reason,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        client_org_id = UUID(d.pop("client_org_id"))

        currency = d.pop("currency")

        amount_minor = d.pop("amount_minor")

        reason = d.pop("reason")

        reseller_client_wallet_open = cls(
            client_org_id=client_org_id,
            currency=currency,
            amount_minor=amount_minor,
            reason=reason,
        )

        reseller_client_wallet_open.additional_properties = d
        return reseller_client_wallet_open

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
