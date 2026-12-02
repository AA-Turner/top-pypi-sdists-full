from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_qs_diagnosis_weakest import AdsQsDiagnosisWeakest

if TYPE_CHECKING:
    from ..models.ads_qs_diagnosis_change_type_0 import AdsQsDiagnosisChangeType0
    from ..models.ads_qs_diagnosis_fix import AdsQsDiagnosisFix
    from ..models.ads_qs_diagnosis_report import AdsQsDiagnosisReport


T = TypeVar("T", bound="AdsQsDiagnosis")


@_attrs_define
class AdsQsDiagnosis:
    """
    Attributes:
        id (UUID):
        keyword (str):
        match_type (str):
        ad_group (str):
        campaign (str):
        quality_score (int):
        ad_relevance (str): BELOW_AVERAGE, AVERAGE, ABOVE_AVERAGE or empty.
        expected_ctr (str):
        landing_page (str):
        impressions (int):
        weakest (AdsQsDiagnosisWeakest):
        fix (AdsQsDiagnosisFix):
        change (AdsQsDiagnosisChangeType0 | None):
        final_url (str):
        report (AdsQsDiagnosisReport): The landing page's page-speed reading (landing page only).
        seen_at (datetime.datetime):
    """

    id: UUID
    keyword: str
    match_type: str
    ad_group: str
    campaign: str
    quality_score: int
    ad_relevance: str
    expected_ctr: str
    landing_page: str
    impressions: int
    weakest: AdsQsDiagnosisWeakest
    fix: AdsQsDiagnosisFix
    change: AdsQsDiagnosisChangeType0 | None
    final_url: str
    report: AdsQsDiagnosisReport
    seen_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.ads_qs_diagnosis_change_type_0 import AdsQsDiagnosisChangeType0  # noqa: PLC0415

        id = str(self.id)

        keyword = self.keyword

        match_type = self.match_type

        ad_group = self.ad_group

        campaign = self.campaign

        quality_score = self.quality_score

        ad_relevance = self.ad_relevance

        expected_ctr = self.expected_ctr

        landing_page = self.landing_page

        impressions = self.impressions

        weakest = self.weakest.value

        fix = self.fix.to_dict()

        change: dict[str, Any] | None
        if isinstance(self.change, AdsQsDiagnosisChangeType0):
            change = self.change.to_dict()
        else:
            change = self.change

        final_url = self.final_url

        report = self.report.to_dict()

        seen_at = self.seen_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "keyword": keyword,
                "match_type": match_type,
                "ad_group": ad_group,
                "campaign": campaign,
                "quality_score": quality_score,
                "ad_relevance": ad_relevance,
                "expected_ctr": expected_ctr,
                "landing_page": landing_page,
                "impressions": impressions,
                "weakest": weakest,
                "fix": fix,
                "change": change,
                "final_url": final_url,
                "report": report,
                "seen_at": seen_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_qs_diagnosis_change_type_0 import AdsQsDiagnosisChangeType0  # noqa: PLC0415
        from ..models.ads_qs_diagnosis_fix import AdsQsDiagnosisFix  # noqa: PLC0415
        from ..models.ads_qs_diagnosis_report import AdsQsDiagnosisReport  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        keyword = d.pop("keyword")

        match_type = d.pop("match_type")

        ad_group = d.pop("ad_group")

        campaign = d.pop("campaign")

        quality_score = d.pop("quality_score")

        ad_relevance = d.pop("ad_relevance")

        expected_ctr = d.pop("expected_ctr")

        landing_page = d.pop("landing_page")

        impressions = d.pop("impressions")

        weakest = AdsQsDiagnosisWeakest(d.pop("weakest"))

        fix = AdsQsDiagnosisFix.from_dict(d.pop("fix"))

        def _parse_change(data: object) -> AdsQsDiagnosisChangeType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                change_type_0 = AdsQsDiagnosisChangeType0.from_dict(data)

                return change_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsQsDiagnosisChangeType0 | None, data)

        change = _parse_change(d.pop("change"))

        final_url = d.pop("final_url")

        report = AdsQsDiagnosisReport.from_dict(d.pop("report"))

        seen_at = datetime.datetime.fromisoformat(d.pop("seen_at"))

        ads_qs_diagnosis = cls(
            id=id,
            keyword=keyword,
            match_type=match_type,
            ad_group=ad_group,
            campaign=campaign,
            quality_score=quality_score,
            ad_relevance=ad_relevance,
            expected_ctr=expected_ctr,
            landing_page=landing_page,
            impressions=impressions,
            weakest=weakest,
            fix=fix,
            change=change,
            final_url=final_url,
            report=report,
            seen_at=seen_at,
        )

        ads_qs_diagnosis.additional_properties = d
        return ads_qs_diagnosis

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
