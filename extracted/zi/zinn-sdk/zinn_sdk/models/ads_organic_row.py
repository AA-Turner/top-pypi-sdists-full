from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsOrganicRow")


@_attrs_define
class AdsOrganicRow:
    """One enabled keyword beside the same query's organic reading (za-191).

    Attributes:
        query (str):
        campaign (str):
        match_type (str):
        paid_clicks (int):
        paid_cost_micros (int): Micros of the account currency.
        paid_conversions (float):
        cpc_bid_micros (int): The keyword's own manual bid; 0 = none (automated bidding).
        organic_found (bool): False: Search Console has no row for this query in the window.
        organic_clicks (int):
        organic_impressions (int):
        organic_position (float | None):
        verdict (str): `top` · `weak` · `fine` · `thin` (too few clicks to judge) · empty before the first run.
        last_action (str): `lower` · `pause` · `raise` — the last proposal made, or empty.
        last_proposed_at (datetime.datetime | None):
        refreshed_at (datetime.datetime):
    """

    query: str
    campaign: str
    match_type: str
    paid_clicks: int
    paid_cost_micros: int
    paid_conversions: float
    cpc_bid_micros: int
    organic_found: bool
    organic_clicks: int
    organic_impressions: int
    organic_position: float | None
    verdict: str
    last_action: str
    last_proposed_at: datetime.datetime | None
    refreshed_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        query = self.query

        campaign = self.campaign

        match_type = self.match_type

        paid_clicks = self.paid_clicks

        paid_cost_micros = self.paid_cost_micros

        paid_conversions = self.paid_conversions

        cpc_bid_micros = self.cpc_bid_micros

        organic_found = self.organic_found

        organic_clicks = self.organic_clicks

        organic_impressions = self.organic_impressions

        organic_position: float | None
        organic_position = self.organic_position

        verdict = self.verdict

        last_action = self.last_action

        last_proposed_at: None | str
        if isinstance(self.last_proposed_at, datetime.datetime):
            last_proposed_at = self.last_proposed_at.isoformat()
        else:
            last_proposed_at = self.last_proposed_at

        refreshed_at = self.refreshed_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "query": query,
                "campaign": campaign,
                "match_type": match_type,
                "paid_clicks": paid_clicks,
                "paid_cost_micros": paid_cost_micros,
                "paid_conversions": paid_conversions,
                "cpc_bid_micros": cpc_bid_micros,
                "organic_found": organic_found,
                "organic_clicks": organic_clicks,
                "organic_impressions": organic_impressions,
                "organic_position": organic_position,
                "verdict": verdict,
                "last_action": last_action,
                "last_proposed_at": last_proposed_at,
                "refreshed_at": refreshed_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        query = d.pop("query")

        campaign = d.pop("campaign")

        match_type = d.pop("match_type")

        paid_clicks = d.pop("paid_clicks")

        paid_cost_micros = d.pop("paid_cost_micros")

        paid_conversions = d.pop("paid_conversions")

        cpc_bid_micros = d.pop("cpc_bid_micros")

        organic_found = d.pop("organic_found")

        organic_clicks = d.pop("organic_clicks")

        organic_impressions = d.pop("organic_impressions")

        def _parse_organic_position(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        organic_position = _parse_organic_position(d.pop("organic_position"))

        verdict = d.pop("verdict")

        last_action = d.pop("last_action")

        def _parse_last_proposed_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_proposed_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_proposed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_proposed_at = _parse_last_proposed_at(d.pop("last_proposed_at"))

        refreshed_at = datetime.datetime.fromisoformat(d.pop("refreshed_at"))

        ads_organic_row = cls(
            query=query,
            campaign=campaign,
            match_type=match_type,
            paid_clicks=paid_clicks,
            paid_cost_micros=paid_cost_micros,
            paid_conversions=paid_conversions,
            cpc_bid_micros=cpc_bid_micros,
            organic_found=organic_found,
            organic_clicks=organic_clicks,
            organic_impressions=organic_impressions,
            organic_position=organic_position,
            verdict=verdict,
            last_action=last_action,
            last_proposed_at=last_proposed_at,
            refreshed_at=refreshed_at,
        )

        ads_organic_row.additional_properties = d
        return ads_organic_row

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
