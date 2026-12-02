from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_shield_click_click_kind import AdsShieldClickClickKind
from ..models.ads_shield_click_cost_source import AdsShieldClickCostSource
from ..models.ads_shield_click_platform import AdsShieldClickPlatform
from ..models.ads_shield_click_reasons_item import AdsShieldClickReasonsItem
from ..models.ads_shield_click_verdict import AdsShieldClickVerdict
from ..types import UNSET, Unset

T = TypeVar("T", bound="GetAdsShieldClaimResponse200ClicksListItem")


@_attrs_define
class GetAdsShieldClaimResponse200ClicksListItem:
    """
    Attributes:
        id (UUID):
        site_id (UUID):
        host (str):
        platform (AdsShieldClickPlatform):
        click_kind (AdsShieldClickClickKind):
        clicked_at (datetime.datetime):
        score (int):
        reasons (list[AdsShieldClickReasonsItem]):
        verdict (AdsShieldClickVerdict):
        asn (int | None):
        asn_name (str):
        ip_masked (str):
        estimated_cost_minor (int | None):
        currency (str):
        evidence_available (bool):
        evidence_expires_at (datetime.datetime):
        gclid (str):
        ad_group_id (str):
        requests_after (int):
        same_ip_clicks_24h (int):
        same_network_clicks_24h (int):
        log_line (str):
        cost_source (AdsShieldClickCostSource | Unset):
        campaign_id (str | Unset):
        campaign_name (str | Unset):
        keyword (str | Unset):
        ip_country (str | Unset): The address's country (IP Geolocation by DB-IP).
        google_country (str | Unset): The country Google placed the click in.
    """

    id: UUID
    site_id: UUID
    host: str
    platform: AdsShieldClickPlatform
    click_kind: AdsShieldClickClickKind
    clicked_at: datetime.datetime
    score: int
    reasons: list[AdsShieldClickReasonsItem]
    verdict: AdsShieldClickVerdict
    asn: int | None
    asn_name: str
    ip_masked: str
    estimated_cost_minor: int | None
    currency: str
    evidence_available: bool
    evidence_expires_at: datetime.datetime
    gclid: str
    ad_group_id: str
    requests_after: int
    same_ip_clicks_24h: int
    same_network_clicks_24h: int
    log_line: str
    cost_source: AdsShieldClickCostSource | Unset = UNSET
    campaign_id: str | Unset = UNSET
    campaign_name: str | Unset = UNSET
    keyword: str | Unset = UNSET
    ip_country: str | Unset = UNSET
    google_country: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        site_id = str(self.site_id)

        host = self.host

        platform = self.platform.value

        click_kind = self.click_kind.value

        clicked_at = self.clicked_at.isoformat()

        score = self.score

        reasons = []
        for reasons_item_data in self.reasons:
            reasons_item = reasons_item_data.value
            reasons.append(reasons_item)

        verdict = self.verdict.value

        asn: int | None
        asn = self.asn

        asn_name = self.asn_name

        ip_masked = self.ip_masked

        estimated_cost_minor: int | None
        estimated_cost_minor = self.estimated_cost_minor

        currency = self.currency

        evidence_available = self.evidence_available

        evidence_expires_at = self.evidence_expires_at.isoformat()

        gclid = self.gclid

        ad_group_id = self.ad_group_id

        requests_after = self.requests_after

        same_ip_clicks_24h = self.same_ip_clicks_24h

        same_network_clicks_24h = self.same_network_clicks_24h

        log_line = self.log_line

        cost_source: str | Unset = UNSET
        if not isinstance(self.cost_source, Unset):
            cost_source = self.cost_source.value

        campaign_id = self.campaign_id

        campaign_name = self.campaign_name

        keyword = self.keyword

        ip_country = self.ip_country

        google_country = self.google_country

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "site_id": site_id,
                "host": host,
                "platform": platform,
                "click_kind": click_kind,
                "clicked_at": clicked_at,
                "score": score,
                "reasons": reasons,
                "verdict": verdict,
                "asn": asn,
                "asn_name": asn_name,
                "ip_masked": ip_masked,
                "estimated_cost_minor": estimated_cost_minor,
                "currency": currency,
                "evidence_available": evidence_available,
                "evidence_expires_at": evidence_expires_at,
                "gclid": gclid,
                "ad_group_id": ad_group_id,
                "requests_after": requests_after,
                "same_ip_clicks_24h": same_ip_clicks_24h,
                "same_network_clicks_24h": same_network_clicks_24h,
                "log_line": log_line,
            }
        )
        if cost_source is not UNSET:
            field_dict["cost_source"] = cost_source
        if campaign_id is not UNSET:
            field_dict["campaign_id"] = campaign_id
        if campaign_name is not UNSET:
            field_dict["campaign_name"] = campaign_name
        if keyword is not UNSET:
            field_dict["keyword"] = keyword
        if ip_country is not UNSET:
            field_dict["ip_country"] = ip_country
        if google_country is not UNSET:
            field_dict["google_country"] = google_country

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        site_id = UUID(d.pop("site_id"))

        host = d.pop("host")

        platform = AdsShieldClickPlatform(d.pop("platform"))

        click_kind = AdsShieldClickClickKind(d.pop("click_kind"))

        clicked_at = datetime.datetime.fromisoformat(d.pop("clicked_at"))

        score = d.pop("score")

        reasons = []
        _reasons = d.pop("reasons")
        for reasons_item_data in _reasons:
            reasons_item = AdsShieldClickReasonsItem(reasons_item_data)

            reasons.append(reasons_item)

        verdict = AdsShieldClickVerdict(d.pop("verdict"))

        def _parse_asn(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        asn = _parse_asn(d.pop("asn"))

        asn_name = d.pop("asn_name")

        ip_masked = d.pop("ip_masked")

        def _parse_estimated_cost_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        estimated_cost_minor = _parse_estimated_cost_minor(d.pop("estimated_cost_minor"))

        currency = d.pop("currency")

        evidence_available = d.pop("evidence_available")

        evidence_expires_at = datetime.datetime.fromisoformat(d.pop("evidence_expires_at"))

        gclid = d.pop("gclid")

        ad_group_id = d.pop("ad_group_id")

        requests_after = d.pop("requests_after")

        same_ip_clicks_24h = d.pop("same_ip_clicks_24h")

        same_network_clicks_24h = d.pop("same_network_clicks_24h")

        log_line = d.pop("log_line")

        _cost_source = d.pop("cost_source", UNSET)
        cost_source: AdsShieldClickCostSource | Unset
        if isinstance(_cost_source, Unset):
            cost_source = UNSET
        else:
            cost_source = AdsShieldClickCostSource(_cost_source)

        campaign_id = d.pop("campaign_id", UNSET)

        campaign_name = d.pop("campaign_name", UNSET)

        keyword = d.pop("keyword", UNSET)

        ip_country = d.pop("ip_country", UNSET)

        google_country = d.pop("google_country", UNSET)

        get_ads_shield_claim_response_200_clicks_list_item = cls(
            id=id,
            site_id=site_id,
            host=host,
            platform=platform,
            click_kind=click_kind,
            clicked_at=clicked_at,
            score=score,
            reasons=reasons,
            verdict=verdict,
            asn=asn,
            asn_name=asn_name,
            ip_masked=ip_masked,
            estimated_cost_minor=estimated_cost_minor,
            currency=currency,
            evidence_available=evidence_available,
            evidence_expires_at=evidence_expires_at,
            gclid=gclid,
            ad_group_id=ad_group_id,
            requests_after=requests_after,
            same_ip_clicks_24h=same_ip_clicks_24h,
            same_network_clicks_24h=same_network_clicks_24h,
            log_line=log_line,
            cost_source=cost_source,
            campaign_id=campaign_id,
            campaign_name=campaign_name,
            keyword=keyword,
            ip_country=ip_country,
            google_country=google_country,
        )

        get_ads_shield_claim_response_200_clicks_list_item.additional_properties = d
        return get_ads_shield_claim_response_200_clicks_list_item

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
