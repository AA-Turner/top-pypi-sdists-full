from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.post_lead_store_share_outbound_hold_response_200_action import (
    PostLeadStoreShareOutboundHoldResponse200Action,
)

T = TypeVar("T", bound="PostLeadStoreShareOutboundHoldResponse200")


@_attrs_define
class PostLeadStoreShareOutboundHoldResponse200:
    """
    Attributes:
        action (PostLeadStoreShareOutboundHoldResponse200Action):
        changed (int):
        unchanged (int):
        not_found (int):
        not_queued (int):
    """

    action: PostLeadStoreShareOutboundHoldResponse200Action
    changed: int
    unchanged: int
    not_found: int
    not_queued: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        action = self.action.value

        changed = self.changed

        unchanged = self.unchanged

        not_found = self.not_found

        not_queued = self.not_queued

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "action": action,
                "changed": changed,
                "unchanged": unchanged,
                "not_found": not_found,
                "not_queued": not_queued,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        action = PostLeadStoreShareOutboundHoldResponse200Action(d.pop("action"))

        changed = d.pop("changed")

        unchanged = d.pop("unchanged")

        not_found = d.pop("not_found")

        not_queued = d.pop("not_queued")

        post_lead_store_share_outbound_hold_response_200 = cls(
            action=action,
            changed=changed,
            unchanged=unchanged,
            not_found=not_found,
            not_queued=not_queued,
        )

        post_lead_store_share_outbound_hold_response_200.additional_properties = d
        return post_lead_store_share_outbound_hold_response_200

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
