from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_campaign_ab_metric import EmailMarketingCampaignAbMetric
from ..models.email_marketing_campaign_ab_winner import EmailMarketingCampaignAbWinner
from ..models.email_marketing_campaign_refusal_code import EmailMarketingCampaignRefusalCode
from ..models.email_marketing_campaign_send_time_mode import EmailMarketingCampaignSendTimeMode
from ..models.email_marketing_campaign_status import EmailMarketingCampaignStatus
from ..models.email_marketing_campaign_template import EmailMarketingCampaignTemplate
from ..models.email_marketing_campaign_zerobounce_mode import EmailMarketingCampaignZerobounceMode
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.email_marketing_campaign_block import EmailMarketingCampaignBlock


T = TypeVar("T", bound="EmailMarketingCampaign")


@_attrs_define
class EmailMarketingCampaign:
    """
    Attributes:
        id (UUID):
        name (str):
        list_id (None | UUID):
        sender_id (None | UUID):
        from_name (str):
        reply_to (str):
        subject (str):
        preheader (str):
        html (str):
        text (str):
        template (EmailMarketingCampaignTemplate):
        postal_address (str):
        subject_b (str):
        ab_test_pct (int):
        ab_wait_minutes (int):
        ab_metric (EmailMarketingCampaignAbMetric):
        ab_winner (EmailMarketingCampaignAbWinner):
        ab_decided_at (datetime.datetime | None):
        send_time_mode (EmailMarketingCampaignSendTimeMode):
        source_locale (str):
        zerobounce_mode (EmailMarketingCampaignZerobounceMode):
        status (EmailMarketingCampaignStatus):
        refusal_code (EmailMarketingCampaignRefusalCode):
        refusal_message (None | str):
        resumable (bool): True while the campaign is paused for a reason the customer can clear: `POST …/send` carries
            on with the people not reached yet, and nobody is mailed twice.
        recipients_total (int):
        started_at (datetime.datetime | None):
        finished_at (datetime.datetime | None):
        archived_at (datetime.datetime | None): When the campaign was archived (hidden from the list, kept in full);
            null = in the list.
        created_at (datetime.datetime):
        updated_at (datetime.datetime):
        segment_id (None | Unset | UUID): Narrows the list to the contacts matching this segment. Null = the whole list;
            an id that is not one of your segments is a 404, never the whole list.
        blocks (list[EmailMarketingCampaignBlock] | None | Unset): F32 block designer layout (cleaned); null when the
            campaign was never designed in blocks.
        scheduled_at (datetime.datetime | None | Unset): When a scheduled campaign starts sending (UTC); null unless
            status is scheduled.
        scheduled_tz (None | str | Unset): The IANA time zone the schedule was picked in (shown back to the customer).
        sent (int | Unset): List rows only: recipients the campaign was sent to (sent + bounced), the denominator of the
            two rates. Same maths as the campaign's report.
        refused (int | Unset): List rows only: messages the mail service clearly refused; not sent.
        unconfirmed (int | Unset): List rows only: messages without an answer; they may have arrived and are never sent
            again.
        open_rate_bps (int | Unset): List rows only. Distinct openers per sent, in basis points.
        click_rate_bps (int | Unset): List rows only. Distinct clickers per sent, in basis points.
    """

    id: UUID
    name: str
    list_id: None | UUID
    sender_id: None | UUID
    from_name: str
    reply_to: str
    subject: str
    preheader: str
    html: str
    text: str
    template: EmailMarketingCampaignTemplate
    postal_address: str
    subject_b: str
    ab_test_pct: int
    ab_wait_minutes: int
    ab_metric: EmailMarketingCampaignAbMetric
    ab_winner: EmailMarketingCampaignAbWinner
    ab_decided_at: datetime.datetime | None
    send_time_mode: EmailMarketingCampaignSendTimeMode
    source_locale: str
    zerobounce_mode: EmailMarketingCampaignZerobounceMode
    status: EmailMarketingCampaignStatus
    refusal_code: EmailMarketingCampaignRefusalCode
    refusal_message: None | str
    resumable: bool
    recipients_total: int
    started_at: datetime.datetime | None
    finished_at: datetime.datetime | None
    archived_at: datetime.datetime | None
    created_at: datetime.datetime
    updated_at: datetime.datetime
    segment_id: None | Unset | UUID = UNSET
    blocks: list[EmailMarketingCampaignBlock] | None | Unset = UNSET
    scheduled_at: datetime.datetime | None | Unset = UNSET
    scheduled_tz: None | str | Unset = UNSET
    sent: int | Unset = UNSET
    refused: int | Unset = UNSET
    unconfirmed: int | Unset = UNSET
    open_rate_bps: int | Unset = UNSET
    click_rate_bps: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        name = self.name

        list_id: None | str
        if isinstance(self.list_id, UUID):
            list_id = str(self.list_id)
        else:
            list_id = self.list_id

        sender_id: None | str
        if isinstance(self.sender_id, UUID):
            sender_id = str(self.sender_id)
        else:
            sender_id = self.sender_id

        from_name = self.from_name

        reply_to = self.reply_to

        subject = self.subject

        preheader = self.preheader

        html = self.html

        text = self.text

        template = self.template.value

        postal_address = self.postal_address

        subject_b = self.subject_b

        ab_test_pct = self.ab_test_pct

        ab_wait_minutes = self.ab_wait_minutes

        ab_metric = self.ab_metric.value

        ab_winner = self.ab_winner.value

        ab_decided_at: None | str
        if isinstance(self.ab_decided_at, datetime.datetime):
            ab_decided_at = self.ab_decided_at.isoformat()
        else:
            ab_decided_at = self.ab_decided_at

        send_time_mode = self.send_time_mode.value

        source_locale = self.source_locale

        zerobounce_mode = self.zerobounce_mode.value

        status = self.status.value

        refusal_code = self.refusal_code.value

        refusal_message: None | str
        refusal_message = self.refusal_message

        resumable = self.resumable

        recipients_total = self.recipients_total

        started_at: None | str
        if isinstance(self.started_at, datetime.datetime):
            started_at = self.started_at.isoformat()
        else:
            started_at = self.started_at

        finished_at: None | str
        if isinstance(self.finished_at, datetime.datetime):
            finished_at = self.finished_at.isoformat()
        else:
            finished_at = self.finished_at

        archived_at: None | str
        if isinstance(self.archived_at, datetime.datetime):
            archived_at = self.archived_at.isoformat()
        else:
            archived_at = self.archived_at

        created_at = self.created_at.isoformat()

        updated_at = self.updated_at.isoformat()

        segment_id: None | str | Unset
        if isinstance(self.segment_id, Unset):
            segment_id = UNSET
        elif isinstance(self.segment_id, UUID):
            segment_id = str(self.segment_id)
        else:
            segment_id = self.segment_id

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

        scheduled_at: None | str | Unset
        if isinstance(self.scheduled_at, Unset):
            scheduled_at = UNSET
        elif isinstance(self.scheduled_at, datetime.datetime):
            scheduled_at = self.scheduled_at.isoformat()
        else:
            scheduled_at = self.scheduled_at

        scheduled_tz: None | str | Unset
        if isinstance(self.scheduled_tz, Unset):
            scheduled_tz = UNSET
        else:
            scheduled_tz = self.scheduled_tz

        sent = self.sent

        refused = self.refused

        unconfirmed = self.unconfirmed

        open_rate_bps = self.open_rate_bps

        click_rate_bps = self.click_rate_bps

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "list_id": list_id,
                "sender_id": sender_id,
                "from_name": from_name,
                "reply_to": reply_to,
                "subject": subject,
                "preheader": preheader,
                "html": html,
                "text": text,
                "template": template,
                "postal_address": postal_address,
                "subject_b": subject_b,
                "ab_test_pct": ab_test_pct,
                "ab_wait_minutes": ab_wait_minutes,
                "ab_metric": ab_metric,
                "ab_winner": ab_winner,
                "ab_decided_at": ab_decided_at,
                "send_time_mode": send_time_mode,
                "source_locale": source_locale,
                "zerobounce_mode": zerobounce_mode,
                "status": status,
                "refusal_code": refusal_code,
                "refusal_message": refusal_message,
                "resumable": resumable,
                "recipients_total": recipients_total,
                "started_at": started_at,
                "finished_at": finished_at,
                "archived_at": archived_at,
                "created_at": created_at,
                "updated_at": updated_at,
            }
        )
        if segment_id is not UNSET:
            field_dict["segment_id"] = segment_id
        if blocks is not UNSET:
            field_dict["blocks"] = blocks
        if scheduled_at is not UNSET:
            field_dict["scheduled_at"] = scheduled_at
        if scheduled_tz is not UNSET:
            field_dict["scheduled_tz"] = scheduled_tz
        if sent is not UNSET:
            field_dict["sent"] = sent
        if refused is not UNSET:
            field_dict["refused"] = refused
        if unconfirmed is not UNSET:
            field_dict["unconfirmed"] = unconfirmed
        if open_rate_bps is not UNSET:
            field_dict["open_rate_bps"] = open_rate_bps
        if click_rate_bps is not UNSET:
            field_dict["click_rate_bps"] = click_rate_bps

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.email_marketing_campaign_block import EmailMarketingCampaignBlock  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        name = d.pop("name")

        def _parse_list_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                list_id_type_0 = UUID(data)

                return list_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        list_id = _parse_list_id(d.pop("list_id"))

        def _parse_sender_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                sender_id_type_0 = UUID(data)

                return sender_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        sender_id = _parse_sender_id(d.pop("sender_id"))

        from_name = d.pop("from_name")

        reply_to = d.pop("reply_to")

        subject = d.pop("subject")

        preheader = d.pop("preheader")

        html = d.pop("html")

        text = d.pop("text")

        template = EmailMarketingCampaignTemplate(d.pop("template"))

        postal_address = d.pop("postal_address")

        subject_b = d.pop("subject_b")

        ab_test_pct = d.pop("ab_test_pct")

        ab_wait_minutes = d.pop("ab_wait_minutes")

        ab_metric = EmailMarketingCampaignAbMetric(d.pop("ab_metric"))

        ab_winner = EmailMarketingCampaignAbWinner(d.pop("ab_winner"))

        def _parse_ab_decided_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ab_decided_at_type_0 = datetime.datetime.fromisoformat(data)

                return ab_decided_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        ab_decided_at = _parse_ab_decided_at(d.pop("ab_decided_at"))

        send_time_mode = EmailMarketingCampaignSendTimeMode(d.pop("send_time_mode"))

        source_locale = d.pop("source_locale")

        zerobounce_mode = EmailMarketingCampaignZerobounceMode(d.pop("zerobounce_mode"))

        status = EmailMarketingCampaignStatus(d.pop("status"))

        refusal_code = EmailMarketingCampaignRefusalCode(d.pop("refusal_code"))

        def _parse_refusal_message(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        refusal_message = _parse_refusal_message(d.pop("refusal_message"))

        resumable = d.pop("resumable")

        recipients_total = d.pop("recipients_total")

        def _parse_started_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                started_at_type_0 = datetime.datetime.fromisoformat(data)

                return started_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        started_at = _parse_started_at(d.pop("started_at"))

        def _parse_finished_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                finished_at_type_0 = datetime.datetime.fromisoformat(data)

                return finished_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        finished_at = _parse_finished_at(d.pop("finished_at"))

        def _parse_archived_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                archived_at_type_0 = datetime.datetime.fromisoformat(data)

                return archived_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        archived_at = _parse_archived_at(d.pop("archived_at"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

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

        def _parse_scheduled_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                scheduled_at_type_0 = datetime.datetime.fromisoformat(data)

                return scheduled_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        scheduled_at = _parse_scheduled_at(d.pop("scheduled_at", UNSET))

        def _parse_scheduled_tz(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        scheduled_tz = _parse_scheduled_tz(d.pop("scheduled_tz", UNSET))

        sent = d.pop("sent", UNSET)

        refused = d.pop("refused", UNSET)

        unconfirmed = d.pop("unconfirmed", UNSET)

        open_rate_bps = d.pop("open_rate_bps", UNSET)

        click_rate_bps = d.pop("click_rate_bps", UNSET)

        email_marketing_campaign = cls(
            id=id,
            name=name,
            list_id=list_id,
            sender_id=sender_id,
            from_name=from_name,
            reply_to=reply_to,
            subject=subject,
            preheader=preheader,
            html=html,
            text=text,
            template=template,
            postal_address=postal_address,
            subject_b=subject_b,
            ab_test_pct=ab_test_pct,
            ab_wait_minutes=ab_wait_minutes,
            ab_metric=ab_metric,
            ab_winner=ab_winner,
            ab_decided_at=ab_decided_at,
            send_time_mode=send_time_mode,
            source_locale=source_locale,
            zerobounce_mode=zerobounce_mode,
            status=status,
            refusal_code=refusal_code,
            refusal_message=refusal_message,
            resumable=resumable,
            recipients_total=recipients_total,
            started_at=started_at,
            finished_at=finished_at,
            archived_at=archived_at,
            created_at=created_at,
            updated_at=updated_at,
            segment_id=segment_id,
            blocks=blocks,
            scheduled_at=scheduled_at,
            scheduled_tz=scheduled_tz,
            sent=sent,
            refused=refused,
            unconfirmed=unconfirmed,
            open_rate_bps=open_rate_bps,
            click_rate_bps=click_rate_bps,
        )

        email_marketing_campaign.additional_properties = d
        return email_marketing_campaign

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
