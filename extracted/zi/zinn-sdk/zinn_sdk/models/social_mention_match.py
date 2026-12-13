from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.social_mention_match_state import SocialMentionMatchState

T = TypeVar("T", bound="SocialMentionMatch")


@_attrs_define
class SocialMentionMatch:
    """
    Attributes:
        handle (str): The handle as typed, without the @.
        state (SocialMentionMatchState):
        display_name (str): The account's display name when the network gave one.
        url (str): The account's profile URL when found.
    """

    handle: str
    state: SocialMentionMatchState
    display_name: str
    url: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        handle = self.handle

        state = self.state.value

        display_name = self.display_name

        url = self.url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "handle": handle,
                "state": state,
                "display_name": display_name,
                "url": url,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        handle = d.pop("handle")

        state = SocialMentionMatchState(d.pop("state"))

        display_name = d.pop("display_name")

        url = d.pop("url")

        social_mention_match = cls(
            handle=handle,
            state=state,
            display_name=display_name,
            url=url,
        )

        social_mention_match.additional_properties = d
        return social_mention_match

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
