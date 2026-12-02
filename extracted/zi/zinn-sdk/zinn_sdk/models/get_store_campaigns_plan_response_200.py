from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.get_store_campaigns_plan_response_200_pro import GetStoreCampaignsPlanResponse200Pro
from ..models.get_store_campaigns_plan_response_200_trial_days import GetStoreCampaignsPlanResponse200TrialDays

T = TypeVar("T", bound="GetStoreCampaignsPlanResponse200")


@_attrs_define
class GetStoreCampaignsPlanResponse200:
    """
    Attributes:
        pro (GetStoreCampaignsPlanResponse200Pro):
        plan_paid (bool): A paid Campaigns plan exists (it may be unusable while the account is not in good standing).
        plan_code (str): The paid plan's code, or empty.
        trial_days (GetStoreCampaignsPlanResponse200TrialDays):
        trial_ends_at (datetime.datetime | None):
    """

    pro: GetStoreCampaignsPlanResponse200Pro
    plan_paid: bool
    plan_code: str
    trial_days: GetStoreCampaignsPlanResponse200TrialDays
    trial_ends_at: datetime.datetime | None

    def to_dict(self) -> dict[str, Any]:
        pro = self.pro.value

        plan_paid = self.plan_paid

        plan_code = self.plan_code

        trial_days = self.trial_days.value

        trial_ends_at: None | str
        if isinstance(self.trial_ends_at, datetime.datetime):
            trial_ends_at = self.trial_ends_at.isoformat()
        else:
            trial_ends_at = self.trial_ends_at

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "pro": pro,
                "plan_paid": plan_paid,
                "plan_code": plan_code,
                "trial_days": trial_days,
                "trial_ends_at": trial_ends_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        pro = GetStoreCampaignsPlanResponse200Pro(d.pop("pro"))

        plan_paid = d.pop("plan_paid")

        plan_code = d.pop("plan_code")

        trial_days = GetStoreCampaignsPlanResponse200TrialDays(d.pop("trial_days"))

        def _parse_trial_ends_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                trial_ends_at_type_0 = datetime.datetime.fromisoformat(data)

                return trial_ends_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        trial_ends_at = _parse_trial_ends_at(d.pop("trial_ends_at"))

        get_store_campaigns_plan_response_200 = cls(
            pro=pro,
            plan_paid=plan_paid,
            plan_code=plan_code,
            trial_days=trial_days,
            trial_ends_at=trial_ends_at,
        )

        return get_store_campaigns_plan_response_200
