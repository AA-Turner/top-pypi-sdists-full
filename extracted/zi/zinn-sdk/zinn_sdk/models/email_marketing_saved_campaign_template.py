from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.email_marketing_campaign_block import EmailMarketingCampaignBlock


T = TypeVar("T", bound="EmailMarketingSavedCampaignTemplate")


@_attrs_define
class EmailMarketingSavedCampaignTemplate:
    """One of the organisation's saved templates.

    Attributes:
        id (UUID):
        name (str):
        subject (str):
        preheader (str):
        blocks (list[EmailMarketingCampaignBlock]):
        html (str): The layout compiled at save time (the card preview).
        created_at (datetime.datetime):
    """

    id: UUID
    name: str
    subject: str
    preheader: str
    blocks: list[EmailMarketingCampaignBlock]
    html: str
    created_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        name = self.name

        subject = self.subject

        preheader = self.preheader

        blocks = []
        for blocks_item_data in self.blocks:
            blocks_item = blocks_item_data.to_dict()
            blocks.append(blocks_item)

        html = self.html

        created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "subject": subject,
                "preheader": preheader,
                "blocks": blocks,
                "html": html,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.email_marketing_campaign_block import EmailMarketingCampaignBlock  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        name = d.pop("name")

        subject = d.pop("subject")

        preheader = d.pop("preheader")

        blocks = []
        _blocks = d.pop("blocks")
        for blocks_item_data in _blocks:
            blocks_item = EmailMarketingCampaignBlock.from_dict(blocks_item_data)

            blocks.append(blocks_item)

        html = d.pop("html")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        email_marketing_saved_campaign_template = cls(
            id=id,
            name=name,
            subject=subject,
            preheader=preheader,
            blocks=blocks,
            html=html,
            created_at=created_at,
        )

        email_marketing_saved_campaign_template.additional_properties = d
        return email_marketing_saved_campaign_template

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
