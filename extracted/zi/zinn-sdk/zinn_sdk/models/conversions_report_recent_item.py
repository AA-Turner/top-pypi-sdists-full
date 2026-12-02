from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.conversion_send_status import ConversionSendStatus
from ..models.conversions_report_recent_item_attribution import ConversionsReportRecentItemAttribution
from ..models.conversions_report_recent_item_kind import ConversionsReportRecentItemKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="ConversionsReportRecentItem")


@_attrs_define
class ConversionsReportRecentItem:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        occurred_at (datetime.datetime):
        product (str):
        kind (ConversionsReportRecentItemKind):
        value_minor (int): Signed — a refund is negative.
        currency (str):
        value_usd_minor (int):
        site (str):
        source (str):
        campaign (str):
        attribution (ConversionsReportRecentItemAttribution):
        live (bool): `false` = the store's sandbox (a test).
        ads_status (ConversionSendStatus):
        ads_reason (str):
        ga4_status (ConversionSendStatus):
        ga4_reason (str):
        channel (str | Unset): docs/1002 §7 — the channel class: `google_ads`, `microsoft_ads`, `meta_ads`,
            `paid_other`, `affiliate`, `email`, `product_site`, `v1_partner`, `organic_search`, `organic_social`,
            `referral`, `direct`, `unknown`; blank until classified.
        ads_keyword (str | Unset):
    """

    id: UUID
    occurred_at: datetime.datetime
    product: str
    kind: ConversionsReportRecentItemKind
    value_minor: int
    currency: str
    value_usd_minor: int
    site: str
    source: str
    campaign: str
    attribution: ConversionsReportRecentItemAttribution
    live: bool
    ads_status: ConversionSendStatus
    ads_reason: str
    ga4_status: ConversionSendStatus
    ga4_reason: str
    channel: str | Unset = UNSET
    ads_keyword: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        occurred_at = self.occurred_at.isoformat()

        product = self.product

        kind = self.kind.value

        value_minor = self.value_minor

        currency = self.currency

        value_usd_minor = self.value_usd_minor

        site = self.site

        source = self.source

        campaign = self.campaign

        attribution = self.attribution.value

        live = self.live

        ads_status = self.ads_status.value

        ads_reason = self.ads_reason

        ga4_status = self.ga4_status.value

        ga4_reason = self.ga4_reason

        channel = self.channel

        ads_keyword = self.ads_keyword

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "occurred_at": occurred_at,
                "product": product,
                "kind": kind,
                "value_minor": value_minor,
                "currency": currency,
                "value_usd_minor": value_usd_minor,
                "site": site,
                "source": source,
                "campaign": campaign,
                "attribution": attribution,
                "live": live,
                "ads_status": ads_status,
                "ads_reason": ads_reason,
                "ga4_status": ga4_status,
                "ga4_reason": ga4_reason,
            }
        )
        if channel is not UNSET:
            field_dict["channel"] = channel
        if ads_keyword is not UNSET:
            field_dict["ads_keyword"] = ads_keyword

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        occurred_at = datetime.datetime.fromisoformat(d.pop("occurred_at"))

        product = d.pop("product")

        kind = ConversionsReportRecentItemKind(d.pop("kind"))

        value_minor = d.pop("value_minor")

        currency = d.pop("currency")

        value_usd_minor = d.pop("value_usd_minor")

        site = d.pop("site")

        source = d.pop("source")

        campaign = d.pop("campaign")

        attribution = ConversionsReportRecentItemAttribution(d.pop("attribution"))

        live = d.pop("live")

        ads_status = ConversionSendStatus(d.pop("ads_status"))

        ads_reason = d.pop("ads_reason")

        ga4_status = ConversionSendStatus(d.pop("ga4_status"))

        ga4_reason = d.pop("ga4_reason")

        channel = d.pop("channel", UNSET)

        ads_keyword = d.pop("ads_keyword", UNSET)

        conversions_report_recent_item = cls(
            id=id,
            occurred_at=occurred_at,
            product=product,
            kind=kind,
            value_minor=value_minor,
            currency=currency,
            value_usd_minor=value_usd_minor,
            site=site,
            source=source,
            campaign=campaign,
            attribution=attribution,
            live=live,
            ads_status=ads_status,
            ads_reason=ads_reason,
            ga4_status=ga4_status,
            ga4_reason=ga4_reason,
            channel=channel,
            ads_keyword=ads_keyword,
        )

        conversions_report_recent_item.additional_properties = d
        return conversions_report_recent_item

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
