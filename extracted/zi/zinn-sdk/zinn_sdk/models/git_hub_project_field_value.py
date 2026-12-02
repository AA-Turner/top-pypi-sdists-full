from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="GitHubProjectFieldValue")


@_attrs_define
class GitHubProjectFieldValue:
    """
    Attributes:
        field_node_id (str):
        value (Any | Unset): `null` CLEARS the field, through a different GitHub mutation. An empty string would set the
            field to the empty string.
    """

    field_node_id: str
    value: Any | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        field_node_id = self.field_node_id

        value = self.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "field_node_id": field_node_id,
            }
        )
        if value is not UNSET:
            field_dict["value"] = value

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        field_node_id = d.pop("field_node_id")

        value = d.pop("value", UNSET)

        git_hub_project_field_value = cls(
            field_node_id=field_node_id,
            value=value,
        )

        git_hub_project_field_value.additional_properties = d
        return git_hub_project_field_value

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
