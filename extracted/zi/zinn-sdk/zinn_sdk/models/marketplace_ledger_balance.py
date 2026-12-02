from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="MarketplaceLedgerBalance")


@_attrs_define
class MarketplaceLedgerBalance:
    """Computed by the database over EVERY entry, never summed from the page above it — a paginated list summed in a client
    is wrong from the second page onward, and wrong about the vendor's own money.

        Attributes:
            pending_minor (int): Held — the buyer has not accepted yet.
            released_minor (int): Accepted and payable — what the next weekly payout run will pay.
            paid_minor (int):
    """

    pending_minor: int
    released_minor: int
    paid_minor: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        pending_minor = self.pending_minor

        released_minor = self.released_minor

        paid_minor = self.paid_minor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "pending_minor": pending_minor,
                "released_minor": released_minor,
                "paid_minor": paid_minor,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        pending_minor = d.pop("pending_minor")

        released_minor = d.pop("released_minor")

        paid_minor = d.pop("paid_minor")

        marketplace_ledger_balance = cls(
            pending_minor=pending_minor,
            released_minor=released_minor,
            paid_minor=paid_minor,
        )

        marketplace_ledger_balance.additional_properties = d
        return marketplace_ledger_balance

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
