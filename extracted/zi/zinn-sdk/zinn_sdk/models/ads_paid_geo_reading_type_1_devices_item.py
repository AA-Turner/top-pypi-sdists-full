from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_paid_geo_reading_type_1_devices_item_device import AdsPaidGeoReadingType1DevicesItemDevice
from ..models.ads_paid_geo_reading_type_1_devices_item_verdict import AdsPaidGeoReadingType1DevicesItemVerdict

T = TypeVar("T", bound="AdsPaidGeoReadingType1DevicesItem")


@_attrs_define
class AdsPaidGeoReadingType1DevicesItem:
    """
    Attributes:
        campaign_id (str):
        campaign (str):
        device (AdsPaidGeoReadingType1DevicesItemDevice):
        cost_micros (int):
        sales (float):
        revenue_minor (int):
        modifier (float):
        proposed_modifier (float | None):
        verdict (AdsPaidGeoReadingType1DevicesItemVerdict):
        outcome (str):
    """

    campaign_id: str
    campaign: str
    device: AdsPaidGeoReadingType1DevicesItemDevice
    cost_micros: int
    sales: float
    revenue_minor: int
    modifier: float
    proposed_modifier: float | None
    verdict: AdsPaidGeoReadingType1DevicesItemVerdict
    outcome: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        campaign_id = self.campaign_id

        campaign = self.campaign

        device = self.device.value

        cost_micros = self.cost_micros

        sales = self.sales

        revenue_minor = self.revenue_minor

        modifier = self.modifier

        proposed_modifier: float | None
        proposed_modifier = self.proposed_modifier

        verdict = self.verdict.value

        outcome = self.outcome

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "campaign_id": campaign_id,
                "campaign": campaign,
                "device": device,
                "cost_micros": cost_micros,
                "sales": sales,
                "revenue_minor": revenue_minor,
                "modifier": modifier,
                "proposed_modifier": proposed_modifier,
                "verdict": verdict,
                "outcome": outcome,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        campaign_id = d.pop("campaign_id")

        campaign = d.pop("campaign")

        device = AdsPaidGeoReadingType1DevicesItemDevice(d.pop("device"))

        cost_micros = d.pop("cost_micros")

        sales = d.pop("sales")

        revenue_minor = d.pop("revenue_minor")

        modifier = d.pop("modifier")

        def _parse_proposed_modifier(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        proposed_modifier = _parse_proposed_modifier(d.pop("proposed_modifier"))

        verdict = AdsPaidGeoReadingType1DevicesItemVerdict(d.pop("verdict"))

        outcome = d.pop("outcome")

        ads_paid_geo_reading_type_1_devices_item = cls(
            campaign_id=campaign_id,
            campaign=campaign,
            device=device,
            cost_micros=cost_micros,
            sales=sales,
            revenue_minor=revenue_minor,
            modifier=modifier,
            proposed_modifier=proposed_modifier,
            verdict=verdict,
            outcome=outcome,
        )

        ads_paid_geo_reading_type_1_devices_item.additional_properties = d
        return ads_paid_geo_reading_type_1_devices_item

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
