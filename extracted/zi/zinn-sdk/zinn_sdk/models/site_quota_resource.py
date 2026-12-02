from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_quota_resource_price_interval import SiteQuotaResourcePriceInterval
from ..models.site_quota_resource_resource import SiteQuotaResourceResource
from ..models.site_quota_unit import SiteQuotaUnit

T = TypeVar("T", bound="SiteQuotaResource")


@_attrs_define
class SiteQuotaResource:
    """One metered per-site resource: what it is allowed, what it is using, when the ceiling next drops, and what one more
    step costs.

        Attributes:
            resource (SiteQuotaResourceResource):
            unit (SiteQuotaUnit): The unit a quota's figures are expressed in, as a **code the client localises** — never a
                word to render raw. `GB` for disk and bandwidth, `files` for inodes, `MB` for the database.

                ⛔ This was an unconstrained `type: string` until 2026-08-20, and the dashboard interpolated it verbatim into
                four translated strings. On an Arabic RTL screen a signed-in customer read the Arabic for "Add 50,000" followed
                by the English word `files` — an English word inside a translated sentence (#3379, §2.19). The enum exists so
                the frontend can pin its label set to the spec: adding a unit here turns
                `dashboard/src/i18n/computedKeys.test.ts` red, which is the pairing that stops a hand-kept map drifting back
                into raw output.
            step (int): One purchasable step, in `unit`. A customer buys N of these, never an arbitrary size.
            base (float | None): The site's own allowance, copied from the product line's admin-set default when the site
                was provisioned. `null` means this site has no limit row yet — it has not been through provisioning since the
                per-site model landed, not that it is uncapped.
            granted (float): Extra from grants live right now — staff gestures and purchased upgrades, added together.
            total (float | None): The effective ceiling — `base + granted`. `null` when `base` is null.
            unlimited (bool): `true` when this allowance has no ceiling. `base` and `total` are then the raw sentinel `-1`
                (never a quantity, never unit-converted), `percent` is `null` and no price is offered: there is nothing to add,
                and an upgrade is refused with `already_unlimited` before anything is charged.
            used (float | None): Measured usage. `null` means **unknown** — the box was unreachable, or nothing has sampled
                it yet — and never `0`. A client must render those differently.
            percent (int | None): Usage as a whole percentage of `total`, or `null` when either is unknown.
            measured_at (datetime.datetime | None): When the box was last asked. **Render the age.** A bar drawn from a two-
                day-old reading looks identical to one drawn a minute ago, and the customer cannot tell.
            reverts_at (datetime.datetime | None): When the ceiling next **drops**, because a temporary grant expires.
                `null` when no live grant has an expiry. A customer whose limit is about to fall needs to know before it does.
            warn_at_percent (list[int]): The thresholds at which the platform notifies the customer, ascending.
            price_minor (int | None): Cost of ONE step, in integer minor units of `price_currency`, NET of tax. `null` means
                no price is published in the caller's currency — the client must then show no upgrade control rather than one
                that cannot complete.
            price_currency (None | str):
            price_interval (SiteQuotaResourcePriceInterval):
    """

    resource: SiteQuotaResourceResource
    unit: SiteQuotaUnit
    step: int
    base: float | None
    granted: float
    total: float | None
    unlimited: bool
    used: float | None
    percent: int | None
    measured_at: datetime.datetime | None
    reverts_at: datetime.datetime | None
    warn_at_percent: list[int]
    price_minor: int | None
    price_currency: None | str
    price_interval: SiteQuotaResourcePriceInterval
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        resource = self.resource.value

        unit = self.unit.value

        step = self.step

        base: float | None
        base = self.base

        granted = self.granted

        total: float | None
        total = self.total

        unlimited = self.unlimited

        used: float | None
        used = self.used

        percent: int | None
        percent = self.percent

        measured_at: None | str
        if isinstance(self.measured_at, datetime.datetime):
            measured_at = self.measured_at.isoformat()
        else:
            measured_at = self.measured_at

        reverts_at: None | str
        if isinstance(self.reverts_at, datetime.datetime):
            reverts_at = self.reverts_at.isoformat()
        else:
            reverts_at = self.reverts_at

        warn_at_percent = self.warn_at_percent

        price_minor: int | None
        price_minor = self.price_minor

        price_currency: None | str
        price_currency = self.price_currency

        price_interval = self.price_interval.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "resource": resource,
                "unit": unit,
                "step": step,
                "base": base,
                "granted": granted,
                "total": total,
                "unlimited": unlimited,
                "used": used,
                "percent": percent,
                "measured_at": measured_at,
                "reverts_at": reverts_at,
                "warn_at_percent": warn_at_percent,
                "price_minor": price_minor,
                "price_currency": price_currency,
                "price_interval": price_interval,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        resource = SiteQuotaResourceResource(d.pop("resource"))

        unit = SiteQuotaUnit(d.pop("unit"))

        step = d.pop("step")

        def _parse_base(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        base = _parse_base(d.pop("base"))

        granted = d.pop("granted")

        def _parse_total(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        total = _parse_total(d.pop("total"))

        unlimited = d.pop("unlimited")

        def _parse_used(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        used = _parse_used(d.pop("used"))

        def _parse_percent(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        percent = _parse_percent(d.pop("percent"))

        def _parse_measured_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                measured_at_type_0 = datetime.datetime.fromisoformat(data)

                return measured_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        measured_at = _parse_measured_at(d.pop("measured_at"))

        def _parse_reverts_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reverts_at_type_0 = datetime.datetime.fromisoformat(data)

                return reverts_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        reverts_at = _parse_reverts_at(d.pop("reverts_at"))

        warn_at_percent = cast(list[int], d.pop("warn_at_percent"))

        def _parse_price_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        price_minor = _parse_price_minor(d.pop("price_minor"))

        def _parse_price_currency(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        price_currency = _parse_price_currency(d.pop("price_currency"))

        price_interval = SiteQuotaResourcePriceInterval(d.pop("price_interval"))

        site_quota_resource = cls(
            resource=resource,
            unit=unit,
            step=step,
            base=base,
            granted=granted,
            total=total,
            unlimited=unlimited,
            used=used,
            percent=percent,
            measured_at=measured_at,
            reverts_at=reverts_at,
            warn_at_percent=warn_at_percent,
            price_minor=price_minor,
            price_currency=price_currency,
            price_interval=price_interval,
        )

        site_quota_resource.additional_properties = d
        return site_quota_resource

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
