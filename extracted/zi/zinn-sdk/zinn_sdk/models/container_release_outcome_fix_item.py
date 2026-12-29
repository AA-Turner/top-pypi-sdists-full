from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ContainerReleaseOutcomeFixItem")


@_attrs_define
class ContainerReleaseOutcomeFixItem:
    """
    Attributes:
        do (str):
        how (str):
        where (str | Unset):
        tool (str | Unset): The MCP tool that applies this step.
    """

    do: str
    how: str
    where: str | Unset = UNSET
    tool: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        do = self.do

        how = self.how

        where = self.where

        tool = self.tool

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "do": do,
                "how": how,
            }
        )
        if where is not UNSET:
            field_dict["where"] = where
        if tool is not UNSET:
            field_dict["tool"] = tool

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        do = d.pop("do")

        how = d.pop("how")

        where = d.pop("where", UNSET)

        tool = d.pop("tool", UNSET)

        container_release_outcome_fix_item = cls(
            do=do,
            how=how,
            where=where,
            tool=tool,
        )

        container_release_outcome_fix_item.additional_properties = d
        return container_release_outcome_fix_item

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
