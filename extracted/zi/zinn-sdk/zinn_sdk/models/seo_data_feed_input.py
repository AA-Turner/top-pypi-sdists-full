from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_data_feed_input_cadence_days import SeoDataFeedInputCadenceDays
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.seo_data_alert_rule import SeoDataAlertRule


T = TypeVar("T", bound="SeoDataFeedInput")


@_attrs_define
class SeoDataFeedInput:
    """
    Attributes:
        show (list[str] | Unset):
        track (list[str] | Unset):
        alerts (list[SeoDataAlertRule] | Unset):
        cadence_days (SeoDataFeedInputCadenceDays | Unset):  Default: SeoDataFeedInputCadenceDays.VALUE_30.
        enabled (bool | Unset):  Default: True.
    """

    show: list[str] | Unset = UNSET
    track: list[str] | Unset = UNSET
    alerts: list[SeoDataAlertRule] | Unset = UNSET
    cadence_days: SeoDataFeedInputCadenceDays | Unset = SeoDataFeedInputCadenceDays.VALUE_30
    enabled: bool | Unset = True
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        show: list[str] | Unset = UNSET
        if not isinstance(self.show, Unset):
            show = self.show

        track: list[str] | Unset = UNSET
        if not isinstance(self.track, Unset):
            track = self.track

        alerts: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.alerts, Unset):
            alerts = []
            for alerts_item_data in self.alerts:
                alerts_item = alerts_item_data.to_dict()
                alerts.append(alerts_item)

        cadence_days: int | Unset = UNSET
        if not isinstance(self.cadence_days, Unset):
            cadence_days = self.cadence_days.value

        enabled = self.enabled

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if show is not UNSET:
            field_dict["show"] = show
        if track is not UNSET:
            field_dict["track"] = track
        if alerts is not UNSET:
            field_dict["alerts"] = alerts
        if cadence_days is not UNSET:
            field_dict["cadence_days"] = cadence_days
        if enabled is not UNSET:
            field_dict["enabled"] = enabled

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_data_alert_rule import SeoDataAlertRule  # noqa: PLC0415

        d = dict(src_dict)
        show = cast(list[str], d.pop("show", UNSET))

        track = cast(list[str], d.pop("track", UNSET))

        _alerts = d.pop("alerts", UNSET)
        alerts: list[SeoDataAlertRule] | Unset = UNSET
        if _alerts is not UNSET:
            alerts = []
            for alerts_item_data in _alerts:
                alerts_item = SeoDataAlertRule.from_dict(alerts_item_data)

                alerts.append(alerts_item)

        _cadence_days = d.pop("cadence_days", UNSET)
        cadence_days: SeoDataFeedInputCadenceDays | Unset
        if isinstance(_cadence_days, Unset):
            cadence_days = UNSET
        else:
            cadence_days = SeoDataFeedInputCadenceDays(_cadence_days)

        enabled = d.pop("enabled", UNSET)

        seo_data_feed_input = cls(
            show=show,
            track=track,
            alerts=alerts,
            cadence_days=cadence_days,
            enabled=enabled,
        )

        seo_data_feed_input.additional_properties = d
        return seo_data_feed_input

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
