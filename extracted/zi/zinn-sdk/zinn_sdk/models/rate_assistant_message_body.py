from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.rate_assistant_message_body_rating import RateAssistantMessageBodyRating
from ..types import UNSET, Unset

T = TypeVar("T", bound="RateAssistantMessageBody")


@_attrs_define
class RateAssistantMessageBody:
    """
    Attributes:
        rating (RateAssistantMessageBodyRating): Thumbs up or thumbs down.
        reason (str | Unset): Optional words on why; kept for staff review.
    """

    rating: RateAssistantMessageBodyRating
    reason: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        rating = self.rating.value

        reason = self.reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "rating": rating,
            }
        )
        if reason is not UNSET:
            field_dict["reason"] = reason

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        rating = RateAssistantMessageBodyRating(d.pop("rating"))

        reason = d.pop("reason", UNSET)

        rate_assistant_message_body = cls(
            rating=rating,
            reason=reason,
        )

        rate_assistant_message_body.additional_properties = d
        return rate_assistant_message_body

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
