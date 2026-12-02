from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.zinn_campaigns_channel_pause import ZinnCampaignsChannelPause
    from ..models.zinn_campaigns_channel_settings import ZinnCampaignsChannelSettings
    from ..models.zinn_campaigns_ses_hold import ZinnCampaignsSesHold


T = TypeVar("T", bound="ZinnCampaignsChannels")


@_attrs_define
class ZinnCampaignsChannels:
    """
    Attributes:
        settings (ZinnCampaignsChannelSettings):
        pauses (list[ZinnCampaignsChannelPause]):
        ses_hold (None | ZinnCampaignsSesHold): The OPEN account-wide hold on managed Amazon SES sending, or null.
            Opened by the send gate when our SES account's bounce-rate or complaint-rate alarm fires; while open, every
            organisation's managed SES sends wait queued (nothing claimed or charged) until staff lift it
            (`liftZinnCampaignsSesHold`).
    """

    settings: ZinnCampaignsChannelSettings
    pauses: list[ZinnCampaignsChannelPause]
    ses_hold: None | ZinnCampaignsSesHold

    def to_dict(self) -> dict[str, Any]:
        from ..models.zinn_campaigns_ses_hold import ZinnCampaignsSesHold  # noqa: PLC0415

        settings = self.settings.to_dict()

        pauses = []
        for pauses_item_data in self.pauses:
            pauses_item = pauses_item_data.to_dict()
            pauses.append(pauses_item)

        ses_hold: dict[str, Any] | None
        if isinstance(self.ses_hold, ZinnCampaignsSesHold):
            ses_hold = self.ses_hold.to_dict()
        else:
            ses_hold = self.ses_hold

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "settings": settings,
                "pauses": pauses,
                "ses_hold": ses_hold,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.zinn_campaigns_channel_pause import ZinnCampaignsChannelPause  # noqa: PLC0415
        from ..models.zinn_campaigns_channel_settings import ZinnCampaignsChannelSettings  # noqa: PLC0415
        from ..models.zinn_campaigns_ses_hold import ZinnCampaignsSesHold  # noqa: PLC0415

        d = dict(src_dict)
        settings = ZinnCampaignsChannelSettings.from_dict(d.pop("settings"))

        pauses = []
        _pauses = d.pop("pauses")
        for pauses_item_data in _pauses:
            pauses_item = ZinnCampaignsChannelPause.from_dict(pauses_item_data)

            pauses.append(pauses_item)

        def _parse_ses_hold(data: object) -> None | ZinnCampaignsSesHold:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                ses_hold_type_1 = ZinnCampaignsSesHold.from_dict(data)

                return ses_hold_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | ZinnCampaignsSesHold, data)

        ses_hold = _parse_ses_hold(d.pop("ses_hold"))

        zinn_campaigns_channels = cls(
            settings=settings,
            pauses=pauses,
            ses_hold=ses_hold,
        )

        return zinn_campaigns_channels
