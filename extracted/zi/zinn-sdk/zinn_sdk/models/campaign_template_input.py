from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

from ..models.campaign_template_input_channels_item import CampaignTemplateInputChannelsItem
from ..models.campaign_template_input_purpose import CampaignTemplateInputPurpose
from ..types import UNSET, Unset

T = TypeVar("T", bound="CampaignTemplateInput")


@_attrs_define
class CampaignTemplateInput:
    """⛔ `body` is PLAIN TEXT, not HTML. The HTML body is derived by escaping it wholesale, which is what makes a customer-
    controlled merge value structurally unable to inject markup. An unknown magic tag is refused here rather than at
    send time.

        Attributes:
            name (str):
            subject (str):
            body (str):
            fallbacks (bool | Unset): Preview only. Render with NO merge values, so every tag falls back and the author
                reads what a customer we know nothing about reads. It exists because a normal preview substitutes example values
                and therefore cannot show a wording collision between the copy and a fallback ("your {{plan.name}} plan" becomes
                "your your plan plan"), and the customers it breaks for are the least engaged and least likely to report it.
            purpose (CampaignTemplateInputPurpose | Unset):
            channels (list[CampaignTemplateInputChannelsItem] | Unset):
            org_id (UUID | Unset):
    """

    name: str
    subject: str
    body: str
    fallbacks: bool | Unset = UNSET
    purpose: CampaignTemplateInputPurpose | Unset = UNSET
    channels: list[CampaignTemplateInputChannelsItem] | Unset = UNSET
    org_id: UUID | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        subject = self.subject

        body = self.body

        fallbacks = self.fallbacks

        purpose: str | Unset = UNSET
        if not isinstance(self.purpose, Unset):
            purpose = self.purpose.value

        channels: list[str] | Unset = UNSET
        if not isinstance(self.channels, Unset):
            channels = []
            for channels_item_data in self.channels:
                channels_item = channels_item_data.value
                channels.append(channels_item)

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "name": name,
                "subject": subject,
                "body": body,
            }
        )
        if fallbacks is not UNSET:
            field_dict["fallbacks"] = fallbacks
        if purpose is not UNSET:
            field_dict["purpose"] = purpose
        if channels is not UNSET:
            field_dict["channels"] = channels
        if org_id is not UNSET:
            field_dict["org_id"] = org_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        subject = d.pop("subject")

        body = d.pop("body")

        fallbacks = d.pop("fallbacks", UNSET)

        _purpose = d.pop("purpose", UNSET)
        purpose: CampaignTemplateInputPurpose | Unset
        if isinstance(_purpose, Unset):
            purpose = UNSET
        else:
            purpose = CampaignTemplateInputPurpose(_purpose)

        _channels = d.pop("channels", UNSET)
        channels: list[CampaignTemplateInputChannelsItem] | Unset = UNSET
        if _channels is not UNSET:
            channels = []
            for channels_item_data in _channels:
                channels_item = CampaignTemplateInputChannelsItem(channels_item_data)

                channels.append(channels_item)

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        campaign_template_input = cls(
            name=name,
            subject=subject,
            body=body,
            fallbacks=fallbacks,
            purpose=purpose,
            channels=channels,
            org_id=org_id,
        )

        return campaign_template_input
