from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_campaign_write_ab_metric import EmailMarketingCampaignWriteAbMetric
from ..models.email_marketing_campaign_write_send_time_mode import EmailMarketingCampaignWriteSendTimeMode
from ..models.email_marketing_campaign_write_template import EmailMarketingCampaignWriteTemplate
from ..models.email_marketing_campaign_write_zerobounce_mode import EmailMarketingCampaignWriteZerobounceMode
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.email_marketing_campaign_block import EmailMarketingCampaignBlock


T = TypeVar("T", bound="EmailMarketingCampaignWrite")


@_attrs_define
class EmailMarketingCampaignWrite:
    """
    Attributes:
        name (str | Unset):
        list_id (None | Unset | UUID):
        segment_id (None | Unset | UUID): Narrows the list to the contacts matching this segment. Null = the whole list;
            an id that is not one of your segments is a 404, never the whole list.
        sender_id (None | Unset | UUID):
        from_name (str | Unset):
        reply_to (str | Unset):
        subject (str | Unset):
        preheader (str | Unset):
        html (str | Unset):
        text (str | Unset):
        template (EmailMarketingCampaignWriteTemplate | Unset): `basic` wraps the body in our layout; `raw` sends the
            HTML as written; `blocks` (F32 designer) is `basic` with `html` and `text` COMPILED by the server from `blocks`
            on every save (any `html`/`text` sent with it is ignored).
        blocks (list[EmailMarketingCampaignBlock] | None | Unset): F32 block designer layout. Cleaned on save: an
            unknown type, an empty block or an unsafe address is dropped, at most 60 kept.
        postal_address (str | Unset):
        subject_b (str | Unset): A/B test: the second subject line. Blank = no test.
        ab_test_pct (int | Unset): A/B test: the share of the audience (%) split between A and B; the rest gets the
            winner. 0 = no test. Clamped to 0-50.
        ab_wait_minutes (int | Unset): A/B test: minutes from the start before the winner is chosen. Clamped to 30-2880.
        ab_metric (EmailMarketingCampaignWriteAbMetric | Unset): A/B test: what the winner is measured on (unique opens
            or unique clicks per sent).
        send_time_mode (EmailMarketingCampaignWriteSendTimeMode | Unset): `optimised` holds each recipient until their
            own best hour (from past opens and clicks, Apple proxy opens discounted), within 24 hours of the start.
        source_locale (str | Unset): The language the campaign is written in (one of the 58 platform languages; anything
            else keeps the old one). Default en.
        zerobounce_mode (EmailMarketingCampaignWriteZerobounceMode | Unset): F41: check the list with the organisation's
            own ZeroBounce key before sending. `invalid` skips invalid, spamtrap, abuse and do_not_mail; `risky` also skips
            catch-all and unknown. Needs a connected key (`/v1/email-marketing/zerobounce`). Default off.
    """

    name: str | Unset = UNSET
    list_id: None | Unset | UUID = UNSET
    segment_id: None | Unset | UUID = UNSET
    sender_id: None | Unset | UUID = UNSET
    from_name: str | Unset = UNSET
    reply_to: str | Unset = UNSET
    subject: str | Unset = UNSET
    preheader: str | Unset = UNSET
    html: str | Unset = UNSET
    text: str | Unset = UNSET
    template: EmailMarketingCampaignWriteTemplate | Unset = UNSET
    blocks: list[EmailMarketingCampaignBlock] | None | Unset = UNSET
    postal_address: str | Unset = UNSET
    subject_b: str | Unset = UNSET
    ab_test_pct: int | Unset = UNSET
    ab_wait_minutes: int | Unset = UNSET
    ab_metric: EmailMarketingCampaignWriteAbMetric | Unset = UNSET
    send_time_mode: EmailMarketingCampaignWriteSendTimeMode | Unset = UNSET
    source_locale: str | Unset = UNSET
    zerobounce_mode: EmailMarketingCampaignWriteZerobounceMode | Unset = UNSET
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

        segment_id: None | str | Unset
        if isinstance(self.segment_id, Unset):
            segment_id = UNSET
        elif isinstance(self.segment_id, UUID):
            segment_id = str(self.segment_id)
        else:
            segment_id = self.segment_id

        sender_id: None | str | Unset
        if isinstance(self.sender_id, Unset):
            sender_id = UNSET
        elif isinstance(self.sender_id, UUID):
            sender_id = str(self.sender_id)
        else:
            sender_id = self.sender_id

        from_name = self.from_name

        reply_to = self.reply_to

        subject = self.subject

        preheader = self.preheader

        html = self.html

        text = self.text

        template: str | Unset = UNSET
        if not isinstance(self.template, Unset):
            template = self.template.value

        blocks: list[dict[str, Any]] | None | Unset
        if isinstance(self.blocks, Unset):
            blocks = UNSET
        elif isinstance(self.blocks, list):
            blocks = []
            for blocks_type_0_item_data in self.blocks:
                blocks_type_0_item = blocks_type_0_item_data.to_dict()
                blocks.append(blocks_type_0_item)

        else:
            blocks = self.blocks

        postal_address = self.postal_address

        subject_b = self.subject_b

        ab_test_pct = self.ab_test_pct

        ab_wait_minutes = self.ab_wait_minutes

        ab_metric: str | Unset = UNSET
        if not isinstance(self.ab_metric, Unset):
            ab_metric = self.ab_metric.value

        send_time_mode: str | Unset = UNSET
        if not isinstance(self.send_time_mode, Unset):
            send_time_mode = self.send_time_mode.value

        source_locale = self.source_locale

        zerobounce_mode: str | Unset = UNSET
        if not isinstance(self.zerobounce_mode, Unset):
            zerobounce_mode = self.zerobounce_mode.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if name is not UNSET:
            field_dict["name"] = name
        if list_id is not UNSET:
            field_dict["list_id"] = list_id
        if segment_id is not UNSET:
            field_dict["segment_id"] = segment_id
        if sender_id is not UNSET:
            field_dict["sender_id"] = sender_id
        if from_name is not UNSET:
            field_dict["from_name"] = from_name
        if reply_to is not UNSET:
            field_dict["reply_to"] = reply_to
        if subject is not UNSET:
            field_dict["subject"] = subject
        if preheader is not UNSET:
            field_dict["preheader"] = preheader
        if html is not UNSET:
            field_dict["html"] = html
        if text is not UNSET:
            field_dict["text"] = text
        if template is not UNSET:
            field_dict["template"] = template
        if blocks is not UNSET:
            field_dict["blocks"] = blocks
        if postal_address is not UNSET:
            field_dict["postal_address"] = postal_address
        if subject_b is not UNSET:
            field_dict["subject_b"] = subject_b
        if ab_test_pct is not UNSET:
            field_dict["ab_test_pct"] = ab_test_pct
        if ab_wait_minutes is not UNSET:
            field_dict["ab_wait_minutes"] = ab_wait_minutes
        if ab_metric is not UNSET:
            field_dict["ab_metric"] = ab_metric
        if send_time_mode is not UNSET:
            field_dict["send_time_mode"] = send_time_mode
        if source_locale is not UNSET:
            field_dict["source_locale"] = source_locale
        if zerobounce_mode is not UNSET:
            field_dict["zerobounce_mode"] = zerobounce_mode

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.email_marketing_campaign_block import EmailMarketingCampaignBlock  # noqa: PLC0415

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

        def _parse_segment_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                segment_id_type_0 = UUID(data)

                return segment_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        segment_id = _parse_segment_id(d.pop("segment_id", UNSET))

        def _parse_sender_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                sender_id_type_0 = UUID(data)

                return sender_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        sender_id = _parse_sender_id(d.pop("sender_id", UNSET))

        from_name = d.pop("from_name", UNSET)

        reply_to = d.pop("reply_to", UNSET)

        subject = d.pop("subject", UNSET)

        preheader = d.pop("preheader", UNSET)

        html = d.pop("html", UNSET)

        text = d.pop("text", UNSET)

        _template = d.pop("template", UNSET)
        template: EmailMarketingCampaignWriteTemplate | Unset
        if isinstance(_template, Unset):
            template = UNSET
        else:
            template = EmailMarketingCampaignWriteTemplate(_template)

        def _parse_blocks(data: object) -> list[EmailMarketingCampaignBlock] | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, list):
                    raise TypeError()
                blocks_type_0 = []
                _blocks_type_0 = data
                for blocks_type_0_item_data in _blocks_type_0:
                    blocks_type_0_item = EmailMarketingCampaignBlock.from_dict(blocks_type_0_item_data)

                    blocks_type_0.append(blocks_type_0_item)

                return blocks_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(list[EmailMarketingCampaignBlock] | None | Unset, data)

        blocks = _parse_blocks(d.pop("blocks", UNSET))

        postal_address = d.pop("postal_address", UNSET)

        subject_b = d.pop("subject_b", UNSET)

        ab_test_pct = d.pop("ab_test_pct", UNSET)

        ab_wait_minutes = d.pop("ab_wait_minutes", UNSET)

        _ab_metric = d.pop("ab_metric", UNSET)
        ab_metric: EmailMarketingCampaignWriteAbMetric | Unset
        if isinstance(_ab_metric, Unset):
            ab_metric = UNSET
        else:
            ab_metric = EmailMarketingCampaignWriteAbMetric(_ab_metric)

        _send_time_mode = d.pop("send_time_mode", UNSET)
        send_time_mode: EmailMarketingCampaignWriteSendTimeMode | Unset
        if isinstance(_send_time_mode, Unset):
            send_time_mode = UNSET
        else:
            send_time_mode = EmailMarketingCampaignWriteSendTimeMode(_send_time_mode)

        source_locale = d.pop("source_locale", UNSET)

        _zerobounce_mode = d.pop("zerobounce_mode", UNSET)
        zerobounce_mode: EmailMarketingCampaignWriteZerobounceMode | Unset
        if isinstance(_zerobounce_mode, Unset):
            zerobounce_mode = UNSET
        else:
            zerobounce_mode = EmailMarketingCampaignWriteZerobounceMode(_zerobounce_mode)

        email_marketing_campaign_write = cls(
            name=name,
            list_id=list_id,
            segment_id=segment_id,
            sender_id=sender_id,
            from_name=from_name,
            reply_to=reply_to,
            subject=subject,
            preheader=preheader,
            html=html,
            text=text,
            template=template,
            blocks=blocks,
            postal_address=postal_address,
            subject_b=subject_b,
            ab_test_pct=ab_test_pct,
            ab_wait_minutes=ab_wait_minutes,
            ab_metric=ab_metric,
            send_time_mode=send_time_mode,
            source_locale=source_locale,
            zerobounce_mode=zerobounce_mode,
        )

        email_marketing_campaign_write.additional_properties = d
        return email_marketing_campaign_write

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
