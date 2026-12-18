from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.call_social_inbound_hook_response_200_mode import CallSocialInboundHookResponse200Mode

T = TypeVar("T", bound="CallSocialInboundHookResponse200")


@_attrs_define
class CallSocialInboundHookResponse200:
    """
    Attributes:
        post_id (UUID):
        mode (CallSocialInboundHookResponse200Mode):
        channels (int): Always 0, no new post was made.
        duplicate (bool):
    """

    post_id: UUID
    mode: CallSocialInboundHookResponse200Mode
    channels: int
    duplicate: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        post_id = str(self.post_id)

        mode = self.mode.value

        channels = self.channels

        duplicate = self.duplicate

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "post_id": post_id,
                "mode": mode,
                "channels": channels,
                "duplicate": duplicate,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        post_id = UUID(d.pop("post_id"))

        mode = CallSocialInboundHookResponse200Mode(d.pop("mode"))

        channels = d.pop("channels")

        duplicate = d.pop("duplicate")

        call_social_inbound_hook_response_200 = cls(
            post_id=post_id,
            mode=mode,
            channels=channels,
            duplicate=duplicate,
        )

        call_social_inbound_hook_response_200.additional_properties = d
        return call_social_inbound_hook_response_200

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
