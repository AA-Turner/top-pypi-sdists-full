from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="DraftSocialPostResponse200VariantsItem")


@_attrs_define
class DraftSocialPostResponse200VariantsItem:
    """
    Attributes:
        connection_id (UUID):
        channel (str):
        text (str):
        written (bool): False when this is the plain announcement, not AI copy.
        fallback_reason (str): Why the writer did not write it (for example `budget_exhausted` or
            `not_in_good_standing`); empty when `written` is true.
    """

    connection_id: UUID
    channel: str
    text: str
    written: bool
    fallback_reason: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        connection_id = str(self.connection_id)

        channel = self.channel

        text = self.text

        written = self.written

        fallback_reason = self.fallback_reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "connection_id": connection_id,
                "channel": channel,
                "text": text,
                "written": written,
                "fallback_reason": fallback_reason,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        connection_id = UUID(d.pop("connection_id"))

        channel = d.pop("channel")

        text = d.pop("text")

        written = d.pop("written")

        fallback_reason = d.pop("fallback_reason")

        draft_social_post_response_200_variants_item = cls(
            connection_id=connection_id,
            channel=channel,
            text=text,
            written=written,
            fallback_reason=fallback_reason,
        )

        draft_social_post_response_200_variants_item.additional_properties = d
        return draft_social_post_response_200_variants_item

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
