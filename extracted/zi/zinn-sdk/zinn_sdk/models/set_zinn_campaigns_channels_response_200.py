from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.zinn_campaigns_channel_settings import ZinnCampaignsChannelSettings


T = TypeVar("T", bound="SetZinnCampaignsChannelsResponse200")


@_attrs_define
class SetZinnCampaignsChannelsResponse200:
    """
    Attributes:
        settings (ZinnCampaignsChannelSettings):
    """

    settings: ZinnCampaignsChannelSettings

    def to_dict(self) -> dict[str, Any]:
        settings = self.settings.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "settings": settings,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.zinn_campaigns_channel_settings import ZinnCampaignsChannelSettings  # noqa: PLC0415

        d = dict(src_dict)
        settings = ZinnCampaignsChannelSettings.from_dict(d.pop("settings"))

        set_zinn_campaigns_channels_response_200 = cls(
            settings=settings,
        )

        return set_zinn_campaigns_channels_response_200
