from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AiMoveEligibilityPlansItem")


@_attrs_define
class AiMoveEligibilityPlansItem:
    """
    Attributes:
        product_line (str):
        plan_name (str):
        has_room (bool): The plan can take one more site.
    """

    product_line: str
    plan_name: str
    has_room: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        product_line = self.product_line

        plan_name = self.plan_name

        has_room = self.has_room

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "product_line": product_line,
                "plan_name": plan_name,
                "has_room": has_room,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        product_line = d.pop("product_line")

        plan_name = d.pop("plan_name")

        has_room = d.pop("has_room")

        ai_move_eligibility_plans_item = cls(
            product_line=product_line,
            plan_name=plan_name,
            has_room=has_room,
        )

        ai_move_eligibility_plans_item.additional_properties = d
        return ai_move_eligibility_plans_item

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
