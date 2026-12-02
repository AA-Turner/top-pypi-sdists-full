from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="CampaignTag")


@_attrs_define
class CampaignTag:
    """One magic tag an author may type. ⛔ `fallback` is the load-bearing field: an e-mail beginning "Hi ," is the single
    thing this feature is judged on, so every tag that sits where a sentence needs a word renders its fallback rather
    than a blank.

        Attributes:
            tag (str):  Example: customer.name.
            label_key (str): An i18n message key for the palette label.
            fallback (str):  Example: there.
            example (str):  Example: Neil Lock.
    """

    tag: str
    label_key: str
    fallback: str
    example: str

    def to_dict(self) -> dict[str, Any]:
        tag = self.tag

        label_key = self.label_key

        fallback = self.fallback

        example = self.example

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "tag": tag,
                "label_key": label_key,
                "fallback": fallback,
                "example": example,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        tag = d.pop("tag")

        label_key = d.pop("label_key")

        fallback = d.pop("fallback")

        example = d.pop("example")

        campaign_tag = cls(
            tag=tag,
            label_key=label_key,
            fallback=fallback,
            example=example,
        )

        return campaign_tag
