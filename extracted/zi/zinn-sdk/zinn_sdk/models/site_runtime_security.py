from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.runtime_detection_summary import RuntimeDetectionSummary


T = TypeVar("T", bound="SiteRuntimeSecurity")


@_attrs_define
class SiteRuntimeSecurity:
    """What our runtime sensor saw **happen** on this site, and whether anything was watching it at all. The malware fields
    above are a verdict on files at rest; this is the other half — a process opening a sensitive file, clearing a log,
    or making an outbound connection it should not.

    ⛔ `available: false` means **we were not looking**, and a client must render it as *not monitored* — never as
    *clear*. Our sensor is enrolled per server, so a site on a server we have not yet enrolled has the same *nothing* to
    report as a site nothing has ever attacked. Showing "no attacks detected" over the first case is a clean bill of
    health nobody earned.

    ⛔ **Every other field is absent when `available` is false**, deliberately: a `total` of `0` is a number about a
    measurement that never happened, and a zero is exactly what a reader — human or model — turns into "your site is
    quiet".

    `recent` is capped; `shown` says how many of `total` are in it, so a truncated list can never be read as the whole
    one.

        Attributes:
            available (bool): Whether the sensor on this site's server has reported in recently. False means no statement
                about attacks on this site can be made in either direction, and no other field is present.
            sensor_host (str | Unset): The server whose sensor answers for this site; empty when we cannot say which. This
                is **our** hostname, not the site's origin, so it discloses nothing about the customer's footprint.
            total (int | Unset): Every detection held for this site, not just the ones in `recent`.
            shown (int | Unset): How many of `total` are present in `recent`.
            recent (list[RuntimeDetectionSummary] | Unset): The most recent detections, newest first.
    """

    available: bool
    sensor_host: str | Unset = UNSET
    total: int | Unset = UNSET
    shown: int | Unset = UNSET
    recent: list[RuntimeDetectionSummary] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        available = self.available

        sensor_host = self.sensor_host

        total = self.total

        shown = self.shown

        recent: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.recent, Unset):
            recent = []
            for recent_item_data in self.recent:
                recent_item = recent_item_data.to_dict()
                recent.append(recent_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "available": available,
            }
        )
        if sensor_host is not UNSET:
            field_dict["sensor_host"] = sensor_host
        if total is not UNSET:
            field_dict["total"] = total
        if shown is not UNSET:
            field_dict["shown"] = shown
        if recent is not UNSET:
            field_dict["recent"] = recent

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.runtime_detection_summary import RuntimeDetectionSummary  # noqa: PLC0415

        d = dict(src_dict)
        available = d.pop("available")

        sensor_host = d.pop("sensor_host", UNSET)

        total = d.pop("total", UNSET)

        shown = d.pop("shown", UNSET)

        _recent = d.pop("recent", UNSET)
        recent: list[RuntimeDetectionSummary] | Unset = UNSET
        if _recent is not UNSET:
            recent = []
            for recent_item_data in _recent:
                recent_item = RuntimeDetectionSummary.from_dict(recent_item_data)

                recent.append(recent_item)

        site_runtime_security = cls(
            available=available,
            sensor_host=sensor_host,
            total=total,
            shown=shown,
            recent=recent,
        )

        site_runtime_security.additional_properties = d
        return site_runtime_security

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
