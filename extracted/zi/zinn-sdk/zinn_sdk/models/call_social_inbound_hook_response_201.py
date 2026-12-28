from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.call_social_inbound_hook_response_201_mode import CallSocialInboundHookResponse201Mode
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.social_person_required import SocialPersonRequired


T = TypeVar("T", bound="CallSocialInboundHookResponse201")


@_attrs_define
class CallSocialInboundHookResponse201:
    """
    Attributes:
        post_id (UUID):
        mode (CallSocialInboundHookResponse201Mode):
        channels (int): How many channels the post went to.
        person_required (SocialPersonRequired | Unset): Present when a YouTube post was saved but waits. YouTube asks
            for a person's approval of every video, so a post made by an API key, an AI agent, a feed or a webhook goes out
            only after someone signed in to the account approves it at `url`.
    """

    post_id: UUID
    mode: CallSocialInboundHookResponse201Mode
    channels: int
    person_required: SocialPersonRequired | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        post_id = str(self.post_id)

        mode = self.mode.value

        channels = self.channels

        person_required: dict[str, Any] | Unset = UNSET
        if not isinstance(self.person_required, Unset):
            person_required = self.person_required.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "post_id": post_id,
                "mode": mode,
                "channels": channels,
            }
        )
        if person_required is not UNSET:
            field_dict["person_required"] = person_required

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.social_person_required import SocialPersonRequired  # noqa: PLC0415

        d = dict(src_dict)
        post_id = UUID(d.pop("post_id"))

        mode = CallSocialInboundHookResponse201Mode(d.pop("mode"))

        channels = d.pop("channels")

        _person_required = d.pop("person_required", UNSET)
        person_required: SocialPersonRequired | Unset
        if isinstance(_person_required, Unset):
            person_required = UNSET
        else:
            person_required = SocialPersonRequired.from_dict(_person_required)

        call_social_inbound_hook_response_201 = cls(
            post_id=post_id,
            mode=mode,
            channels=channels,
            person_required=person_required,
        )

        call_social_inbound_hook_response_201.additional_properties = d
        return call_social_inbound_hook_response_201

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
