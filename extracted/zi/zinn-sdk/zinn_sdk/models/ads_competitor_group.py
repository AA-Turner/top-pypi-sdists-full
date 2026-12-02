from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_competitor_group_kind import AdsCompetitorGroupKind
from ..models.ads_competitor_group_source import AdsCompetitorGroupSource
from ..models.ads_competitor_group_status import AdsCompetitorGroupStatus
from ..models.ads_competitor_group_verdict import AdsCompetitorGroupVerdict
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsCompetitorGroup")


@_attrs_define
class AdsCompetitorGroup:
    """
    Attributes:
        rival (str):
        language (str): The market's language code.
        campaign_id (str):
        ad_group (str): The proposed group, `<Rival> alternative`.
        status (AdsCompetitorGroupStatus): applied = sent by the Automatic mode, with an Undo (za-71).
        kind (AdsCompetitorGroupKind | Unset): za-71: a built group, or a blocked rival's campaign negatives.
        verdict (AdsCompetitorGroupVerdict | Unset): za-71: why a block blocks.
        negatives (list[str] | Unset): za-71: the EXACT campaign negatives of a block.
        refused (list[str] | Unset): Searches of a block the pre-check refused (an enabled keyword's query, or a search
            that converted); the rest were still sent.
        campaign (str | Unset):
        impressions (int | Unset):
        clicks (int | Unset):
        reason (str | Unset): Why it waits - noApprovedAd, noLandingPage, gateRefused, noBid (no enabled group bid and
            no Maximise-clicks ceiling to start the new group on), refused, failed, conflict.
        detail (list[str] | Unset):
        change_id (UUID | Unset):
        keywords (list[str] | Unset):
        final_url (str | Unset):
        source (AdsCompetitorGroupSource | Unset):
        headlines (list[str] | Unset):
        descriptions (list[str] | Unset):
    """

    rival: str
    language: str
    campaign_id: str
    ad_group: str
    status: AdsCompetitorGroupStatus
    kind: AdsCompetitorGroupKind | Unset = UNSET
    verdict: AdsCompetitorGroupVerdict | Unset = UNSET
    negatives: list[str] | Unset = UNSET
    refused: list[str] | Unset = UNSET
    campaign: str | Unset = UNSET
    impressions: int | Unset = UNSET
    clicks: int | Unset = UNSET
    reason: str | Unset = UNSET
    detail: list[str] | Unset = UNSET
    change_id: UUID | Unset = UNSET
    keywords: list[str] | Unset = UNSET
    final_url: str | Unset = UNSET
    source: AdsCompetitorGroupSource | Unset = UNSET
    headlines: list[str] | Unset = UNSET
    descriptions: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        rival = self.rival

        language = self.language

        campaign_id = self.campaign_id

        ad_group = self.ad_group

        status = self.status.value

        kind: str | Unset = UNSET
        if not isinstance(self.kind, Unset):
            kind = self.kind.value

        verdict: str | Unset = UNSET
        if not isinstance(self.verdict, Unset):
            verdict = self.verdict.value

        negatives: list[str] | Unset = UNSET
        if not isinstance(self.negatives, Unset):
            negatives = self.negatives

        refused: list[str] | Unset = UNSET
        if not isinstance(self.refused, Unset):
            refused = self.refused

        campaign = self.campaign

        impressions = self.impressions

        clicks = self.clicks

        reason = self.reason

        detail: list[str] | Unset = UNSET
        if not isinstance(self.detail, Unset):
            detail = self.detail

        change_id: str | Unset = UNSET
        if not isinstance(self.change_id, Unset):
            change_id = str(self.change_id)

        keywords: list[str] | Unset = UNSET
        if not isinstance(self.keywords, Unset):
            keywords = self.keywords

        final_url = self.final_url

        source: str | Unset = UNSET
        if not isinstance(self.source, Unset):
            source = self.source.value

        headlines: list[str] | Unset = UNSET
        if not isinstance(self.headlines, Unset):
            headlines = self.headlines

        descriptions: list[str] | Unset = UNSET
        if not isinstance(self.descriptions, Unset):
            descriptions = self.descriptions

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "rival": rival,
                "language": language,
                "campaign_id": campaign_id,
                "ad_group": ad_group,
                "status": status,
            }
        )
        if kind is not UNSET:
            field_dict["kind"] = kind
        if verdict is not UNSET:
            field_dict["verdict"] = verdict
        if negatives is not UNSET:
            field_dict["negatives"] = negatives
        if refused is not UNSET:
            field_dict["refused"] = refused
        if campaign is not UNSET:
            field_dict["campaign"] = campaign
        if impressions is not UNSET:
            field_dict["impressions"] = impressions
        if clicks is not UNSET:
            field_dict["clicks"] = clicks
        if reason is not UNSET:
            field_dict["reason"] = reason
        if detail is not UNSET:
            field_dict["detail"] = detail
        if change_id is not UNSET:
            field_dict["change_id"] = change_id
        if keywords is not UNSET:
            field_dict["keywords"] = keywords
        if final_url is not UNSET:
            field_dict["final_url"] = final_url
        if source is not UNSET:
            field_dict["source"] = source
        if headlines is not UNSET:
            field_dict["headlines"] = headlines
        if descriptions is not UNSET:
            field_dict["descriptions"] = descriptions

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        rival = d.pop("rival")

        language = d.pop("language")

        campaign_id = d.pop("campaign_id")

        ad_group = d.pop("ad_group")

        status = AdsCompetitorGroupStatus(d.pop("status"))

        _kind = d.pop("kind", UNSET)
        kind: AdsCompetitorGroupKind | Unset
        if isinstance(_kind, Unset):
            kind = UNSET
        else:
            kind = AdsCompetitorGroupKind(_kind)

        _verdict = d.pop("verdict", UNSET)
        verdict: AdsCompetitorGroupVerdict | Unset
        if isinstance(_verdict, Unset):
            verdict = UNSET
        else:
            verdict = AdsCompetitorGroupVerdict(_verdict)

        negatives = cast(list[str], d.pop("negatives", UNSET))

        refused = cast(list[str], d.pop("refused", UNSET))

        campaign = d.pop("campaign", UNSET)

        impressions = d.pop("impressions", UNSET)

        clicks = d.pop("clicks", UNSET)

        reason = d.pop("reason", UNSET)

        detail = cast(list[str], d.pop("detail", UNSET))

        _change_id = d.pop("change_id", UNSET)
        change_id: UUID | Unset
        if isinstance(_change_id, Unset):
            change_id = UNSET
        else:
            change_id = UUID(_change_id)

        keywords = cast(list[str], d.pop("keywords", UNSET))

        final_url = d.pop("final_url", UNSET)

        _source = d.pop("source", UNSET)
        source: AdsCompetitorGroupSource | Unset
        if isinstance(_source, Unset):
            source = UNSET
        else:
            source = AdsCompetitorGroupSource(_source)

        headlines = cast(list[str], d.pop("headlines", UNSET))

        descriptions = cast(list[str], d.pop("descriptions", UNSET))

        ads_competitor_group = cls(
            rival=rival,
            language=language,
            campaign_id=campaign_id,
            ad_group=ad_group,
            status=status,
            kind=kind,
            verdict=verdict,
            negatives=negatives,
            refused=refused,
            campaign=campaign,
            impressions=impressions,
            clicks=clicks,
            reason=reason,
            detail=detail,
            change_id=change_id,
            keywords=keywords,
            final_url=final_url,
            source=source,
            headlines=headlines,
            descriptions=descriptions,
        )

        ads_competitor_group.additional_properties = d
        return ads_competitor_group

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
