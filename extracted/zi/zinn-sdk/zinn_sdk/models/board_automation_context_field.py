from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.board_automation_context_field_type import BoardAutomationContextFieldType
from ..types import UNSET, Unset

T = TypeVar("T", bound="BoardAutomationContextField")


@_attrs_define
class BoardAutomationContextField:
    """
    Attributes:
        key (str):
        type_ (BoardAutomationContextFieldType):
        choices (list[str] | Unset):
    """

    key: str
    type_: BoardAutomationContextFieldType
    choices: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        type_ = self.type_.value

        choices: list[str] | Unset = UNSET
        if not isinstance(self.choices, Unset):
            choices = self.choices

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "type": type_,
            }
        )
        if choices is not UNSET:
            field_dict["choices"] = choices

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = d.pop("key")

        type_ = BoardAutomationContextFieldType(d.pop("type"))

        choices = cast(list[str], d.pop("choices", UNSET))

        board_automation_context_field = cls(
            key=key,
            type_=type_,
            choices=choices,
        )

        board_automation_context_field.additional_properties = d
        return board_automation_context_field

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
