from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.extra_tier_change_kind import ExtraTierChangeKind

T = TypeVar("T", bound="ExtraTierChange")


@_attrs_define
class ExtraTierChange:
    """Q321 — another tier of an SEO tool the organisation holds (`docs/26` §18).

    Attributes:
        kind (ExtraTierChangeKind): `upgrade` is bought now (prorated); `downgrade` is chosen for the renewal and
            charged nothing now.
        from_code (str):
        from_name (str):
        currency (str):
        charge_now_minor (int): Charged now — always 0 for a downgrade.
        waived_minor (int):
        renewal_minor (int): What this tier renews at, per period, net of SEO savings.
        current_renewal_minor (int):
        renews_on (datetime.date):
        interval (str):
        days_left (int):
        days_total (int):
        scheduled (bool): This tier is already chosen for the renewal.
        scheduled_code (None | str): The tier the held one is set to renew as, if any.
    """

    kind: ExtraTierChangeKind
    from_code: str
    from_name: str
    currency: str
    charge_now_minor: int
    waived_minor: int
    renewal_minor: int
    current_renewal_minor: int
    renews_on: datetime.date
    interval: str
    days_left: int
    days_total: int
    scheduled: bool
    scheduled_code: None | str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        from_code = self.from_code

        from_name = self.from_name

        currency = self.currency

        charge_now_minor = self.charge_now_minor

        waived_minor = self.waived_minor

        renewal_minor = self.renewal_minor

        current_renewal_minor = self.current_renewal_minor

        renews_on = self.renews_on.isoformat()

        interval = self.interval

        days_left = self.days_left

        days_total = self.days_total

        scheduled = self.scheduled

        scheduled_code: None | str
        scheduled_code = self.scheduled_code

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "from_code": from_code,
                "from_name": from_name,
                "currency": currency,
                "charge_now_minor": charge_now_minor,
                "waived_minor": waived_minor,
                "renewal_minor": renewal_minor,
                "current_renewal_minor": current_renewal_minor,
                "renews_on": renews_on,
                "interval": interval,
                "days_left": days_left,
                "days_total": days_total,
                "scheduled": scheduled,
                "scheduled_code": scheduled_code,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = ExtraTierChangeKind(d.pop("kind"))

        from_code = d.pop("from_code")

        from_name = d.pop("from_name")

        currency = d.pop("currency")

        charge_now_minor = d.pop("charge_now_minor")

        waived_minor = d.pop("waived_minor")

        renewal_minor = d.pop("renewal_minor")

        current_renewal_minor = d.pop("current_renewal_minor")

        renews_on = datetime.date.fromisoformat(d.pop("renews_on"))

        interval = d.pop("interval")

        days_left = d.pop("days_left")

        days_total = d.pop("days_total")

        scheduled = d.pop("scheduled")

        def _parse_scheduled_code(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        scheduled_code = _parse_scheduled_code(d.pop("scheduled_code"))

        extra_tier_change = cls(
            kind=kind,
            from_code=from_code,
            from_name=from_name,
            currency=currency,
            charge_now_minor=charge_now_minor,
            waived_minor=waived_minor,
            renewal_minor=renewal_minor,
            current_renewal_minor=current_renewal_minor,
            renews_on=renews_on,
            interval=interval,
            days_left=days_left,
            days_total=days_total,
            scheduled=scheduled,
            scheduled_code=scheduled_code,
        )

        extra_tier_change.additional_properties = d
        return extra_tier_change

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
