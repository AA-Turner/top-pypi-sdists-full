from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.region_move_fee_payer import RegionMoveFeePayer

T = TypeVar("T", bound="RegionMoveFee")


@_attrs_define
class RegionMoveFee:
    """What the NEXT move of this site costs (P4-037, `docs/88` §1c), shown before the click. One move per site every 12
    months is free; then the `region_move` price row (USD 19.99, converted to the account currency), NET of tax. A
    reseller's client is never charged: the reseller pays at wholesale on its statement (`payer: reseller`, no amount
    shown).

        Attributes:
            free (bool):
            payer (RegionMoveFeePayer):
            amount_minor (int | None): Integer minor units, NET; null when free or when the reseller pays.
            currency (None | str): ISO 4217.
            next_free_on (datetime.datetime | None): When the next free move becomes available; null while it is available.
    """

    free: bool
    payer: RegionMoveFeePayer
    amount_minor: int | None
    currency: None | str
    next_free_on: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        free = self.free

        payer = self.payer.value

        amount_minor: int | None
        amount_minor = self.amount_minor

        currency: None | str
        currency = self.currency

        next_free_on: None | str
        if isinstance(self.next_free_on, datetime.datetime):
            next_free_on = self.next_free_on.isoformat()
        else:
            next_free_on = self.next_free_on

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "free": free,
                "payer": payer,
                "amount_minor": amount_minor,
                "currency": currency,
                "next_free_on": next_free_on,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        free = d.pop("free")

        payer = RegionMoveFeePayer(d.pop("payer"))

        def _parse_amount_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        amount_minor = _parse_amount_minor(d.pop("amount_minor"))

        def _parse_currency(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        currency = _parse_currency(d.pop("currency"))

        def _parse_next_free_on(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                next_free_on_type_0 = datetime.datetime.fromisoformat(data)

                return next_free_on_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        next_free_on = _parse_next_free_on(d.pop("next_free_on"))

        region_move_fee = cls(
            free=free,
            payer=payer,
            amount_minor=amount_minor,
            currency=currency,
            next_free_on=next_free_on,
        )

        region_move_fee.additional_properties = d
        return region_move_fee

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
