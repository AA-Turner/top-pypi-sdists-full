from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_site_tag_served_google_labels import AdsSiteTagServedGoogleLabels


T = TypeVar("T", bound="AdsSiteTagServed")


@_attrs_define
class AdsSiteTagServed:
    """za-126: the ids this site actually serves — its own, else the organisation's tracking hub's.

    Attributes:
        google_ads_id (str | Unset):
        ga4_id (str | Unset):
        google_labels (AdsSiteTagServedGoogleLabels | Unset):
        microsoft_uet_id (str | Unset):
        meta_pixel_id (str | Unset):
    """

    google_ads_id: str | Unset = UNSET
    ga4_id: str | Unset = UNSET
    google_labels: AdsSiteTagServedGoogleLabels | Unset = UNSET
    microsoft_uet_id: str | Unset = UNSET
    meta_pixel_id: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        google_ads_id = self.google_ads_id

        ga4_id = self.ga4_id

        google_labels: dict[str, Any] | Unset = UNSET
        if not isinstance(self.google_labels, Unset):
            google_labels = self.google_labels.to_dict()

        microsoft_uet_id = self.microsoft_uet_id

        meta_pixel_id = self.meta_pixel_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if google_ads_id is not UNSET:
            field_dict["google_ads_id"] = google_ads_id
        if ga4_id is not UNSET:
            field_dict["ga4_id"] = ga4_id
        if google_labels is not UNSET:
            field_dict["google_labels"] = google_labels
        if microsoft_uet_id is not UNSET:
            field_dict["microsoft_uet_id"] = microsoft_uet_id
        if meta_pixel_id is not UNSET:
            field_dict["meta_pixel_id"] = meta_pixel_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_site_tag_served_google_labels import AdsSiteTagServedGoogleLabels  # noqa: PLC0415

        d = dict(src_dict)
        google_ads_id = d.pop("google_ads_id", UNSET)

        ga4_id = d.pop("ga4_id", UNSET)

        _google_labels = d.pop("google_labels", UNSET)
        google_labels: AdsSiteTagServedGoogleLabels | Unset
        if isinstance(_google_labels, Unset):
            google_labels = UNSET
        else:
            google_labels = AdsSiteTagServedGoogleLabels.from_dict(_google_labels)

        microsoft_uet_id = d.pop("microsoft_uet_id", UNSET)

        meta_pixel_id = d.pop("meta_pixel_id", UNSET)

        ads_site_tag_served = cls(
            google_ads_id=google_ads_id,
            ga4_id=ga4_id,
            google_labels=google_labels,
            microsoft_uet_id=microsoft_uet_id,
            meta_pixel_id=meta_pixel_id,
        )

        ads_site_tag_served.additional_properties = d
        return ads_site_tag_served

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
