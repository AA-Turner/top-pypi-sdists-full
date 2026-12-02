from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.list_store_campaign_opt_outs_response_200_sources_item_opt_outs_item import (
        ListStoreCampaignOptOutsResponse200SourcesItemOptOutsItem,
    )


T = TypeVar("T", bound="ListStoreCampaignOptOutsResponse200SourcesItem")


@_attrs_define
class ListStoreCampaignOptOutsResponse200SourcesItem:
    """
    Attributes:
        id (UUID):
        opt_outs (list[ListStoreCampaignOptOutsResponse200SourcesItemOptOutsItem]):
        next_ (None | str): Non-null when this source has more: call again with it.
        cursor (str): Keep it; pass it back to pull only what changed since.
    """

    id: UUID
    opt_outs: list[ListStoreCampaignOptOutsResponse200SourcesItemOptOutsItem]
    next_: None | str
    cursor: str

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        opt_outs = []
        for opt_outs_item_data in self.opt_outs:
            opt_outs_item = opt_outs_item_data.to_dict()
            opt_outs.append(opt_outs_item)

        next_: None | str
        next_ = self.next_

        cursor = self.cursor

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "opt_outs": opt_outs,
                "next": next_,
                "cursor": cursor,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.list_store_campaign_opt_outs_response_200_sources_item_opt_outs_item import (
            ListStoreCampaignOptOutsResponse200SourcesItemOptOutsItem,  # noqa: PLC0415
        )

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        opt_outs = []
        _opt_outs = d.pop("opt_outs")
        for opt_outs_item_data in _opt_outs:
            opt_outs_item = ListStoreCampaignOptOutsResponse200SourcesItemOptOutsItem.from_dict(opt_outs_item_data)

            opt_outs.append(opt_outs_item)

        def _parse_next_(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        next_ = _parse_next_(d.pop("next"))

        cursor = d.pop("cursor")

        list_store_campaign_opt_outs_response_200_sources_item = cls(
            id=id,
            opt_outs=opt_outs,
            next_=next_,
            cursor=cursor,
        )

        return list_store_campaign_opt_outs_response_200_sources_item
