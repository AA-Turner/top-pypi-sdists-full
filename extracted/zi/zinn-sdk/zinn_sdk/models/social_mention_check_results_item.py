from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.social_mention_match import SocialMentionMatch


T = TypeVar("T", bound="SocialMentionCheckResultsItem")


@_attrs_define
class SocialMentionCheckResultsItem:
    """
    Attributes:
        connection_id (UUID):
        channel (str):
        mentions (list[SocialMentionMatch]):
    """

    connection_id: UUID
    channel: str
    mentions: list[SocialMentionMatch]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        connection_id = str(self.connection_id)

        channel = self.channel

        mentions = []
        for mentions_item_data in self.mentions:
            mentions_item = mentions_item_data.to_dict()
            mentions.append(mentions_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "connection_id": connection_id,
                "channel": channel,
                "mentions": mentions,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.social_mention_match import SocialMentionMatch  # noqa: PLC0415

        d = dict(src_dict)
        connection_id = UUID(d.pop("connection_id"))

        channel = d.pop("channel")

        mentions = []
        _mentions = d.pop("mentions")
        for mentions_item_data in _mentions:
            mentions_item = SocialMentionMatch.from_dict(mentions_item_data)

            mentions.append(mentions_item)

        social_mention_check_results_item = cls(
            connection_id=connection_id,
            channel=channel,
            mentions=mentions,
        )

        social_mention_check_results_item.additional_properties = d
        return social_mention_check_results_item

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
