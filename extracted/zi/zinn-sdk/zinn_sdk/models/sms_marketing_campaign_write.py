from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.sms_marketing_campaign_write_channel import SmsMarketingCampaignWriteChannel
from ..types import UNSET, Unset

T = TypeVar("T", bound="SmsMarketingCampaignWrite")


@_attrs_define
class SmsMarketingCampaignWrite:
    """
    Attributes:
        name (str | Unset):
        list_id (None | Unset | UUID):
        text (str | Unset): The message. Longer than 160 GSM-7 characters is sent (and priced) as several parts.
        channel (SmsMarketingCampaignWriteChannel | Unset): Chosen while the campaign is a draft. `whatsapp` sends
            `template` from the organisation's OWN WhatsApp Business account (0 Zinn® credit; Meta bills that account).
        template (str | Unset): WhatsApp only — the name of a template Meta approved for this account.
        template_language (str | Unset): WhatsApp only — the template's language code, e.g. `en_GB`.
        template_params (list[str] | Unset): WhatsApp only — the values for the template body's `{{1}}`, `{{2}}`, … in
            order (the same for every recipient).
    """

    name: str | Unset = UNSET
    list_id: None | Unset | UUID = UNSET
    text: str | Unset = UNSET
    channel: SmsMarketingCampaignWriteChannel | Unset = UNSET
    template: str | Unset = UNSET
    template_language: str | Unset = UNSET
    template_params: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        list_id: None | str | Unset
        if isinstance(self.list_id, Unset):
            list_id = UNSET
        elif isinstance(self.list_id, UUID):
            list_id = str(self.list_id)
        else:
            list_id = self.list_id

        text = self.text

        channel: str | Unset = UNSET
        if not isinstance(self.channel, Unset):
            channel = self.channel.value

        template = self.template

        template_language = self.template_language

        template_params: list[str] | Unset = UNSET
        if not isinstance(self.template_params, Unset):
            template_params = self.template_params

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if name is not UNSET:
            field_dict["name"] = name
        if list_id is not UNSET:
            field_dict["list_id"] = list_id
        if text is not UNSET:
            field_dict["text"] = text
        if channel is not UNSET:
            field_dict["channel"] = channel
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
        name = d.pop("name", UNSET)

        def _parse_list_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                list_id_type_0 = UUID(data)

                return list_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        list_id = _parse_list_id(d.pop("list_id", UNSET))

        text = d.pop("text", UNSET)

        _channel = d.pop("channel", UNSET)
        channel: SmsMarketingCampaignWriteChannel | Unset
        if isinstance(_channel, Unset):
            channel = UNSET
        else:
            channel = SmsMarketingCampaignWriteChannel(_channel)

        template = d.pop("template", UNSET)

        template_language = d.pop("template_language", UNSET)

        template_params = cast(list[str], d.pop("template_params", UNSET))

        sms_marketing_campaign_write = cls(
            name=name,
            list_id=list_id,
            text=text,
            channel=channel,
            template=template,
            template_language=template_language,
            template_params=template_params,
        )

        sms_marketing_campaign_write.additional_properties = d
        return sms_marketing_campaign_write

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
