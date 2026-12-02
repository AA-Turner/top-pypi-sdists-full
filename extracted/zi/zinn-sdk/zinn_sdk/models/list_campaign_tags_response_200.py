from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.campaign_tag import CampaignTag


T = TypeVar("T", bound="ListCampaignTagsResponse200")


@_attrs_define
class ListCampaignTagsResponse200:
    """
    Attributes:
        tags (list[CampaignTag]):
    """

    tags: list[CampaignTag]

    def to_dict(self) -> dict[str, Any]:
        tags = []
        for tags_item_data in self.tags:
            tags_item = tags_item_data.to_dict()
            tags.append(tags_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "tags": tags,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.campaign_tag import CampaignTag  # noqa: PLC0415

        d = dict(src_dict)
        tags = []
        _tags = d.pop("tags")
        for tags_item_data in _tags:
            tags_item = CampaignTag.from_dict(tags_item_data)

            tags.append(tags_item)

        list_campaign_tags_response_200 = cls(
            tags=tags,
        )

        return list_campaign_tags_response_200
