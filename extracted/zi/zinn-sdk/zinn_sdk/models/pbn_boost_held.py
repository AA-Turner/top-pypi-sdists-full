from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

T = TypeVar("T", bound="PbnBoostHeld")


@_attrs_define
class PbnBoostHeld:
    """
    Attributes:
        purchase_id (UUID):
        level (int):
        extra_code (str):
        renews (bool):
        renews_on (datetime.date | None):
        ends_on (datetime.date | None): The last day a boost whose removal is scheduled works.
        amount_minor (int): What the current month was billed, in minor units of `currency`.
        currency (str):
        comp (bool): True for a staff organization, which is not charged.
    """

    purchase_id: UUID
    level: int
    extra_code: str
    renews: bool
    renews_on: datetime.date | None
    ends_on: datetime.date | None
    amount_minor: int
    currency: str
    comp: bool

    def to_dict(self) -> dict[str, Any]:
        purchase_id = str(self.purchase_id)

        level = self.level

        extra_code = self.extra_code

        renews = self.renews

        renews_on: None | str
        if isinstance(self.renews_on, datetime.date):
            renews_on = self.renews_on.isoformat()
        else:
            renews_on = self.renews_on

        ends_on: None | str
        if isinstance(self.ends_on, datetime.date):
            ends_on = self.ends_on.isoformat()
        else:
            ends_on = self.ends_on

        amount_minor = self.amount_minor

        currency = self.currency

        comp = self.comp

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "purchase_id": purchase_id,
                "level": level,
                "extra_code": extra_code,
                "renews": renews,
                "renews_on": renews_on,
                "ends_on": ends_on,
                "amount_minor": amount_minor,
                "currency": currency,
                "comp": comp,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        purchase_id = UUID(d.pop("purchase_id"))

        level = d.pop("level")

        extra_code = d.pop("extra_code")

        renews = d.pop("renews")

        def _parse_renews_on(data: object) -> datetime.date | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                renews_on_type_0 = datetime.date.fromisoformat(data)

                return renews_on_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None, data)

        renews_on = _parse_renews_on(d.pop("renews_on"))

        def _parse_ends_on(data: object) -> datetime.date | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ends_on_type_0 = datetime.date.fromisoformat(data)

                return ends_on_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None, data)

        ends_on = _parse_ends_on(d.pop("ends_on"))

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        comp = d.pop("comp")

        pbn_boost_held = cls(
            purchase_id=purchase_id,
            level=level,
            extra_code=extra_code,
            renews=renews,
            renews_on=renews_on,
            ends_on=ends_on,
            amount_minor=amount_minor,
            currency=currency,
            comp=comp,
        )

        return pbn_boost_held
