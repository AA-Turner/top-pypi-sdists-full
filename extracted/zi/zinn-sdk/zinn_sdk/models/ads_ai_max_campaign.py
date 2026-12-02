from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_ai_max_campaign_basis import AdsAiMaxCampaignBasis
from ..models.ads_ai_max_campaign_verdict import AdsAiMaxCampaignVerdict

if TYPE_CHECKING:
    from ..models.ads_ai_max_figures import AdsAiMaxFigures


T = TypeVar("T", bound="AdsAiMaxCampaign")


@_attrs_define
class AdsAiMaxCampaign:
    """
    Attributes:
        campaign_id (str):
        campaign (str):
        expanded (AdsAiMaxFigures):
        keyword (AdsAiMaxFigures):
        verdict (AdsAiMaxCampaignVerdict):
        basis (AdsAiMaxCampaignBasis):
        return_pct (int | None):
    """

    campaign_id: str
    campaign: str
    expanded: AdsAiMaxFigures
    keyword: AdsAiMaxFigures
    verdict: AdsAiMaxCampaignVerdict
    basis: AdsAiMaxCampaignBasis
    return_pct: int | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        campaign_id = self.campaign_id

        campaign = self.campaign

        expanded = self.expanded.to_dict()

        keyword = self.keyword.to_dict()

        verdict = self.verdict.value

        basis = self.basis.value

        return_pct: int | None
        return_pct = self.return_pct

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "campaign_id": campaign_id,
                "campaign": campaign,
                "expanded": expanded,
                "keyword": keyword,
                "verdict": verdict,
                "basis": basis,
                "return_pct": return_pct,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_ai_max_figures import AdsAiMaxFigures  # noqa: PLC0415

        d = dict(src_dict)
        campaign_id = d.pop("campaign_id")

        campaign = d.pop("campaign")

        expanded = AdsAiMaxFigures.from_dict(d.pop("expanded"))

        keyword = AdsAiMaxFigures.from_dict(d.pop("keyword"))

        verdict = AdsAiMaxCampaignVerdict(d.pop("verdict"))

        basis = AdsAiMaxCampaignBasis(d.pop("basis"))

        def _parse_return_pct(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        return_pct = _parse_return_pct(d.pop("return_pct"))

        ads_ai_max_campaign = cls(
            campaign_id=campaign_id,
            campaign=campaign,
            expanded=expanded,
            keyword=keyword,
            verdict=verdict,
            basis=basis,
            return_pct=return_pct,
        )

        ads_ai_max_campaign.additional_properties = d
        return ads_ai_max_campaign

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
