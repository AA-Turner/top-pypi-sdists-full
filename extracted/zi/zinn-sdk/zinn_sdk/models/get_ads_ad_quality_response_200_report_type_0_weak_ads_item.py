from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_google_says import AdsGoogleSays
    from ..models.ads_quality_finding import AdsQualityFinding
    from ..models.ads_quality_score import AdsQualityScore


T = TypeVar("T", bound="GetAdsAdQualityResponse200ReportType0WeakAdsItem")


@_attrs_define
class GetAdsAdQualityResponse200ReportType0WeakAdsItem:
    """
    Attributes:
        resource (str):
        campaign (str):
        ad_group (str):
        final_url (str):
        google_strength (str):
        guards (list[AdsQualityFinding]):
        rewrite (AdsQualityScore): Zinn® Ads' own ad strength for an ad the network has not rated yet (the rubric: 15
            distinct headlines, 4 descriptions, the ad group's own keywords in headlines and its top keyword word for word
            in two descriptions, no repetition, length used, exactly one pin — headline 1, the advertiser's domain or brand
            — and six or more sitelinks on the campaign). Only GOOD or EXCELLENT with no `blocked` finding is ever
            published.
        headlines (list[str] | Unset):
        google_says (list[AdsGoogleSays] | Unset):
    """

    resource: str
    campaign: str
    ad_group: str
    final_url: str
    google_strength: str
    guards: list[AdsQualityFinding]
    rewrite: AdsQualityScore
    headlines: list[str] | Unset = UNSET
    google_says: list[AdsGoogleSays] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        resource = self.resource

        campaign = self.campaign

        ad_group = self.ad_group

        final_url = self.final_url

        google_strength = self.google_strength

        guards = []
        for guards_item_data in self.guards:
            guards_item = guards_item_data.to_dict()
            guards.append(guards_item)

        rewrite = self.rewrite.to_dict()

        headlines: list[str] | Unset = UNSET
        if not isinstance(self.headlines, Unset):
            headlines = self.headlines

        google_says: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.google_says, Unset):
            google_says = []
            for google_says_item_data in self.google_says:
                google_says_item = google_says_item_data.to_dict()
                google_says.append(google_says_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "resource": resource,
                "campaign": campaign,
                "ad_group": ad_group,
                "final_url": final_url,
                "google_strength": google_strength,
                "guards": guards,
                "rewrite": rewrite,
            }
        )
        if headlines is not UNSET:
            field_dict["headlines"] = headlines
        if google_says is not UNSET:
            field_dict["google_says"] = google_says

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_google_says import AdsGoogleSays  # noqa: PLC0415
        from ..models.ads_quality_finding import AdsQualityFinding  # noqa: PLC0415
        from ..models.ads_quality_score import AdsQualityScore  # noqa: PLC0415

        d = dict(src_dict)
        resource = d.pop("resource")

        campaign = d.pop("campaign")

        ad_group = d.pop("ad_group")

        final_url = d.pop("final_url")

        google_strength = d.pop("google_strength")

        guards = []
        _guards = d.pop("guards")
        for guards_item_data in _guards:
            guards_item = AdsQualityFinding.from_dict(guards_item_data)

            guards.append(guards_item)

        rewrite = AdsQualityScore.from_dict(d.pop("rewrite"))

        headlines = cast(list[str], d.pop("headlines", UNSET))

        _google_says = d.pop("google_says", UNSET)
        google_says: list[AdsGoogleSays] | Unset = UNSET
        if _google_says is not UNSET:
            google_says = []
            for google_says_item_data in _google_says:
                google_says_item = AdsGoogleSays.from_dict(google_says_item_data)

                google_says.append(google_says_item)

        get_ads_ad_quality_response_200_report_type_0_weak_ads_item = cls(
            resource=resource,
            campaign=campaign,
            ad_group=ad_group,
            final_url=final_url,
            google_strength=google_strength,
            guards=guards,
            rewrite=rewrite,
            headlines=headlines,
            google_says=google_says,
        )

        get_ads_ad_quality_response_200_report_type_0_weak_ads_item.additional_properties = d
        return get_ads_ad_quality_response_200_report_type_0_weak_ads_item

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
