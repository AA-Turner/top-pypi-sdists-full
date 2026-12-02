from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.git_hub_project_item_create_field_values import GitHubProjectItemCreateFieldValues


T = TypeVar("T", bound="GitHubProjectItemCreate")


@_attrs_define
class GitHubProjectItemCreate:
    """
    Attributes:
        title (str):
        body (str | Unset):
        field_values (GitHubProjectItemCreateFieldValues | Unset): Keyed by field node id.
    """

    title: str
    body: str | Unset = UNSET
    field_values: GitHubProjectItemCreateFieldValues | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        title = self.title

        body = self.body

        field_values: dict[str, Any] | Unset = UNSET
        if not isinstance(self.field_values, Unset):
            field_values = self.field_values.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "title": title,
            }
        )
        if body is not UNSET:
            field_dict["body"] = body
        if field_values is not UNSET:
            field_dict["field_values"] = field_values

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.git_hub_project_item_create_field_values import GitHubProjectItemCreateFieldValues  # noqa: PLC0415

        d = dict(src_dict)
        title = d.pop("title")

        body = d.pop("body", UNSET)

        _field_values = d.pop("field_values", UNSET)
        field_values: GitHubProjectItemCreateFieldValues | Unset
        if isinstance(_field_values, Unset):
            field_values = UNSET
        else:
            field_values = GitHubProjectItemCreateFieldValues.from_dict(_field_values)

        git_hub_project_item_create = cls(
            title=title,
            body=body,
            field_values=field_values,
        )

        git_hub_project_item_create.additional_properties = d
        return git_hub_project_item_create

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
