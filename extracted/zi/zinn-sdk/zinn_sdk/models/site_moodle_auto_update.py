from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.money_amount import MoneyAmount
    from ..models.moodle_upgrade_run import MoodleUpgradeRun


T = TypeVar("T", bound="SiteMoodleAutoUpdate")


@_attrs_define
class SiteMoodleAutoUpdate:
    """The paid automatic Moodle updates add-on for one site (s1014, docs/1160).

    Attributes:
        site_id (UUID):
        offered (bool): Whether the add-on is on sale to this organisation.
        active (bool): Whether the add-on is on and in good standing now.
        can_buy (bool):
        refusal (None | str): Why it cannot be bought right now, or null.
        price (MoneyAmount | None): The yearly price in the caller's currency, or null when not on sale.
        purchase_id (None | UUID):
        renews_on (datetime.date | None):
        ends_on (datetime.date | None):
        enabled (bool):
        window_weekday (int | None): 0 = Monday … 6 = Sunday; null = every day.
        window_hour (int):
        timezone (str):
        next_window_at (datetime.datetime | None):
        last_run (MoodleUpgradeRun | None):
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
    enabled: bool
    window_weekday: int | None
    window_hour: int
    timezone: str
    next_window_at: datetime.datetime | None
    last_run: MoodleUpgradeRun | None

    def to_dict(self) -> dict[str, Any]:
        from ..models.money_amount import MoneyAmount  # noqa: PLC0415
        from ..models.moodle_upgrade_run import MoodleUpgradeRun  # noqa: PLC0415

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

        enabled = self.enabled

        window_weekday: int | None
        window_weekday = self.window_weekday

        window_hour = self.window_hour

        timezone = self.timezone

        next_window_at: None | str
        if isinstance(self.next_window_at, datetime.datetime):
            next_window_at = self.next_window_at.isoformat()
        else:
            next_window_at = self.next_window_at

        last_run: dict[str, Any] | None
        if isinstance(self.last_run, MoodleUpgradeRun):
            last_run = self.last_run.to_dict()
        else:
            last_run = self.last_run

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
                "enabled": enabled,
                "window_weekday": window_weekday,
                "window_hour": window_hour,
                "timezone": timezone,
                "next_window_at": next_window_at,
                "last_run": last_run,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.money_amount import MoneyAmount  # noqa: PLC0415
        from ..models.moodle_upgrade_run import MoodleUpgradeRun  # noqa: PLC0415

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

        enabled = d.pop("enabled")

        def _parse_window_weekday(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        window_weekday = _parse_window_weekday(d.pop("window_weekday"))

        window_hour = d.pop("window_hour")

        timezone = d.pop("timezone")

        def _parse_next_window_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                next_window_at_type_0 = datetime.datetime.fromisoformat(data)

                return next_window_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        next_window_at = _parse_next_window_at(d.pop("next_window_at"))

        def _parse_last_run(data: object) -> MoodleUpgradeRun | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                last_run_type_1 = MoodleUpgradeRun.from_dict(data)

                return last_run_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(MoodleUpgradeRun | None, data)

        last_run = _parse_last_run(d.pop("last_run"))

        site_moodle_auto_update = cls(
            site_id=site_id,
            offered=offered,
            active=active,
            can_buy=can_buy,
            refusal=refusal,
            price=price,
            purchase_id=purchase_id,
            renews_on=renews_on,
            ends_on=ends_on,
            enabled=enabled,
            window_weekday=window_weekday,
            window_hour=window_hour,
            timezone=timezone,
            next_window_at=next_window_at,
            last_run=last_run,
        )

        return site_moodle_auto_update
