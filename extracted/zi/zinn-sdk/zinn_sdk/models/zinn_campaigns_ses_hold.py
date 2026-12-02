from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

from ..models.zinn_campaigns_ses_hold_alarm_state import ZinnCampaignsSesHoldAlarmState
from ..models.zinn_campaigns_ses_hold_provider import ZinnCampaignsSesHoldProvider
from ..models.zinn_campaigns_ses_hold_reason import ZinnCampaignsSesHoldReason

if TYPE_CHECKING:
    from ..models.zinn_campaigns_ses_hold_detail import ZinnCampaignsSesHoldDetail


T = TypeVar("T", bound="ZinnCampaignsSesHold")


@_attrs_define
class ZinnCampaignsSesHold:
    """
    Attributes:
        id (UUID):
        provider (ZinnCampaignsSesHoldProvider):
        reason (ZinnCampaignsSesHoldReason): The alarm that opened the hold.
        detail (ZinnCampaignsSesHoldDetail):
        held_at (datetime.datetime):
        alarm_state (ZinnCampaignsSesHoldAlarmState): The rate alarms as Prometheus reports them now: `firing`, `clear`,
            or `unreadable` when Prometheus could not be read (never shown as `clear`). Lifting while one fires re-opens the
            hold at the next send.
    """

    id: UUID
    provider: ZinnCampaignsSesHoldProvider
    reason: ZinnCampaignsSesHoldReason
    detail: ZinnCampaignsSesHoldDetail
    held_at: datetime.datetime
    alarm_state: ZinnCampaignsSesHoldAlarmState

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        provider = self.provider.value

        reason = self.reason.value

        detail = self.detail.to_dict()

        held_at = self.held_at.isoformat()

        alarm_state = self.alarm_state.value

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "provider": provider,
                "reason": reason,
                "detail": detail,
                "held_at": held_at,
                "alarm_state": alarm_state,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.zinn_campaigns_ses_hold_detail import ZinnCampaignsSesHoldDetail  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        provider = ZinnCampaignsSesHoldProvider(d.pop("provider"))

        reason = ZinnCampaignsSesHoldReason(d.pop("reason"))

        detail = ZinnCampaignsSesHoldDetail.from_dict(d.pop("detail"))

        held_at = datetime.datetime.fromisoformat(d.pop("held_at"))

        alarm_state = ZinnCampaignsSesHoldAlarmState(d.pop("alarm_state"))

        zinn_campaigns_ses_hold = cls(
            id=id,
            provider=provider,
            reason=reason,
            detail=detail,
            held_at=held_at,
            alarm_state=alarm_state,
        )

        return zinn_campaigns_ses_hold
