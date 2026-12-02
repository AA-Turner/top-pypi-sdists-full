from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.money_amount import MoneyAmount


T = TypeVar("T", bound="SiteHourlyBackups")


@_attrs_define
class SiteHourlyBackups:
    """The paid hourly-backups add-on for one site (L40 B02, docs/1081 §B02).

    Attributes:
        site_id (UUID):
        offered (bool): Whether hourly backups are on sale to this organisation.
        active (bool): Whether hourly backups are running for this site now.
        can_buy (bool): Whether this site may buy hourly backups right now.
        refusal (None | str): Why it cannot be bought right now, or null.
        price (MoneyAmount | None): The monthly price in the caller's currency, or null when not on sale.
        purchase_id (None | UUID): The add-on purchase that is on, or null.
        renews_on (datetime.date | None): The next renewal date while it renews.
        ends_on (datetime.date | None): The last day hourly backups run once the renewal was stopped.
        keep_hours (int): How long each hourly restore point is kept, in hours.
        last_hourly_at (datetime.datetime | None): When the newest hourly backup was taken, or null.
    """

    site_id: UUID
    offered: bool
    active: bool
    can_buy: bool
    refusal: None | str
    price: MoneyAmount | None
    purchase_id: None | UUID
    renews_on: datetime.date | None
    ends_on: datetime.date | None
    keep_hours: int
    last_hourly_at: datetime.datetime | None

    def to_dict(self) -> dict[str, Any]:
        from ..models.money_amount import MoneyAmount  # noqa: PLC0415

        site_id = str(self.site_id)

        offered = self.offered

        active = self.active

        can_buy = self.can_buy

        refusal: None | str
        refusal = self.refusal

        price: dict[str, Any] | None
        if isinstance(self.price, MoneyAmount):
            price = self.price.to_dict()
        else:
            price = self.price

        purchase_id: None | str
        if isinstance(self.purchase_id, UUID):
            purchase_id = str(self.purchase_id)
        else:
            purchase_id = self.purchase_id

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

        keep_hours = self.keep_hours

        last_hourly_at: None | str
        if isinstance(self.last_hourly_at, datetime.datetime):
            last_hourly_at = self.last_hourly_at.isoformat()
        else:
            last_hourly_at = self.last_hourly_at

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "site_id": site_id,
                "offered": offered,
                "active": active,
                "can_buy": can_buy,
                "refusal": refusal,
                "price": price,
                "purchase_id": purchase_id,
                "renews_on": renews_on,
                "ends_on": ends_on,
                "keep_hours": keep_hours,
                "last_hourly_at": last_hourly_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.money_amount import MoneyAmount  # noqa: PLC0415

        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        offered = d.pop("offered")

        active = d.pop("active")

        can_buy = d.pop("can_buy")

        def _parse_refusal(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        refusal = _parse_refusal(d.pop("refusal"))

        def _parse_price(data: object) -> MoneyAmount | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                price_type_1 = MoneyAmount.from_dict(data)

                return price_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(MoneyAmount | None, data)

        price = _parse_price(d.pop("price"))

        def _parse_purchase_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                purchase_id_type_0 = UUID(data)

                return purchase_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        purchase_id = _parse_purchase_id(d.pop("purchase_id"))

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

        keep_hours = d.pop("keep_hours")

        def _parse_last_hourly_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_hourly_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_hourly_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_hourly_at = _parse_last_hourly_at(d.pop("last_hourly_at"))

        site_hourly_backups = cls(
            site_id=site_id,
            offered=offered,
            active=active,
            can_buy=can_buy,
            refusal=refusal,
            price=price,
            purchase_id=purchase_id,
            renews_on=renews_on,
            ends_on=ends_on,
            keep_hours=keep_hours,
            last_hourly_at=last_hourly_at,
        )

        return site_hourly_backups
