from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="CampaignTestSend")


@_attrs_define
class CampaignTestSend:
    """
    Attributes:
        sent (bool):
        provider (str):
        channel (str): The channel the test actually went out on.
        to (str): Where it went. ⛔ Not `format: email` — on a connected channel this is the destination
            (`#announcements`, a chat id), and declaring it an e-mail address would make a truthful response fail its own
            contract test.
        from_ (str): Empty on a connected channel, which has no From header.
    """

    sent: bool
    provider: str
    channel: str
    to: str
    from_: str

    def to_dict(self) -> dict[str, Any]:
        sent = self.sent

        provider = self.provider

        channel = self.channel

        to = self.to

        from_ = self.from_

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "sent": sent,
                "provider": provider,
                "channel": channel,
                "to": to,
                "from": from_,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        sent = d.pop("sent")

        provider = d.pop("provider")

        channel = d.pop("channel")

        to = d.pop("to")

        from_ = d.pop("from")

        campaign_test_send = cls(
            sent=sent,
            provider=provider,
            channel=channel,
            to=to,
            from_=from_,
        )

        return campaign_test_send
