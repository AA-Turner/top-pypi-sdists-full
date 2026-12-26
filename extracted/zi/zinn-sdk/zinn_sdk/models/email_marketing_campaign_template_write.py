from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.email_marketing_campaign_block import EmailMarketingCampaignBlock


T = TypeVar("T", bound="EmailMarketingCampaignTemplateWrite")


@_attrs_define
class EmailMarketingCampaignTemplateWrite:
    """
    Attributes:
        name (str):
        blocks (list[EmailMarketingCampaignBlock]):
        subject (str | Unset):
        preheader (str | Unset):
    """

    name: str
    blocks: list[EmailMarketingCampaignBlock]
    subject: str | Unset = UNSET
    preheader: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        blocks = []
        for blocks_item_data in self.blocks:
            blocks_item = blocks_item_data.to_dict()
            blocks.append(blocks_item)

        subject = self.subject

        preheader = self.preheader

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "blocks": blocks,
            }
        )
        if subject is not UNSET:
            field_dict["subject"] = subject
        if preheader is not UNSET:
            field_dict["preheader"] = preheader

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.email_marketing_campaign_block import EmailMarketingCampaignBlock  # noqa: PLC0415

        d = dict(src_dict)
        name = d.pop("name")

        blocks = []
        _blocks = d.pop("blocks")
        for blocks_item_data in _blocks:
            blocks_item = EmailMarketingCampaignBlock.from_dict(blocks_item_data)

            blocks.append(blocks_item)

        subject = d.pop("subject", UNSET)

        preheader = d.pop("preheader", UNSET)

        email_marketing_campaign_template_write = cls(
            name=name,
            blocks=blocks,
            subject=subject,
            preheader=preheader,
        )

        email_marketing_campaign_template_write.additional_properties = d
        return email_marketing_campaign_template_write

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
