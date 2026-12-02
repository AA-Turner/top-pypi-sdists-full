from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.git_hub_project_item_item_type import GitHubProjectItemItemType
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.git_hub_project_item_field_values import GitHubProjectItemFieldValues


T = TypeVar("T", bound="GitHubProjectItem")


@_attrs_define
class GitHubProjectItem:
    """
    Attributes:
        id (UUID | Unset):
        item_node_id (str | Unset):
        item_type (GitHubProjectItemItemType | Unset):
        content_number (int | None | Unset):
        repository (str | Unset):
        title (str | Unset):
        body (str | Unset):
        url (str | Unset):
        state (str | Unset):
        is_archived (bool | Unset):
        field_values (GitHubProjectItemFieldValues | Unset): Keyed by the field's **node id**, never its name. A project
            owner renaming a field would otherwise orphan every stored value at once, and the next sync would read it as
            "every item cleared that field".
        github_updated_at (datetime.datetime | None | Unset):
        local_updated_at (datetime.datetime | None | Unset): When WE last changed this item. Set only by a local edit,
            never by a sync — a sync that stamped it would make every imported item look locally-edited and hand every
            subsequent conflict to our side.
        card_id (None | Unset | UUID):
    """

    id: UUID | Unset = UNSET
    item_node_id: str | Unset = UNSET
    item_type: GitHubProjectItemItemType | Unset = UNSET
    content_number: int | None | Unset = UNSET
    repository: str | Unset = UNSET
    title: str | Unset = UNSET
    body: str | Unset = UNSET
    url: str | Unset = UNSET
    state: str | Unset = UNSET
    is_archived: bool | Unset = UNSET
    field_values: GitHubProjectItemFieldValues | Unset = UNSET
    github_updated_at: datetime.datetime | None | Unset = UNSET
    local_updated_at: datetime.datetime | None | Unset = UNSET
    card_id: None | Unset | UUID = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id: str | Unset = UNSET
        if not isinstance(self.id, Unset):
            id = str(self.id)

        item_node_id = self.item_node_id

        item_type: str | Unset = UNSET
        if not isinstance(self.item_type, Unset):
            item_type = self.item_type.value

        content_number: int | None | Unset
        if isinstance(self.content_number, Unset):
            content_number = UNSET
        else:
            content_number = self.content_number

        repository = self.repository

        title = self.title

        body = self.body

        url = self.url

        state = self.state

        is_archived = self.is_archived

        field_values: dict[str, Any] | Unset = UNSET
        if not isinstance(self.field_values, Unset):
            field_values = self.field_values.to_dict()

        github_updated_at: None | str | Unset
        if isinstance(self.github_updated_at, Unset):
            github_updated_at = UNSET
        elif isinstance(self.github_updated_at, datetime.datetime):
            github_updated_at = self.github_updated_at.isoformat()
        else:
            github_updated_at = self.github_updated_at

        local_updated_at: None | str | Unset
        if isinstance(self.local_updated_at, Unset):
            local_updated_at = UNSET
        elif isinstance(self.local_updated_at, datetime.datetime):
            local_updated_at = self.local_updated_at.isoformat()
        else:
            local_updated_at = self.local_updated_at

        card_id: None | str | Unset
        if isinstance(self.card_id, Unset):
            card_id = UNSET
        elif isinstance(self.card_id, UUID):
            card_id = str(self.card_id)
        else:
            card_id = self.card_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if id is not UNSET:
            field_dict["id"] = id
        if item_node_id is not UNSET:
            field_dict["item_node_id"] = item_node_id
        if item_type is not UNSET:
            field_dict["item_type"] = item_type
        if content_number is not UNSET:
            field_dict["content_number"] = content_number
        if repository is not UNSET:
            field_dict["repository"] = repository
        if title is not UNSET:
            field_dict["title"] = title
        if body is not UNSET:
            field_dict["body"] = body
        if url is not UNSET:
            field_dict["url"] = url
        if state is not UNSET:
            field_dict["state"] = state
        if is_archived is not UNSET:
            field_dict["is_archived"] = is_archived
        if field_values is not UNSET:
            field_dict["field_values"] = field_values
        if github_updated_at is not UNSET:
            field_dict["github_updated_at"] = github_updated_at
        if local_updated_at is not UNSET:
            field_dict["local_updated_at"] = local_updated_at
        if card_id is not UNSET:
            field_dict["card_id"] = card_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.git_hub_project_item_field_values import GitHubProjectItemFieldValues  # noqa: PLC0415

        d = dict(src_dict)
        _id = d.pop("id", UNSET)
        id: UUID | Unset
        if isinstance(_id, Unset):
            id = UNSET
        else:
            id = UUID(_id)

        item_node_id = d.pop("item_node_id", UNSET)

        _item_type = d.pop("item_type", UNSET)
        item_type: GitHubProjectItemItemType | Unset
        if isinstance(_item_type, Unset):
            item_type = UNSET
        else:
            item_type = GitHubProjectItemItemType(_item_type)

        def _parse_content_number(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        content_number = _parse_content_number(d.pop("content_number", UNSET))

        repository = d.pop("repository", UNSET)

        title = d.pop("title", UNSET)

        body = d.pop("body", UNSET)

        url = d.pop("url", UNSET)

        state = d.pop("state", UNSET)

        is_archived = d.pop("is_archived", UNSET)

        _field_values = d.pop("field_values", UNSET)
        field_values: GitHubProjectItemFieldValues | Unset
        if isinstance(_field_values, Unset):
            field_values = UNSET
        else:
            field_values = GitHubProjectItemFieldValues.from_dict(_field_values)

        def _parse_github_updated_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                github_updated_at_type_0 = datetime.datetime.fromisoformat(data)

                return github_updated_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        github_updated_at = _parse_github_updated_at(d.pop("github_updated_at", UNSET))

        def _parse_local_updated_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                local_updated_at_type_0 = datetime.datetime.fromisoformat(data)

                return local_updated_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        local_updated_at = _parse_local_updated_at(d.pop("local_updated_at", UNSET))

        def _parse_card_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                card_id_type_0 = UUID(data)

                return card_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        card_id = _parse_card_id(d.pop("card_id", UNSET))

        git_hub_project_item = cls(
            id=id,
            item_node_id=item_node_id,
            item_type=item_type,
            content_number=content_number,
            repository=repository,
            title=title,
            body=body,
            url=url,
            state=state,
            is_archived=is_archived,
            field_values=field_values,
            github_updated_at=github_updated_at,
            local_updated_at=local_updated_at,
            card_id=card_id,
        )

        git_hub_project_item.additional_properties = d
        return git_hub_project_item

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
