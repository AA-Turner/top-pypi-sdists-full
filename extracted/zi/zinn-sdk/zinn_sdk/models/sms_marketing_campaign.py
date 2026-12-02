from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.sms_marketing_campaign_channel import SmsMarketingCampaignChannel
from ..models.sms_marketing_campaign_refusal_code import SmsMarketingCampaignRefusalCode
from ..models.sms_marketing_campaign_status import SmsMarketingCampaignStatus

T = TypeVar("T", bound="SmsMarketingCampaign")


@_attrs_define
class SmsMarketingCampaign:
    """
    Attributes:
        id (UUID):
        name (str):
        channel (SmsMarketingCampaignChannel):
        list_id (None | UUID):
        text (str):
        template (None | str):
        template_language (None | str):
        template_params (list[str]):
        status (SmsMarketingCampaignStatus):
        refusal_code (SmsMarketingCampaignRefusalCode):
        refusal_message (None | str):
        customer_can_resume (bool): Paused for something the customer fixes (credit, their own sender, or Meta not
            accepting their WhatsApp account's messages); `send` resumes it once fixed.
        recipients_total (int):
        started_at (datetime.datetime | None):
        finished_at (datetime.datetime | None):
        created_at (datetime.datetime):
        updated_at (datetime.datetime):
    """

    id: UUID
    name: str
    channel: SmsMarketingCampaignChannel
    list_id: None | UUID
    text: str
    template: None | str
    template_language: None | str
    template_params: list[str]
    status: SmsMarketingCampaignStatus
    refusal_code: SmsMarketingCampaignRefusalCode
    refusal_message: None | str
    customer_can_resume: bool
    recipients_total: int
    started_at: datetime.datetime | None
    finished_at: datetime.datetime | None
    created_at: datetime.datetime
    updated_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        name = self.name

        channel = self.channel.value

        list_id: None | str
        if isinstance(self.list_id, UUID):
            list_id = str(self.list_id)
        else:
            list_id = self.list_id

        text = self.text

        template: None | str
        template = self.template

        template_language: None | str
        template_language = self.template_language

        template_params = self.template_params

        status = self.status.value

        refusal_code = self.refusal_code.value

        refusal_message: None | str
        refusal_message = self.refusal_message

        customer_can_resume = self.customer_can_resume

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

        created_at = self.created_at.isoformat()

        updated_at = self.updated_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "channel": channel,
                "list_id": list_id,
                "text": text,
                "template": template,
                "template_language": template_language,
                "template_params": template_params,
                "status": status,
                "refusal_code": refusal_code,
                "refusal_message": refusal_message,
                "customer_can_resume": customer_can_resume,
                "recipients_total": recipients_total,
                "started_at": started_at,
                "finished_at": finished_at,
                "created_at": created_at,
                "updated_at": updated_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        name = d.pop("name")

        channel = SmsMarketingCampaignChannel(d.pop("channel"))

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

        text = d.pop("text")

        def _parse_template(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        template = _parse_template(d.pop("template"))

        def _parse_template_language(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        template_language = _parse_template_language(d.pop("template_language"))

        template_params = cast(list[str], d.pop("template_params"))

        status = SmsMarketingCampaignStatus(d.pop("status"))

        refusal_code = SmsMarketingCampaignRefusalCode(d.pop("refusal_code"))

        def _parse_refusal_message(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        refusal_message = _parse_refusal_message(d.pop("refusal_message"))

        customer_can_resume = d.pop("customer_can_resume")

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

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        sms_marketing_campaign = cls(
            id=id,
            name=name,
            channel=channel,
            list_id=list_id,
            text=text,
            template=template,
            template_language=template_language,
            template_params=template_params,
            status=status,
            refusal_code=refusal_code,
            refusal_message=refusal_message,
            customer_can_resume=customer_can_resume,
            recipients_total=recipients_total,
            started_at=started_at,
            finished_at=finished_at,
            created_at=created_at,
            updated_at=updated_at,
        )

        sms_marketing_campaign.additional_properties = d
        return sms_marketing_campaign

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
