from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.site_cleaner_schedule import SiteCleanerSchedule
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_cleaner_job import SiteCleanerJob
    from ..models.site_cleaner_prices_item import SiteCleanerPricesItem


T = TypeVar("T", bound="SiteCleaner")


@_attrs_define
class SiteCleaner:
    """The Site Cleaner for one site (s1014 B01, docs/1081 §7).

    Attributes:
        site_id (UUID):
        offered (bool): Whether the add-on is on sale to this organisation.
        active (bool): Whether the account holds it and may clean now.
        supported (bool):
        can_buy (bool):
        prices (list[SiteCleanerPricesItem]):
        schedule (SiteCleanerSchedule):
        skip (list[str]):
        jobs (list[SiteCleanerJob]):
        unsupported_reason (None | str | Unset):
        refusal (None | str | Unset):
        purchase_id (None | Unset | UUID):
        renews_on (datetime.date | None | Unset):
        ends_on (datetime.date | None | Unset):
        next_run_at (datetime.datetime | None | Unset):
        last_scan (None | SiteCleanerJob | Unset):
        in_flight (None | SiteCleanerJob | Unset):
    """

    site_id: UUID
    offered: bool
    active: bool
    supported: bool
    can_buy: bool
    prices: list[SiteCleanerPricesItem]
    schedule: SiteCleanerSchedule
    skip: list[str]
    jobs: list[SiteCleanerJob]
    unsupported_reason: None | str | Unset = UNSET
    refusal: None | str | Unset = UNSET
    purchase_id: None | Unset | UUID = UNSET
    renews_on: datetime.date | None | Unset = UNSET
    ends_on: datetime.date | None | Unset = UNSET
    next_run_at: datetime.datetime | None | Unset = UNSET
    last_scan: None | SiteCleanerJob | Unset = UNSET
    in_flight: None | SiteCleanerJob | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        from ..models.site_cleaner_job import SiteCleanerJob  # noqa: PLC0415

        site_id = str(self.site_id)

        offered = self.offered

        active = self.active

        supported = self.supported

        can_buy = self.can_buy

        prices = []
        for prices_item_data in self.prices:
            prices_item = prices_item_data.to_dict()
            prices.append(prices_item)

        schedule = self.schedule.value

        skip = self.skip

        jobs = []
        for jobs_item_data in self.jobs:
            jobs_item = jobs_item_data.to_dict()
            jobs.append(jobs_item)

        unsupported_reason: None | str | Unset
        if isinstance(self.unsupported_reason, Unset):
            unsupported_reason = UNSET
        else:
            unsupported_reason = self.unsupported_reason

        refusal: None | str | Unset
        if isinstance(self.refusal, Unset):
            refusal = UNSET
        else:
            refusal = self.refusal

        purchase_id: None | str | Unset
        if isinstance(self.purchase_id, Unset):
            purchase_id = UNSET
        elif isinstance(self.purchase_id, UUID):
            purchase_id = str(self.purchase_id)
        else:
            purchase_id = self.purchase_id

        renews_on: None | str | Unset
        if isinstance(self.renews_on, Unset):
            renews_on = UNSET
        elif isinstance(self.renews_on, datetime.date):
            renews_on = self.renews_on.isoformat()
        else:
            renews_on = self.renews_on

        ends_on: None | str | Unset
        if isinstance(self.ends_on, Unset):
            ends_on = UNSET
        elif isinstance(self.ends_on, datetime.date):
            ends_on = self.ends_on.isoformat()
        else:
            ends_on = self.ends_on

        next_run_at: None | str | Unset
        if isinstance(self.next_run_at, Unset):
            next_run_at = UNSET
        elif isinstance(self.next_run_at, datetime.datetime):
            next_run_at = self.next_run_at.isoformat()
        else:
            next_run_at = self.next_run_at

        last_scan: dict[str, Any] | None | Unset
        if isinstance(self.last_scan, Unset):
            last_scan = UNSET
        elif isinstance(self.last_scan, SiteCleanerJob):
            last_scan = self.last_scan.to_dict()
        else:
            last_scan = self.last_scan

        in_flight: dict[str, Any] | None | Unset
        if isinstance(self.in_flight, Unset):
            in_flight = UNSET
        elif isinstance(self.in_flight, SiteCleanerJob):
            in_flight = self.in_flight.to_dict()
        else:
            in_flight = self.in_flight

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "site_id": site_id,
                "offered": offered,
                "active": active,
                "supported": supported,
                "can_buy": can_buy,
                "prices": prices,
                "schedule": schedule,
                "skip": skip,
                "jobs": jobs,
            }
        )
        if unsupported_reason is not UNSET:
            field_dict["unsupported_reason"] = unsupported_reason
        if refusal is not UNSET:
            field_dict["refusal"] = refusal
        if purchase_id is not UNSET:
            field_dict["purchase_id"] = purchase_id
        if renews_on is not UNSET:
            field_dict["renews_on"] = renews_on
        if ends_on is not UNSET:
            field_dict["ends_on"] = ends_on
        if next_run_at is not UNSET:
            field_dict["next_run_at"] = next_run_at
        if last_scan is not UNSET:
            field_dict["last_scan"] = last_scan
        if in_flight is not UNSET:
            field_dict["in_flight"] = in_flight

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_cleaner_job import SiteCleanerJob  # noqa: PLC0415
        from ..models.site_cleaner_prices_item import SiteCleanerPricesItem  # noqa: PLC0415

        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        offered = d.pop("offered")

        active = d.pop("active")

        supported = d.pop("supported")

        can_buy = d.pop("can_buy")

        prices = []
        _prices = d.pop("prices")
        for prices_item_data in _prices:
            prices_item = SiteCleanerPricesItem.from_dict(prices_item_data)

            prices.append(prices_item)

        schedule = SiteCleanerSchedule(d.pop("schedule"))

        skip = cast(list[str], d.pop("skip"))

        jobs = []
        _jobs = d.pop("jobs")
        for jobs_item_data in _jobs:
            jobs_item = SiteCleanerJob.from_dict(jobs_item_data)

            jobs.append(jobs_item)

        def _parse_unsupported_reason(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        unsupported_reason = _parse_unsupported_reason(d.pop("unsupported_reason", UNSET))

        def _parse_refusal(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        refusal = _parse_refusal(d.pop("refusal", UNSET))

        def _parse_purchase_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                purchase_id_type_0 = UUID(data)

                return purchase_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        purchase_id = _parse_purchase_id(d.pop("purchase_id", UNSET))

        def _parse_renews_on(data: object) -> datetime.date | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                renews_on_type_0 = datetime.date.fromisoformat(data)

                return renews_on_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None | Unset, data)

        renews_on = _parse_renews_on(d.pop("renews_on", UNSET))

        def _parse_ends_on(data: object) -> datetime.date | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ends_on_type_0 = datetime.date.fromisoformat(data)

                return ends_on_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None | Unset, data)

        ends_on = _parse_ends_on(d.pop("ends_on", UNSET))

        def _parse_next_run_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                next_run_at_type_0 = datetime.datetime.fromisoformat(data)

                return next_run_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        next_run_at = _parse_next_run_at(d.pop("next_run_at", UNSET))

        def _parse_last_scan(data: object) -> None | SiteCleanerJob | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                last_scan_type_1 = SiteCleanerJob.from_dict(data)

                return last_scan_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteCleanerJob | Unset, data)

        last_scan = _parse_last_scan(d.pop("last_scan", UNSET))

        def _parse_in_flight(data: object) -> None | SiteCleanerJob | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                in_flight_type_1 = SiteCleanerJob.from_dict(data)

                return in_flight_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteCleanerJob | Unset, data)

        in_flight = _parse_in_flight(d.pop("in_flight", UNSET))

        site_cleaner = cls(
            site_id=site_id,
            offered=offered,
            active=active,
            supported=supported,
            can_buy=can_buy,
            prices=prices,
            schedule=schedule,
            skip=skip,
            jobs=jobs,
            unsupported_reason=unsupported_reason,
            refusal=refusal,
            purchase_id=purchase_id,
            renews_on=renews_on,
            ends_on=ends_on,
            next_run_at=next_run_at,
            last_scan=last_scan,
            in_flight=in_flight,
        )

        return site_cleaner
