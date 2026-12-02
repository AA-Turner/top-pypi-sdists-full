from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="LiftZinnCampaignsSesHoldResponse200")


@_attrs_define
class LiftZinnCampaignsSesHoldResponse200:
    """
    Attributes:
        lifted (int):
    """

    lifted: int

    def to_dict(self) -> dict[str, Any]:
        lifted = self.lifted

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "lifted": lifted,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        lifted = d.pop("lifted")

        lift_zinn_campaigns_ses_hold_response_200 = cls(
            lifted=lifted,
        )

        return lift_zinn_campaigns_ses_hold_response_200
