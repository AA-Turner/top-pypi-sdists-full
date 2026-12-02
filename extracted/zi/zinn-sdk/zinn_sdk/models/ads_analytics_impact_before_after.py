from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_analytics_impact_period import AdsAnalyticsImpactPeriod


T = TypeVar("T", bound="AdsAnalyticsImpactBeforeAfter")


@_attrs_define
class AdsAnalyticsImpactBeforeAfter:
    """
    Attributes:
        started_on (datetime.date | None):
        before (AdsAnalyticsImpactPeriod | None):
        after (AdsAnalyticsImpactPeriod | None):
    """

    started_on: datetime.date | None
    before: AdsAnalyticsImpactPeriod | None
    after: AdsAnalyticsImpactPeriod | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.ads_analytics_impact_period import AdsAnalyticsImpactPeriod  # noqa: PLC0415

        started_on: None | str
        if isinstance(self.started_on, datetime.date):
            started_on = self.started_on.isoformat()
        else:
            started_on = self.started_on

        before: dict[str, Any] | None
        if isinstance(self.before, AdsAnalyticsImpactPeriod):
            before = self.before.to_dict()
        else:
            before = self.before

        after: dict[str, Any] | None
        if isinstance(self.after, AdsAnalyticsImpactPeriod):
            after = self.after.to_dict()
        else:
            after = self.after

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "started_on": started_on,
                "before": before,
                "after": after,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_analytics_impact_period import AdsAnalyticsImpactPeriod  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_started_on(data: object) -> datetime.date | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                started_on_type_0 = datetime.date.fromisoformat(data)

                return started_on_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None, data)

        started_on = _parse_started_on(d.pop("started_on"))

        def _parse_before(data: object) -> AdsAnalyticsImpactPeriod | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                before_type_1 = AdsAnalyticsImpactPeriod.from_dict(data)

                return before_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsAnalyticsImpactPeriod | None, data)

        before = _parse_before(d.pop("before"))

        def _parse_after(data: object) -> AdsAnalyticsImpactPeriod | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                after_type_1 = AdsAnalyticsImpactPeriod.from_dict(data)

                return after_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsAnalyticsImpactPeriod | None, data)

        after = _parse_after(d.pop("after"))

        ads_analytics_impact_before_after = cls(
            started_on=started_on,
            before=before,
            after=after,
        )

        ads_analytics_impact_before_after.additional_properties = d
        return ads_analytics_impact_before_after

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
