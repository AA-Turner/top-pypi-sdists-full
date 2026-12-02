from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

from ..models.zinn_campaigns_channel_pause_channel import ZinnCampaignsChannelPauseChannel

if TYPE_CHECKING:
    from ..models.zinn_campaigns_channel_pause_detail import ZinnCampaignsChannelPauseDetail


T = TypeVar("T", bound="ZinnCampaignsChannelPause")


@_attrs_define
class ZinnCampaignsChannelPause:
    """
    Attributes:
        id (UUID):
        org_id (UUID):
        org_name (str):
        channel (ZinnCampaignsChannelPauseChannel):
        reason (str):
        detail (ZinnCampaignsChannelPauseDetail):
        paused_at (datetime.datetime):
    """

    id: UUID
    org_id: UUID
    org_name: str
    channel: ZinnCampaignsChannelPauseChannel
    reason: str
    detail: ZinnCampaignsChannelPauseDetail
    paused_at: datetime.datetime

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        org_id = str(self.org_id)

        org_name = self.org_name

        channel = self.channel.value

        reason = self.reason

        detail = self.detail.to_dict()

        paused_at = self.paused_at.isoformat()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "org_name": org_name,
                "channel": channel,
                "reason": reason,
                "detail": detail,
                "paused_at": paused_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.zinn_campaigns_channel_pause_detail import ZinnCampaignsChannelPauseDetail  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        org_name = d.pop("org_name")

        channel = ZinnCampaignsChannelPauseChannel(d.pop("channel"))

        reason = d.pop("reason")

        detail = ZinnCampaignsChannelPauseDetail.from_dict(d.pop("detail"))

        paused_at = datetime.datetime.fromisoformat(d.pop("paused_at"))

        zinn_campaigns_channel_pause = cls(
            id=id,
            org_id=org_id,
            org_name=org_name,
            channel=channel,
            reason=reason,
            detail=detail,
            paused_at=paused_at,
        )

        return zinn_campaigns_channel_pause
