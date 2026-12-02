from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AgencyBoardLockedType0")


@_attrs_define
class AgencyBoardLockedType0:
    """Why this board cannot be opened right now — the owning organisation's plan no longer includes project boards — as
    the same MACHINE CODE and plan name `create_blocked` carries, or `null` when it can be opened. ⛔ The list does not
    gate (an org invited to somebody else's board must still reach this page), so a board created on a plan that has
    since lapsed is listed and then refused on open; without this field the list offered a link to a failure page
    (W43-101).

        Attributes:
            code (str):
            plan_name (None | str):
    """

    code: str
    plan_name: None | str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        plan_name: None | str
        plan_name = self.plan_name

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "plan_name": plan_name,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        def _parse_plan_name(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        plan_name = _parse_plan_name(d.pop("plan_name"))

        agency_board_locked_type_0 = cls(
            code=code,
            plan_name=plan_name,
        )

        agency_board_locked_type_0.additional_properties = d
        return agency_board_locked_type_0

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
