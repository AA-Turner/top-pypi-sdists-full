from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_google_ads_performance_tests_item_on_end import AdminGoogleAdsPerformanceTestsItemOnEnd
from ..models.admin_google_ads_performance_tests_item_status import AdminGoogleAdsPerformanceTestsItemStatus
from ..models.admin_google_ads_performance_tests_item_verdict import AdminGoogleAdsPerformanceTestsItemVerdict
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.admin_google_ads_performance_tests_item_baseline import AdminGoogleAdsPerformanceTestsItemBaseline
    from ..models.admin_google_ads_performance_tests_item_progress import AdminGoogleAdsPerformanceTestsItemProgress


T = TypeVar("T", bound="AdminGoogleAdsPerformanceTestsItem")


@_attrs_define
class AdminGoogleAdsPerformanceTestsItem:
    """
    Attributes:
        key (str):
        name (str):
        starts_on (datetime.date):
        ends_on (datetime.date):
        status (AdminGoogleAdsPerformanceTestsItemStatus):
        verdict (AdminGoogleAdsPerformanceTestsItemVerdict | Unset):
        verdict_reason (str | Unset):
        on_end (AdminGoogleAdsPerformanceTestsItemOnEnd | Unset): What happens on the end date (docs/1003 §9.4b) — the
            figures' verdict, an automatic revert to the baseline (a dated growth test), or a pause when a broadened no-
            auction campaign still has no impression.
        baseline (AdminGoogleAdsPerformanceTestsItemBaseline | Unset):
        progress (AdminGoogleAdsPerformanceTestsItemProgress | Unset):
    """

    key: str
    name: str
    starts_on: datetime.date
    ends_on: datetime.date
    status: AdminGoogleAdsPerformanceTestsItemStatus
    verdict: AdminGoogleAdsPerformanceTestsItemVerdict | Unset = UNSET
    verdict_reason: str | Unset = UNSET
    on_end: AdminGoogleAdsPerformanceTestsItemOnEnd | Unset = UNSET
    baseline: AdminGoogleAdsPerformanceTestsItemBaseline | Unset = UNSET
    progress: AdminGoogleAdsPerformanceTestsItemProgress | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        name = self.name

        starts_on = self.starts_on.isoformat()

        ends_on = self.ends_on.isoformat()

        status = self.status.value

        verdict: str | Unset = UNSET
        if not isinstance(self.verdict, Unset):
            verdict = self.verdict.value

        verdict_reason = self.verdict_reason

        on_end: str | Unset = UNSET
        if not isinstance(self.on_end, Unset):
            on_end = self.on_end.value

        baseline: dict[str, Any] | Unset = UNSET
        if not isinstance(self.baseline, Unset):
            baseline = self.baseline.to_dict()

        progress: dict[str, Any] | Unset = UNSET
        if not isinstance(self.progress, Unset):
            progress = self.progress.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "name": name,
                "starts_on": starts_on,
                "ends_on": ends_on,
                "status": status,
            }
        )
        if verdict is not UNSET:
            field_dict["verdict"] = verdict
        if verdict_reason is not UNSET:
            field_dict["verdict_reason"] = verdict_reason
        if on_end is not UNSET:
            field_dict["on_end"] = on_end
        if baseline is not UNSET:
            field_dict["baseline"] = baseline
        if progress is not UNSET:
            field_dict["progress"] = progress

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_google_ads_performance_tests_item_baseline import AdminGoogleAdsPerformanceTestsItemBaseline  # noqa: PLC0415
        from ..models.admin_google_ads_performance_tests_item_progress import AdminGoogleAdsPerformanceTestsItemProgress  # noqa: PLC0415

        d = dict(src_dict)
        key = d.pop("key")

        name = d.pop("name")

        starts_on = datetime.date.fromisoformat(d.pop("starts_on"))

        ends_on = datetime.date.fromisoformat(d.pop("ends_on"))

        status = AdminGoogleAdsPerformanceTestsItemStatus(d.pop("status"))

        _verdict = d.pop("verdict", UNSET)
        verdict: AdminGoogleAdsPerformanceTestsItemVerdict | Unset
        if isinstance(_verdict, Unset):
            verdict = UNSET
        else:
            verdict = AdminGoogleAdsPerformanceTestsItemVerdict(_verdict)

        verdict_reason = d.pop("verdict_reason", UNSET)

        _on_end = d.pop("on_end", UNSET)
        on_end: AdminGoogleAdsPerformanceTestsItemOnEnd | Unset
        if isinstance(_on_end, Unset):
            on_end = UNSET
        else:
            on_end = AdminGoogleAdsPerformanceTestsItemOnEnd(_on_end)

        _baseline = d.pop("baseline", UNSET)
        baseline: AdminGoogleAdsPerformanceTestsItemBaseline | Unset
        if isinstance(_baseline, Unset):
            baseline = UNSET
        else:
            baseline = AdminGoogleAdsPerformanceTestsItemBaseline.from_dict(_baseline)

        _progress = d.pop("progress", UNSET)
        progress: AdminGoogleAdsPerformanceTestsItemProgress | Unset
        if isinstance(_progress, Unset):
            progress = UNSET
        else:
            progress = AdminGoogleAdsPerformanceTestsItemProgress.from_dict(_progress)

        admin_google_ads_performance_tests_item = cls(
            key=key,
            name=name,
            starts_on=starts_on,
            ends_on=ends_on,
            status=status,
            verdict=verdict,
            verdict_reason=verdict_reason,
            on_end=on_end,
            baseline=baseline,
            progress=progress,
        )

        admin_google_ads_performance_tests_item.additional_properties = d
        return admin_google_ads_performance_tests_item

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
