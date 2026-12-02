from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_qs_hosting_fix import AdsQsHostingFix


T = TypeVar("T", bound="AdsQsDiagnosisReportHosting")


@_attrs_define
class AdsQsDiagnosisReportHosting:
    """
    Attributes:
        site_id (UUID | Unset):
        fixes (list[AdsQsHostingFix] | Unset):
    """

    site_id: UUID | Unset = UNSET
    fixes: list[AdsQsHostingFix] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id: str | Unset = UNSET
        if not isinstance(self.site_id, Unset):
            site_id = str(self.site_id)

        fixes: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.fixes, Unset):
            fixes = []
            for fixes_item_data in self.fixes:
                fixes_item = fixes_item_data.to_dict()
                fixes.append(fixes_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if site_id is not UNSET:
            field_dict["site_id"] = site_id
        if fixes is not UNSET:
            field_dict["fixes"] = fixes

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_qs_hosting_fix import AdsQsHostingFix  # noqa: PLC0415

        d = dict(src_dict)
        _site_id = d.pop("site_id", UNSET)
        site_id: UUID | Unset
        if isinstance(_site_id, Unset):
            site_id = UNSET
        else:
            site_id = UUID(_site_id)

        _fixes = d.pop("fixes", UNSET)
        fixes: list[AdsQsHostingFix] | Unset = UNSET
        if _fixes is not UNSET:
            fixes = []
            for fixes_item_data in _fixes:
                fixes_item = AdsQsHostingFix.from_dict(fixes_item_data)

                fixes.append(fixes_item)

        ads_qs_diagnosis_report_hosting = cls(
            site_id=site_id,
            fixes=fixes,
        )

        ads_qs_diagnosis_report_hosting.additional_properties = d
        return ads_qs_diagnosis_report_hosting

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
