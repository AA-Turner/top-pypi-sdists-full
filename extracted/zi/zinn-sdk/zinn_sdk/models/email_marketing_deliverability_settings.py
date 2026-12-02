from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

from ..models.email_marketing_deliverability_settings_overridden_item import (
    EmailMarketingDeliverabilitySettingsOverriddenItem,
)

if TYPE_CHECKING:
    from ..models.email_marketing_threshold_values import EmailMarketingThresholdValues


T = TypeVar("T", bound="EmailMarketingDeliverabilitySettings")


@_attrs_define
class EmailMarketingDeliverabilitySettings:
    """
    Attributes:
        org_id (UUID):
        effective (EmailMarketingThresholdValues):
        overridden (list[EmailMarketingDeliverabilitySettingsOverriddenItem]): The fields this organisation overrides;
            every other one follows `platform`.
        platform (EmailMarketingThresholdValues):
        staff_locked (bool): Staff locked the thresholds; only staff can change them.
        min_sample (int): Sends a campaign needs before any rate is judged.
    """

    org_id: UUID
    effective: EmailMarketingThresholdValues
    overridden: list[EmailMarketingDeliverabilitySettingsOverriddenItem]
    platform: EmailMarketingThresholdValues
    staff_locked: bool
    min_sample: int

    def to_dict(self) -> dict[str, Any]:
        org_id = str(self.org_id)

        effective = self.effective.to_dict()

        overridden = []
        for overridden_item_data in self.overridden:
            overridden_item = overridden_item_data.value
            overridden.append(overridden_item)

        platform = self.platform.to_dict()

        staff_locked = self.staff_locked

        min_sample = self.min_sample

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "org_id": org_id,
                "effective": effective,
                "overridden": overridden,
                "platform": platform,
                "staff_locked": staff_locked,
                "min_sample": min_sample,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.email_marketing_threshold_values import EmailMarketingThresholdValues  # noqa: PLC0415

        d = dict(src_dict)
        org_id = UUID(d.pop("org_id"))

        effective = EmailMarketingThresholdValues.from_dict(d.pop("effective"))

        overridden = []
        _overridden = d.pop("overridden")
        for overridden_item_data in _overridden:
            overridden_item = EmailMarketingDeliverabilitySettingsOverriddenItem(overridden_item_data)

            overridden.append(overridden_item)

        platform = EmailMarketingThresholdValues.from_dict(d.pop("platform"))

        staff_locked = d.pop("staff_locked")

        min_sample = d.pop("min_sample")

        email_marketing_deliverability_settings = cls(
            org_id=org_id,
            effective=effective,
            overridden=overridden,
            platform=platform,
            staff_locked=staff_locked,
            min_sample=min_sample,
        )

        return email_marketing_deliverability_settings
