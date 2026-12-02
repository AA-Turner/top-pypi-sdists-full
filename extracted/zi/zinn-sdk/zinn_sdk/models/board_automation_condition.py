from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.board_automation_condition_op import BoardAutomationConditionOp
from ..types import UNSET, Unset

T = TypeVar("T", bound="BoardAutomationCondition")


@_attrs_define
class BoardAutomationCondition:
    """
    Attributes:
        field (str): A context field the trigger publishes. Anything else is refused at save time.
        op (BoardAutomationConditionOp): `matches` is a case-insensitive SUBSTRING test, deliberately not a regular
            expression — a customer-authored regex would run in our worker on a string we do not control, with a retry
            policy that re-runs the backtrack.
        value (str | Unset):
    """

    field: str
    op: BoardAutomationConditionOp
    value: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        field = self.field

        op = self.op.value

        value = self.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "field": field,
                "op": op,
            }
        )
        if value is not UNSET:
            field_dict["value"] = value

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        field = d.pop("field")

        op = BoardAutomationConditionOp(d.pop("op"))

        value = d.pop("value", UNSET)

        board_automation_condition = cls(
            field=field,
            op=op,
            value=value,
        )

        board_automation_condition.additional_properties = d
        return board_automation_condition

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
