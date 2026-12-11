from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.post_lead_store_share_outbound_reply_response_200_status import (
    PostLeadStoreShareOutboundReplyResponse200Status,
)

T = TypeVar("T", bound="PostLeadStoreShareOutboundReplyResponse200")


@_attrs_define
class PostLeadStoreShareOutboundReplyResponse200:
    """
    Attributes:
        request_id (str):
        status (PostLeadStoreShareOutboundReplyResponse200Status):
    """

    request_id: str
    status: PostLeadStoreShareOutboundReplyResponse200Status
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        request_id = self.request_id

        status = self.status.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "request_id": request_id,
                "status": status,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        request_id = d.pop("request_id")

        status = PostLeadStoreShareOutboundReplyResponse200Status(d.pop("status"))

        post_lead_store_share_outbound_reply_response_200 = cls(
            request_id=request_id,
            status=status,
        )

        post_lead_store_share_outbound_reply_response_200.additional_properties = d
        return post_lead_store_share_outbound_reply_response_200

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
