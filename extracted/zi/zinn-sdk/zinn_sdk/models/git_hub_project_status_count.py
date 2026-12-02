from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="GitHubProjectStatusCount")


@_attrs_define
class GitHubProjectStatusCount:
    """
    Attributes:
        option_id (str | Unset):
        name (str | Unset):
        colour (str | Unset):
        count (int | Unset):
        limit (int | None | Unset):
        over_limit (bool | Unset):
    """

    option_id: str | Unset = UNSET
    name: str | Unset = UNSET
    colour: str | Unset = UNSET
    count: int | Unset = UNSET
    limit: int | None | Unset = UNSET
    over_limit: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        option_id = self.option_id

        name = self.name

        colour = self.colour

        count = self.count

        limit: int | None | Unset
        if isinstance(self.limit, Unset):
            limit = UNSET
        else:
            limit = self.limit

        over_limit = self.over_limit

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if option_id is not UNSET:
            field_dict["option_id"] = option_id
        if name is not UNSET:
            field_dict["name"] = name
        if colour is not UNSET:
            field_dict["colour"] = colour
        if count is not UNSET:
            field_dict["count"] = count
        if limit is not UNSET:
            field_dict["limit"] = limit
        if over_limit is not UNSET:
            field_dict["over_limit"] = over_limit

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        option_id = d.pop("option_id", UNSET)

        name = d.pop("name", UNSET)

        colour = d.pop("colour", UNSET)

        count = d.pop("count", UNSET)

        def _parse_limit(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        limit = _parse_limit(d.pop("limit", UNSET))

        over_limit = d.pop("over_limit", UNSET)

        git_hub_project_status_count = cls(
            option_id=option_id,
            name=name,
            colour=colour,
            count=count,
            limit=limit,
            over_limit=over_limit,
        )

        git_hub_project_status_count.additional_properties = d
        return git_hub_project_status_count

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
