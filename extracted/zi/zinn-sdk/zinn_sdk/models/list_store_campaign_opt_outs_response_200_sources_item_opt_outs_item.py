from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.list_store_campaign_opt_outs_response_200_sources_item_opt_outs_item_reason import (
    ListStoreCampaignOptOutsResponse200SourcesItemOptOutsItemReason,
)

T = TypeVar("T", bound="ListStoreCampaignOptOutsResponse200SourcesItemOptOutsItem")


@_attrs_define
class ListStoreCampaignOptOutsResponse200SourcesItemOptOutsItem:
    """
    Attributes:
        email (str):
        reason (ListStoreCampaignOptOutsResponse200SourcesItemOptOutsItemReason):
    """

    email: str
    reason: ListStoreCampaignOptOutsResponse200SourcesItemOptOutsItemReason

    def to_dict(self) -> dict[str, Any]:
        email = self.email

        reason = self.reason.value

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "email": email,
                "reason": reason,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        email = d.pop("email")

        reason = ListStoreCampaignOptOutsResponse200SourcesItemOptOutsItemReason(d.pop("reason"))

        list_store_campaign_opt_outs_response_200_sources_item_opt_outs_item = cls(
            email=email,
            reason=reason,
        )

        return list_store_campaign_opt_outs_response_200_sources_item_opt_outs_item
