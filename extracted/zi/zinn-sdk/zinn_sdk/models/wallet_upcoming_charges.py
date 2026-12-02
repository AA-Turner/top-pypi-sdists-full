from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.wallet_upcoming_charges_charges_item import WalletUpcomingChargesChargesItem
    from ..models.wallet_upcoming_charges_totals import WalletUpcomingChargesTotals


T = TypeVar("T", bound="WalletUpcomingCharges")


@_attrs_define
class WalletUpcomingCharges:
    """
    Attributes:
        horizon_days (int):
        charges (list[WalletUpcomingChargesChargesItem]):
        totals (WalletUpcomingChargesTotals):
    """

    horizon_days: int
    charges: list[WalletUpcomingChargesChargesItem]
    totals: WalletUpcomingChargesTotals

    def to_dict(self) -> dict[str, Any]:
        horizon_days = self.horizon_days

        charges = []
        for charges_item_data in self.charges:
            charges_item = charges_item_data.to_dict()
            charges.append(charges_item)

        totals = self.totals.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "horizon_days": horizon_days,
                "charges": charges,
                "totals": totals,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.wallet_upcoming_charges_charges_item import WalletUpcomingChargesChargesItem  # noqa: PLC0415
        from ..models.wallet_upcoming_charges_totals import WalletUpcomingChargesTotals  # noqa: PLC0415

        d = dict(src_dict)
        horizon_days = d.pop("horizon_days")

        charges = []
        _charges = d.pop("charges")
        for charges_item_data in _charges:
            charges_item = WalletUpcomingChargesChargesItem.from_dict(charges_item_data)

            charges.append(charges_item)

        totals = WalletUpcomingChargesTotals.from_dict(d.pop("totals"))

        wallet_upcoming_charges = cls(
            horizon_days=horizon_days,
            charges=charges,
            totals=totals,
        )

        return wallet_upcoming_charges
