from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.ads_measurement_health_automation_item_switches import AdsMeasurementHealthAutomationItemSwitches


T = TypeVar("T", bound="AdsMeasurementHealthAutomationItem")


@_attrs_define
class AdsMeasurementHealthAutomationItem:
    """
    Attributes:
        campaign_id (str):
        campaign (str):
        switches (AdsMeasurementHealthAutomationItemSwitches):
    """

    campaign_id: str
    campaign: str
    switches: AdsMeasurementHealthAutomationItemSwitches

    def to_dict(self) -> dict[str, Any]:
        campaign_id = self.campaign_id

        campaign = self.campaign

        switches = self.switches.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "campaign_id": campaign_id,
                "campaign": campaign,
                "switches": switches,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_measurement_health_automation_item_switches import AdsMeasurementHealthAutomationItemSwitches  # noqa: PLC0415

        d = dict(src_dict)
        campaign_id = d.pop("campaign_id")

        campaign = d.pop("campaign")

        switches = AdsMeasurementHealthAutomationItemSwitches.from_dict(d.pop("switches"))

        ads_measurement_health_automation_item = cls(
            campaign_id=campaign_id,
            campaign=campaign,
            switches=switches,
        )

        return ads_measurement_health_automation_item
