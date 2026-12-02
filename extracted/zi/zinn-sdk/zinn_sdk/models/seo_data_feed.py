from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_data_feed_state import SeoDataFeedState

if TYPE_CHECKING:
    from ..models.seo_data_alert_rule import SeoDataAlertRule


T = TypeVar("T", bound="SeoDataFeed")


@_attrs_define
class SeoDataFeed:
    """
    Attributes:
        vendor (str):
        show (list[str]):
        track (list[str]):
        alerts (list[SeoDataAlertRule]):
        cadence_days (int):
        state (SeoDataFeedState):
        resume_at (datetime.datetime | None): When a quota pause lifts.
        next_due_at (datetime.datetime | None):
        last_succeeded_at (datetime.datetime | None):
        last_units (int): Vendor units (Zinn® Authority — credit micros) the last check spent.
        last_error (str):
    """

    vendor: str
    show: list[str]
    track: list[str]
    alerts: list[SeoDataAlertRule]
    cadence_days: int
    state: SeoDataFeedState
    resume_at: datetime.datetime | None
    next_due_at: datetime.datetime | None
    last_succeeded_at: datetime.datetime | None
    last_units: int
    last_error: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        vendor = self.vendor

        show = self.show

        track = self.track

        alerts = []
        for alerts_item_data in self.alerts:
            alerts_item = alerts_item_data.to_dict()
            alerts.append(alerts_item)

        cadence_days = self.cadence_days

        state = self.state.value

        resume_at: None | str
        if isinstance(self.resume_at, datetime.datetime):
            resume_at = self.resume_at.isoformat()
        else:
            resume_at = self.resume_at

        next_due_at: None | str
        if isinstance(self.next_due_at, datetime.datetime):
            next_due_at = self.next_due_at.isoformat()
        else:
            next_due_at = self.next_due_at

        last_succeeded_at: None | str
        if isinstance(self.last_succeeded_at, datetime.datetime):
            last_succeeded_at = self.last_succeeded_at.isoformat()
        else:
            last_succeeded_at = self.last_succeeded_at

        last_units = self.last_units

        last_error = self.last_error

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "vendor": vendor,
                "show": show,
                "track": track,
                "alerts": alerts,
                "cadence_days": cadence_days,
                "state": state,
                "resume_at": resume_at,
                "next_due_at": next_due_at,
                "last_succeeded_at": last_succeeded_at,
                "last_units": last_units,
                "last_error": last_error,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_data_alert_rule import SeoDataAlertRule  # noqa: PLC0415

        d = dict(src_dict)
        vendor = d.pop("vendor")

        show = cast(list[str], d.pop("show"))

        track = cast(list[str], d.pop("track"))

        alerts = []
        _alerts = d.pop("alerts")
        for alerts_item_data in _alerts:
            alerts_item = SeoDataAlertRule.from_dict(alerts_item_data)

            alerts.append(alerts_item)

        cadence_days = d.pop("cadence_days")

        state = SeoDataFeedState(d.pop("state"))

        def _parse_resume_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                resume_at_type_0 = datetime.datetime.fromisoformat(data)

                return resume_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        resume_at = _parse_resume_at(d.pop("resume_at"))

        def _parse_next_due_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                next_due_at_type_0 = datetime.datetime.fromisoformat(data)

                return next_due_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        next_due_at = _parse_next_due_at(d.pop("next_due_at"))

        def _parse_last_succeeded_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_succeeded_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_succeeded_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_succeeded_at = _parse_last_succeeded_at(d.pop("last_succeeded_at"))

        last_units = d.pop("last_units")

        last_error = d.pop("last_error")

        seo_data_feed = cls(
            vendor=vendor,
            show=show,
            track=track,
            alerts=alerts,
            cadence_days=cadence_days,
            state=state,
            resume_at=resume_at,
            next_due_at=next_due_at,
            last_succeeded_at=last_succeeded_at,
            last_units=last_units,
            last_error=last_error,
        )

        seo_data_feed.additional_properties = d
        return seo_data_feed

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
