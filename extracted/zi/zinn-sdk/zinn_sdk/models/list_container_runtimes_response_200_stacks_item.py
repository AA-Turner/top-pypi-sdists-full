from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.list_container_runtimes_response_200_stacks_item_stack import (
    ListContainerRuntimesResponse200StacksItemStack,
)

T = TypeVar("T", bound="ListContainerRuntimesResponse200StacksItem")


@_attrs_define
class ListContainerRuntimesResponse200StacksItem:
    """
    Attributes:
        stack (ListContainerRuntimesResponse200StacksItemStack):
        lines (list[str]):
        default (str):
    """

    stack: ListContainerRuntimesResponse200StacksItemStack
    lines: list[str]
    default: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        stack = self.stack.value

        lines = self.lines

        default = self.default

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "stack": stack,
                "lines": lines,
                "default": default,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        stack = ListContainerRuntimesResponse200StacksItemStack(d.pop("stack"))

        lines = cast(list[str], d.pop("lines"))

        default = d.pop("default")

        list_container_runtimes_response_200_stacks_item = cls(
            stack=stack,
            lines=lines,
            default=default,
        )

        list_container_runtimes_response_200_stacks_item.additional_properties = d
        return list_container_runtimes_response_200_stacks_item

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
