from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ResumeZinnCampaignsPauseResponse200")


@_attrs_define
class ResumeZinnCampaignsPauseResponse200:
    """
    Attributes:
        resumed (int):
        campaigns_restarted (int): E-mail campaigns the pause had stopped that now carry on (an e-mail pause only).
    """

    resumed: int
    campaigns_restarted: int

    def to_dict(self) -> dict[str, Any]:
        resumed = self.resumed

        campaigns_restarted = self.campaigns_restarted

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "resumed": resumed,
                "campaigns_restarted": campaigns_restarted,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        resumed = d.pop("resumed")

        campaigns_restarted = d.pop("campaigns_restarted")

        resume_zinn_campaigns_pause_response_200 = cls(
            resumed=resumed,
            campaigns_restarted=campaigns_restarted,
        )

        return resume_zinn_campaigns_pause_response_200
