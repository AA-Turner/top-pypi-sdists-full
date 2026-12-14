from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="GetLeadStoreShareOutboundBoxesResponse200BoxesItemScoreParts")


@_attrs_define
class GetLeadStoreShareOutboundBoxesResponse200BoxesItemScoreParts:
    """
    Attributes:
        ramp (int):
        inbox_placement (int | None):
        bounces (int | None):
        spam_complaints (int | None):
    """

    ramp: int
    inbox_placement: int | None
    bounces: int | None
    spam_complaints: int | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        ramp = self.ramp

        inbox_placement: int | None
        inbox_placement = self.inbox_placement

        bounces: int | None
        bounces = self.bounces

        spam_complaints: int | None
        spam_complaints = self.spam_complaints

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "ramp": ramp,
                "inbox_placement": inbox_placement,
                "bounces": bounces,
                "spam_complaints": spam_complaints,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        ramp = d.pop("ramp")

        def _parse_inbox_placement(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        inbox_placement = _parse_inbox_placement(d.pop("inbox_placement"))

        def _parse_bounces(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        bounces = _parse_bounces(d.pop("bounces"))

        def _parse_spam_complaints(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        spam_complaints = _parse_spam_complaints(d.pop("spam_complaints"))

        get_lead_store_share_outbound_boxes_response_200_boxes_item_score_parts = cls(
            ramp=ramp,
            inbox_placement=inbox_placement,
            bounces=bounces,
            spam_complaints=spam_complaints,
        )

        get_lead_store_share_outbound_boxes_response_200_boxes_item_score_parts.additional_properties = d
        return get_lead_store_share_outbound_boxes_response_200_boxes_item_score_parts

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
