from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsAccountChecksSelfAuditKeywordsItem")


@_attrs_define
class AdsAccountChecksSelfAuditKeywordsItem:
    """
    Attributes:
        term (str):
        campaign (str):
        added (datetime.date):
        clicks (int):
        cost_micros (int):
        conversions_milli (int): RECORDED conversions x 1000 (MSALLCONV-FU2): every conversion the network recorded,
            biddable goal or not.
        paused (bool):
    """

    term: str
    campaign: str
    added: datetime.date
    clicks: int
    cost_micros: int
    conversions_milli: int
    paused: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        term = self.term

        campaign = self.campaign

        added = self.added.isoformat()

        clicks = self.clicks

        cost_micros = self.cost_micros

        conversions_milli = self.conversions_milli

        paused = self.paused

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "term": term,
                "campaign": campaign,
                "added": added,
                "clicks": clicks,
                "cost_micros": cost_micros,
                "conversions_milli": conversions_milli,
                "paused": paused,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        term = d.pop("term")

        campaign = d.pop("campaign")

        added = datetime.date.fromisoformat(d.pop("added"))

        clicks = d.pop("clicks")

        cost_micros = d.pop("cost_micros")

        conversions_milli = d.pop("conversions_milli")

        paused = d.pop("paused")

        ads_account_checks_self_audit_keywords_item = cls(
            term=term,
            campaign=campaign,
            added=added,
            clicks=clicks,
            cost_micros=cost_micros,
            conversions_milli=conversions_milli,
            paused=paused,
        )

        ads_account_checks_self_audit_keywords_item.additional_properties = d
        return ads_account_checks_self_audit_keywords_item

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
