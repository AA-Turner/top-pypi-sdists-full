from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_campaign_block_align import EmailMarketingCampaignBlockAlign
from ..models.email_marketing_campaign_block_level import EmailMarketingCampaignBlockLevel
from ..models.email_marketing_campaign_block_size import EmailMarketingCampaignBlockSize
from ..models.email_marketing_campaign_block_type import EmailMarketingCampaignBlockType
from ..types import UNSET, Unset

T = TypeVar("T", bound="EmailMarketingCampaignBlock")


@_attrs_define
class EmailMarketingCampaignBlock:
    """One F32 designer block. `heading` (text, level 1-3), `text` (text; a blank line starts a paragraph), `button`
    (label, url https or mailto, color #rrggbb or blank for the brand colour), `image` (src https, alt, url, width
    40-552), `divider`, `spacer` (size). `align` is `start` (follows the language direction) or `center`.

        Attributes:
            type_ (EmailMarketingCampaignBlockType):
            text (str | Unset):
            level (EmailMarketingCampaignBlockLevel | Unset):
            label (str | Unset):
            url (str | Unset):
            color (str | Unset):
            src (str | Unset):
            alt (str | Unset):
            width (int | Unset):
            size (EmailMarketingCampaignBlockSize | Unset):
            align (EmailMarketingCampaignBlockAlign | Unset):
    """

    type_: EmailMarketingCampaignBlockType
    text: str | Unset = UNSET
    level: EmailMarketingCampaignBlockLevel | Unset = UNSET
    label: str | Unset = UNSET
    url: str | Unset = UNSET
    color: str | Unset = UNSET
    src: str | Unset = UNSET
    alt: str | Unset = UNSET
    width: int | Unset = UNSET
    size: EmailMarketingCampaignBlockSize | Unset = UNSET
    align: EmailMarketingCampaignBlockAlign | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        type_ = self.type_.value

        text = self.text

        level: int | Unset = UNSET
        if not isinstance(self.level, Unset):
            level = self.level.value

        label = self.label

        url = self.url

        color = self.color

        src = self.src

        alt = self.alt

        width = self.width

        size: int | Unset = UNSET
        if not isinstance(self.size, Unset):
            size = self.size.value

        align: str | Unset = UNSET
        if not isinstance(self.align, Unset):
            align = self.align.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "type": type_,
            }
        )
        if text is not UNSET:
            field_dict["text"] = text
        if level is not UNSET:
            field_dict["level"] = level
        if label is not UNSET:
            field_dict["label"] = label
        if url is not UNSET:
            field_dict["url"] = url
        if color is not UNSET:
            field_dict["color"] = color
        if src is not UNSET:
            field_dict["src"] = src
        if alt is not UNSET:
            field_dict["alt"] = alt
        if width is not UNSET:
            field_dict["width"] = width
        if size is not UNSET:
            field_dict["size"] = size
        if align is not UNSET:
            field_dict["align"] = align

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        type_ = EmailMarketingCampaignBlockType(d.pop("type"))

        text = d.pop("text", UNSET)

        _level = d.pop("level", UNSET)
        level: EmailMarketingCampaignBlockLevel | Unset
        if isinstance(_level, Unset):
            level = UNSET
        else:
            level = EmailMarketingCampaignBlockLevel(_level)

        label = d.pop("label", UNSET)

        url = d.pop("url", UNSET)

        color = d.pop("color", UNSET)

        src = d.pop("src", UNSET)

        alt = d.pop("alt", UNSET)

        width = d.pop("width", UNSET)

        _size = d.pop("size", UNSET)
        size: EmailMarketingCampaignBlockSize | Unset
        if isinstance(_size, Unset):
            size = UNSET
        else:
            size = EmailMarketingCampaignBlockSize(_size)

        _align = d.pop("align", UNSET)
        align: EmailMarketingCampaignBlockAlign | Unset
        if isinstance(_align, Unset):
            align = UNSET
        else:
            align = EmailMarketingCampaignBlockAlign(_align)

        email_marketing_campaign_block = cls(
            type_=type_,
            text=text,
            level=level,
            label=label,
            url=url,
            color=color,
            src=src,
            alt=alt,
            width=width,
            size=size,
            align=align,
        )

        email_marketing_campaign_block.additional_properties = d
        return email_marketing_campaign_block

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
