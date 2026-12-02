from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.client_wallet_held_total import ClientWalletHeldTotal
    from ..models.client_wallet_row import ClientWalletRow


T = TypeVar("T", bound="ClientWalletSummary")


@_attrs_define
class ClientWalletSummary:
    """
    Attributes:
        wallets (list[ClientWalletRow]):
        held_totals (list[ClientWalletHeldTotal]): ⛔ A list, not a number. One figure summed across currencies is wrong
            in all of them, and it is the figure a reseller would put in their accounts.
        total (int): How many floats exist. ⛔ `held_totals` is computed over ALL of them while `wallets` is a capped
            window, so a client reading the list without this would see a total that reconciles with nothing they can page
            through.
        returned (int): How many `wallets` this response carries.
    """

    wallets: list[ClientWalletRow]
    held_totals: list[ClientWalletHeldTotal]
    total: int
    returned: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        wallets = []
        for wallets_item_data in self.wallets:
            wallets_item = wallets_item_data.to_dict()
            wallets.append(wallets_item)

        held_totals = []
        for held_totals_item_data in self.held_totals:
            held_totals_item = held_totals_item_data.to_dict()
            held_totals.append(held_totals_item)

        total = self.total

        returned = self.returned

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "wallets": wallets,
                "held_totals": held_totals,
                "total": total,
                "returned": returned,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.client_wallet_held_total import ClientWalletHeldTotal  # noqa: PLC0415
        from ..models.client_wallet_row import ClientWalletRow  # noqa: PLC0415

        d = dict(src_dict)
        wallets = []
        _wallets = d.pop("wallets")
        for wallets_item_data in _wallets:
            wallets_item = ClientWalletRow.from_dict(wallets_item_data)

            wallets.append(wallets_item)

        held_totals = []
        _held_totals = d.pop("held_totals")
        for held_totals_item_data in _held_totals:
            held_totals_item = ClientWalletHeldTotal.from_dict(held_totals_item_data)

            held_totals.append(held_totals_item)

        total = d.pop("total")

        returned = d.pop("returned")

        client_wallet_summary = cls(
            wallets=wallets,
            held_totals=held_totals,
            total=total,
            returned=returned,
        )

        client_wallet_summary.additional_properties = d
        return client_wallet_summary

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
