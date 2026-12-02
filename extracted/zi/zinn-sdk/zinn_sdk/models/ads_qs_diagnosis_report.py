from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_qs_diagnosis_report_hosting import AdsQsDiagnosisReportHosting


T = TypeVar("T", bound="AdsQsDiagnosisReport")


@_attrs_define
class AdsQsDiagnosisReport:
    """The landing page's page-speed reading (landing page only).

    Attributes:
        url (str | Unset):
        checked (bool | Unset):
        lcp_ms (int | None | Unset):
        cls_milli (int | None | Unset):
        lcp_limit_ms (int | Unset):
        slow (bool | Unset):
        opportunities (list[str] | Unset):
        hosting (AdsQsDiagnosisReportHosting | Unset):
    """

    url: str | Unset = UNSET
    checked: bool | Unset = UNSET
    lcp_ms: int | None | Unset = UNSET
    cls_milli: int | None | Unset = UNSET
    lcp_limit_ms: int | Unset = UNSET
    slow: bool | Unset = UNSET
    opportunities: list[str] | Unset = UNSET
    hosting: AdsQsDiagnosisReportHosting | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        url = self.url

        checked = self.checked

        lcp_ms: int | None | Unset
        if isinstance(self.lcp_ms, Unset):
            lcp_ms = UNSET
        else:
            lcp_ms = self.lcp_ms

        cls_milli: int | None | Unset
        if isinstance(self.cls_milli, Unset):
            cls_milli = UNSET
        else:
            cls_milli = self.cls_milli

        lcp_limit_ms = self.lcp_limit_ms

        slow = self.slow

        opportunities: list[str] | Unset = UNSET
        if not isinstance(self.opportunities, Unset):
            opportunities = self.opportunities

        hosting: dict[str, Any] | Unset = UNSET
        if not isinstance(self.hosting, Unset):
            hosting = self.hosting.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if url is not UNSET:
            field_dict["url"] = url
        if checked is not UNSET:
            field_dict["checked"] = checked
        if lcp_ms is not UNSET:
            field_dict["lcp_ms"] = lcp_ms
        if cls_milli is not UNSET:
            field_dict["cls_milli"] = cls_milli
        if lcp_limit_ms is not UNSET:
            field_dict["lcp_limit_ms"] = lcp_limit_ms
        if slow is not UNSET:
            field_dict["slow"] = slow
        if opportunities is not UNSET:
            field_dict["opportunities"] = opportunities
        if hosting is not UNSET:
            field_dict["hosting"] = hosting

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_qs_diagnosis_report_hosting import AdsQsDiagnosisReportHosting  # noqa: PLC0415

        d = dict(src_dict)
        url = d.pop("url", UNSET)

        checked = d.pop("checked", UNSET)

        def _parse_lcp_ms(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        lcp_ms = _parse_lcp_ms(d.pop("lcp_ms", UNSET))

        def _parse_cls_milli(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        cls_milli = _parse_cls_milli(d.pop("cls_milli", UNSET))

        lcp_limit_ms = d.pop("lcp_limit_ms", UNSET)

        slow = d.pop("slow", UNSET)

        opportunities = cast(list[str], d.pop("opportunities", UNSET))

        _hosting = d.pop("hosting", UNSET)
        hosting: AdsQsDiagnosisReportHosting | Unset
        if isinstance(_hosting, Unset):
            hosting = UNSET
        else:
            hosting = AdsQsDiagnosisReportHosting.from_dict(_hosting)

        ads_qs_diagnosis_report = cls(
            url=url,
            checked=checked,
            lcp_ms=lcp_ms,
            cls_milli=cls_milli,
            lcp_limit_ms=lcp_limit_ms,
            slow=slow,
            opportunities=opportunities,
            hosting=hosting,
        )

        ads_qs_diagnosis_report.additional_properties = d
        return ads_qs_diagnosis_report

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
