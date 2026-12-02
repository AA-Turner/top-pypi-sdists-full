from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.git_hub_project_summary_owner_type import GitHubProjectSummaryOwnerType
from ..types import UNSET, Unset

T = TypeVar("T", bound="GitHubProjectSummary")


@_attrs_define
class GitHubProjectSummary:
    """
    Attributes:
        project_node_id (str | Unset):
        project_number (int | Unset):
        title (str | Unset):
        short_description (str | Unset):
        closed (bool | Unset):
        public (bool | Unset):
        url (str | Unset):
        updated_at (datetime.datetime | Unset):
        item_count (int | None | Unset):
        owner_login (str | Unset):
        owner_type (GitHubProjectSummaryOwnerType | Unset):
    """

    project_node_id: str | Unset = UNSET
    project_number: int | Unset = UNSET
    title: str | Unset = UNSET
    short_description: str | Unset = UNSET
    closed: bool | Unset = UNSET
    public: bool | Unset = UNSET
    url: str | Unset = UNSET
    updated_at: datetime.datetime | Unset = UNSET
    item_count: int | None | Unset = UNSET
    owner_login: str | Unset = UNSET
    owner_type: GitHubProjectSummaryOwnerType | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        project_node_id = self.project_node_id

        project_number = self.project_number

        title = self.title

        short_description = self.short_description

        closed = self.closed

        public = self.public

        url = self.url

        updated_at: str | Unset = UNSET
        if not isinstance(self.updated_at, Unset):
            updated_at = self.updated_at.isoformat()

        item_count: int | None | Unset
        if isinstance(self.item_count, Unset):
            item_count = UNSET
        else:
            item_count = self.item_count

        owner_login = self.owner_login

        owner_type: str | Unset = UNSET
        if not isinstance(self.owner_type, Unset):
            owner_type = self.owner_type.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if project_node_id is not UNSET:
            field_dict["project_node_id"] = project_node_id
        if project_number is not UNSET:
            field_dict["project_number"] = project_number
        if title is not UNSET:
            field_dict["title"] = title
        if short_description is not UNSET:
            field_dict["short_description"] = short_description
        if closed is not UNSET:
            field_dict["closed"] = closed
        if public is not UNSET:
            field_dict["public"] = public
        if url is not UNSET:
            field_dict["url"] = url
        if updated_at is not UNSET:
            field_dict["updated_at"] = updated_at
        if item_count is not UNSET:
            field_dict["item_count"] = item_count
        if owner_login is not UNSET:
            field_dict["owner_login"] = owner_login
        if owner_type is not UNSET:
            field_dict["owner_type"] = owner_type

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        project_node_id = d.pop("project_node_id", UNSET)

        project_number = d.pop("project_number", UNSET)

        title = d.pop("title", UNSET)

        short_description = d.pop("short_description", UNSET)

        closed = d.pop("closed", UNSET)

        public = d.pop("public", UNSET)

        url = d.pop("url", UNSET)

        _updated_at = d.pop("updated_at", UNSET)
        updated_at: datetime.datetime | Unset
        if isinstance(_updated_at, Unset):
            updated_at = UNSET
        else:
            updated_at = datetime.datetime.fromisoformat(_updated_at)

        def _parse_item_count(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        item_count = _parse_item_count(d.pop("item_count", UNSET))

        owner_login = d.pop("owner_login", UNSET)

        _owner_type = d.pop("owner_type", UNSET)
        owner_type: GitHubProjectSummaryOwnerType | Unset
        if isinstance(_owner_type, Unset):
            owner_type = UNSET
        else:
            owner_type = GitHubProjectSummaryOwnerType(_owner_type)

        git_hub_project_summary = cls(
            project_node_id=project_node_id,
            project_number=project_number,
            title=title,
            short_description=short_description,
            closed=closed,
            public=public,
            url=url,
            updated_at=updated_at,
            item_count=item_count,
            owner_login=owner_login,
            owner_type=owner_type,
        )

        git_hub_project_summary.additional_properties = d
        return git_hub_project_summary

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
