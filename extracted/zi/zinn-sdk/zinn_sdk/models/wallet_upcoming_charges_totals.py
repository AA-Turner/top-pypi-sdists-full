from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.wallet_upcoming_total import WalletUpcomingTotal


T = TypeVar("T", bound="WalletUpcomingChargesTotals")


@_attrs_define
class WalletUpcomingChargesTotals:
    """
    Attributes:
        zinn_credit (WalletUpcomingTotal):
        wallet (WalletUpcomingTotal):
    """

    zinn_credit: WalletUpcomingTotal
    wallet: WalletUpcomingTotal

    def to_dict(self) -> dict[str, Any]:
        zinn_credit = self.zinn_credit.to_dict()

        wallet = self.wallet.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "zinn_credit": zinn_credit,
                "wallet": wallet,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.wallet_upcoming_total import WalletUpcomingTotal  # noqa: PLC0415

        d = dict(src_dict)
        zinn_credit = WalletUpcomingTotal.from_dict(d.pop("zinn_credit"))

        wallet = WalletUpcomingTotal.from_dict(d.pop("wallet"))

        wallet_upcoming_charges_totals = cls(
            zinn_credit=zinn_credit,
            wallet=wallet,
        )

        return wallet_upcoming_charges_totals
