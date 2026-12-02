from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsReportRowsRowsItem")


@_attrs_define
class AdsReportRowsRowsItem:
    """
    Attributes:
        day (datetime.date):
        client_org_id (UUID):
        client (str):
        connection_id (UUID):
        account (str):
        platform (str):
        currency (str):
        campaign_id (str):
        campaign (str):
        impressions (int):
        clicks (int):
        cost_micros (int):
        conversions_milli (int): BIDDABLE conversions x 1000 only (the goals the network bids on). Kept under its old
            name so a saved Looker Studio report never changes meaning; see recorded_conversions_milli.
        value_micros (int):
        recorded_conversions_milli (int): RECORDED conversions x 1000 (MSALLCONV-FU2): every conversion the network
            recorded, biddable goal or not (Microsoft `AllConversions`, Google `metrics.all_conversions`; a day stored
            before that column read its biddable figure).
    """

    day: datetime.date
    client_org_id: UUID
    client: str
    connection_id: UUID
    account: str
    platform: str
    currency: str
    campaign_id: str
    campaign: str
    impressions: int
    clicks: int
    cost_micros: int
    conversions_milli: int
    value_micros: int
    recorded_conversions_milli: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        day = self.day.isoformat()

        client_org_id = str(self.client_org_id)

        client = self.client

        connection_id = str(self.connection_id)

        account = self.account

        platform = self.platform

        currency = self.currency

        campaign_id = self.campaign_id

        campaign = self.campaign

        impressions = self.impressions

        clicks = self.clicks

        cost_micros = self.cost_micros

        conversions_milli = self.conversions_milli

        value_micros = self.value_micros

        recorded_conversions_milli = self.recorded_conversions_milli

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "day": day,
                "client_org_id": client_org_id,
                "client": client,
                "connection_id": connection_id,
                "account": account,
                "platform": platform,
                "currency": currency,
                "campaign_id": campaign_id,
                "campaign": campaign,
                "impressions": impressions,
                "clicks": clicks,
                "cost_micros": cost_micros,
                "conversions_milli": conversions_milli,
                "value_micros": value_micros,
                "recorded_conversions_milli": recorded_conversions_milli,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        day = datetime.date.fromisoformat(d.pop("day"))

        client_org_id = UUID(d.pop("client_org_id"))

        client = d.pop("client")

        connection_id = UUID(d.pop("connection_id"))

        account = d.pop("account")

        platform = d.pop("platform")

        currency = d.pop("currency")

        campaign_id = d.pop("campaign_id")

        campaign = d.pop("campaign")

        impressions = d.pop("impressions")

        clicks = d.pop("clicks")

        cost_micros = d.pop("cost_micros")

        conversions_milli = d.pop("conversions_milli")

        value_micros = d.pop("value_micros")

        recorded_conversions_milli = d.pop("recorded_conversions_milli")

        ads_report_rows_rows_item = cls(
            day=day,
            client_org_id=client_org_id,
            client=client,
            connection_id=connection_id,
            account=account,
            platform=platform,
            currency=currency,
            campaign_id=campaign_id,
            campaign=campaign,
            impressions=impressions,
            clicks=clicks,
            cost_micros=cost_micros,
            conversions_milli=conversions_milli,
            value_micros=value_micros,
            recorded_conversions_milli=recorded_conversions_milli,
        )

        ads_report_rows_rows_item.additional_properties = d
        return ads_report_rows_rows_item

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
