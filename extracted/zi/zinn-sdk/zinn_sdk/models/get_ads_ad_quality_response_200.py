from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.get_ads_ad_quality_response_200_report_type_0 import GetAdsAdQualityResponse200ReportType0
    from ..models.vendor_failure import VendorFailure


T = TypeVar("T", bound="GetAdsAdQualityResponse200")


@_attrs_define
class GetAdsAdQualityResponse200:
    """
    Attributes:
        supported (bool):
        platform (str):
        report (GetAdsAdQualityResponse200ReportType0 | None):
        needs_reconnect (bool | Unset):
        failure (None | Unset | VendorFailure):
    """

    supported: bool
    platform: str
    report: GetAdsAdQualityResponse200ReportType0 | None
    needs_reconnect: bool | Unset = UNSET
    failure: None | Unset | VendorFailure = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.get_ads_ad_quality_response_200_report_type_0 import GetAdsAdQualityResponse200ReportType0  # noqa: PLC0415
        from ..models.vendor_failure import VendorFailure  # noqa: PLC0415

        supported = self.supported

        platform = self.platform

        report: dict[str, Any] | None
        if isinstance(self.report, GetAdsAdQualityResponse200ReportType0):
            report = self.report.to_dict()
        else:
            report = self.report

        needs_reconnect = self.needs_reconnect

        failure: dict[str, Any] | None | Unset
        if isinstance(self.failure, Unset):
            failure = UNSET
        elif isinstance(self.failure, VendorFailure):
            failure = self.failure.to_dict()
        else:
            failure = self.failure

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "supported": supported,
                "platform": platform,
                "report": report,
            }
        )
        if needs_reconnect is not UNSET:
            field_dict["needs_reconnect"] = needs_reconnect
        if failure is not UNSET:
            field_dict["failure"] = failure

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.get_ads_ad_quality_response_200_report_type_0 import GetAdsAdQualityResponse200ReportType0  # noqa: PLC0415
        from ..models.vendor_failure import VendorFailure  # noqa: PLC0415

        d = dict(src_dict)
        supported = d.pop("supported")

        platform = d.pop("platform")

        def _parse_report(data: object) -> GetAdsAdQualityResponse200ReportType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                report_type_0 = GetAdsAdQualityResponse200ReportType0.from_dict(data)

                return report_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(GetAdsAdQualityResponse200ReportType0 | None, data)

        report = _parse_report(d.pop("report"))

        needs_reconnect = d.pop("needs_reconnect", UNSET)

        def _parse_failure(data: object) -> None | Unset | VendorFailure:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                failure_type_1 = VendorFailure.from_dict(data)

                return failure_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | VendorFailure, data)

        failure = _parse_failure(d.pop("failure", UNSET))

        get_ads_ad_quality_response_200 = cls(
            supported=supported,
            platform=platform,
            report=report,
            needs_reconnect=needs_reconnect,
            failure=failure,
        )

        get_ads_ad_quality_response_200.additional_properties = d
        return get_ads_ad_quality_response_200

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
