from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.create_ads_linkedin_change_body_action import CreateAdsLinkedinChangeBodyAction
from ..types import UNSET, Unset

T = TypeVar("T", bound="CreateAdsLinkedinChangeBody")


@_attrs_define
class CreateAdsLinkedinChangeBody:
    """
    Attributes:
        action (CreateAdsLinkedinChangeBodyAction):
        campaign_id (str):
        amount_micros (int | Unset): The new daily budget or bid in micros of the campaign's currency (1 unit =
            1,000,000).
    """

    action: CreateAdsLinkedinChangeBodyAction
    campaign_id: str
    amount_micros: int | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        action = self.action.value

        campaign_id = self.campaign_id

        amount_micros = self.amount_micros

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "action": action,
                "campaign_id": campaign_id,
            }
        )
        if amount_micros is not UNSET:
            field_dict["amount_micros"] = amount_micros

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        action = CreateAdsLinkedinChangeBodyAction(d.pop("action"))

        campaign_id = d.pop("campaign_id")

        amount_micros = d.pop("amount_micros", UNSET)

        create_ads_linkedin_change_body = cls(
            action=action,
            campaign_id=campaign_id,
            amount_micros=amount_micros,
        )

        return create_ads_linkedin_change_body
