from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_brief_why import AdsBriefWhy

T = TypeVar("T", bound="AdsBriefSplitItem")


@_attrs_define
class AdsBriefSplitItem:
    """
    Attributes:
        connection_id (UUID):
        platform (str):
        label (str):
        current_minor (int | None):
        proposed_minor (int | None):
        why (AdsBriefWhy):
        cost_minor (int):
        conversions_milli (int):
        value_minor (int):
    """

    connection_id: UUID
    platform: str
    label: str
    current_minor: int | None
    proposed_minor: int | None
    why: AdsBriefWhy
    cost_minor: int
    conversions_milli: int
    value_minor: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        connection_id = str(self.connection_id)

        platform = self.platform

        label = self.label

        current_minor: int | None
        current_minor = self.current_minor

        proposed_minor: int | None
        proposed_minor = self.proposed_minor

        why = self.why.value

        cost_minor = self.cost_minor

        conversions_milli = self.conversions_milli

        value_minor = self.value_minor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "connection_id": connection_id,
                "platform": platform,
                "label": label,
                "current_minor": current_minor,
                "proposed_minor": proposed_minor,
                "why": why,
                "cost_minor": cost_minor,
                "conversions_milli": conversions_milli,
                "value_minor": value_minor,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        connection_id = UUID(d.pop("connection_id"))

        platform = d.pop("platform")

        label = d.pop("label")

        def _parse_current_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        current_minor = _parse_current_minor(d.pop("current_minor"))

        def _parse_proposed_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        proposed_minor = _parse_proposed_minor(d.pop("proposed_minor"))

        why = AdsBriefWhy(d.pop("why"))

        cost_minor = d.pop("cost_minor")

        conversions_milli = d.pop("conversions_milli")

        value_minor = d.pop("value_minor")

        ads_brief_split_item = cls(
            connection_id=connection_id,
            platform=platform,
            label=label,
            current_minor=current_minor,
            proposed_minor=proposed_minor,
            why=why,
            cost_minor=cost_minor,
            conversions_milli=conversions_milli,
            value_minor=value_minor,
        )

        ads_brief_split_item.additional_properties = d
        return ads_brief_split_item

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
