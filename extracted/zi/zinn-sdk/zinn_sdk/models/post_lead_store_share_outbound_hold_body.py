from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.post_lead_store_share_outbound_hold_body_action import PostLeadStoreShareOutboundHoldBodyAction
from ..types import UNSET, Unset

T = TypeVar("T", bound="PostLeadStoreShareOutboundHoldBody")


@_attrs_define
class PostLeadStoreShareOutboundHoldBody:
    """
    Attributes:
        request_ids (list[str]):
        action (PostLeadStoreShareOutboundHoldBodyAction | Unset):  Default:
            PostLeadStoreShareOutboundHoldBodyAction.HOLD.
    """

    request_ids: list[str]
    action: PostLeadStoreShareOutboundHoldBodyAction | Unset = PostLeadStoreShareOutboundHoldBodyAction.HOLD
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        request_ids = self.request_ids

        action: str | Unset = UNSET
        if not isinstance(self.action, Unset):
            action = self.action.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "request_ids": request_ids,
            }
        )
        if action is not UNSET:
            field_dict["action"] = action

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        request_ids = cast(list[str], d.pop("request_ids"))

        _action = d.pop("action", UNSET)
        action: PostLeadStoreShareOutboundHoldBodyAction | Unset
        if isinstance(_action, Unset):
            action = UNSET
        else:
            action = PostLeadStoreShareOutboundHoldBodyAction(_action)

        post_lead_store_share_outbound_hold_body = cls(
            request_ids=request_ids,
            action=action,
        )

        post_lead_store_share_outbound_hold_body.additional_properties = d
        return post_lead_store_share_outbound_hold_body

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
