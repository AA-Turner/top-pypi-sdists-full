from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.send_email_marketing_message_body_channel import SendEmailMarketingMessageBodyChannel
from ..types import UNSET, Unset

T = TypeVar("T", bound="SendEmailMarketingMessageBody")


@_attrs_define
class SendEmailMarketingMessageBody:
    """
    Attributes:
        channel (SendEmailMarketingMessageBodyChannel | Unset):  Default: SendEmailMarketingMessageBodyChannel.SMS.
        text (str | Unset): The SMS text (required for `sms`; ignored for `whatsapp`). At most 1,530 characters (10
            parts) are sent.
        template (str | Unset): WhatsApp only (required): the name of a template Meta approved for this organisation's
            WhatsApp Business account (lower-case letters, digits, `_`).
        template_language (str | Unset): WhatsApp only (required) — the template's language code, e.g. `en_GB`.
        template_params (list[str] | Unset): WhatsApp only — the values for the template body's `{{1}}`, `{{2}}`, … in
            order.
    """

    channel: SendEmailMarketingMessageBodyChannel | Unset = SendEmailMarketingMessageBodyChannel.SMS
    text: str | Unset = UNSET
    template: str | Unset = UNSET
    template_language: str | Unset = UNSET
    template_params: list[str] | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        channel: str | Unset = UNSET
        if not isinstance(self.channel, Unset):
            channel = self.channel.value

        text = self.text

        template = self.template

        template_language = self.template_language

        template_params: list[str] | Unset = UNSET
        if not isinstance(self.template_params, Unset):
            template_params = self.template_params

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if channel is not UNSET:
            field_dict["channel"] = channel
        if text is not UNSET:
            field_dict["text"] = text
        if template is not UNSET:
            field_dict["template"] = template
        if template_language is not UNSET:
            field_dict["template_language"] = template_language
        if template_params is not UNSET:
            field_dict["template_params"] = template_params

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _channel = d.pop("channel", UNSET)
        channel: SendEmailMarketingMessageBodyChannel | Unset
        if isinstance(_channel, Unset):
            channel = UNSET
        else:
            channel = SendEmailMarketingMessageBodyChannel(_channel)

        text = d.pop("text", UNSET)

        template = d.pop("template", UNSET)

        template_language = d.pop("template_language", UNSET)

        template_params = cast(list[str], d.pop("template_params", UNSET))

        send_email_marketing_message_body = cls(
            channel=channel,
            text=text,
            template=template,
            template_language=template_language,
            template_params=template_params,
        )

        return send_email_marketing_message_body
