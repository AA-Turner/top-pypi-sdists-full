from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.git_hub_project_conflict_winner import GitHubProjectConflictWinner
from ..types import UNSET, Unset

T = TypeVar("T", bound="GitHubProjectConflict")


@_attrs_define
class GitHubProjectConflict:
    """
    Attributes:
        id (UUID | Unset):
        item_id (UUID | Unset):
        item_title (str | Unset): The item's title. Returned beside `item_id` because this row is rendered to a customer
            asking what happened to their change, and an id answers nothing.
        field_name (str | Unset):
        winner (GitHubProjectConflictWinner | Unset):
        kept (str | Unset):
        discarded (str | Unset):
        github_updated_at (datetime.datetime | None | Unset):
        local_updated_at (datetime.datetime | None | Unset):
        created_at (datetime.datetime | Unset):
    """

    id: UUID | Unset = UNSET
    item_id: UUID | Unset = UNSET
    item_title: str | Unset = UNSET
    field_name: str | Unset = UNSET
    winner: GitHubProjectConflictWinner | Unset = UNSET
    kept: str | Unset = UNSET
    discarded: str | Unset = UNSET
    github_updated_at: datetime.datetime | None | Unset = UNSET
    local_updated_at: datetime.datetime | None | Unset = UNSET
    created_at: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id: str | Unset = UNSET
        if not isinstance(self.id, Unset):
            id = str(self.id)

        item_id: str | Unset = UNSET
        if not isinstance(self.item_id, Unset):
            item_id = str(self.item_id)

        item_title = self.item_title

        field_name = self.field_name

        winner: str | Unset = UNSET
        if not isinstance(self.winner, Unset):
            winner = self.winner.value

        kept = self.kept

        discarded = self.discarded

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

        created_at: str | Unset = UNSET
        if not isinstance(self.created_at, Unset):
            created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if id is not UNSET:
            field_dict["id"] = id
        if item_id is not UNSET:
            field_dict["item_id"] = item_id
        if item_title is not UNSET:
            field_dict["item_title"] = item_title
        if field_name is not UNSET:
            field_dict["field_name"] = field_name
        if winner is not UNSET:
            field_dict["winner"] = winner
        if kept is not UNSET:
            field_dict["kept"] = kept
        if discarded is not UNSET:
            field_dict["discarded"] = discarded
        if github_updated_at is not UNSET:
            field_dict["github_updated_at"] = github_updated_at
        if local_updated_at is not UNSET:
            field_dict["local_updated_at"] = local_updated_at
        if created_at is not UNSET:
            field_dict["created_at"] = created_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _id = d.pop("id", UNSET)
        id: UUID | Unset
        if isinstance(_id, Unset):
            id = UNSET
        else:
            id = UUID(_id)

        _item_id = d.pop("item_id", UNSET)
        item_id: UUID | Unset
        if isinstance(_item_id, Unset):
            item_id = UNSET
        else:
            item_id = UUID(_item_id)

        item_title = d.pop("item_title", UNSET)

        field_name = d.pop("field_name", UNSET)

        _winner = d.pop("winner", UNSET)
        winner: GitHubProjectConflictWinner | Unset
        if isinstance(_winner, Unset):
            winner = UNSET
        else:
            winner = GitHubProjectConflictWinner(_winner)

        kept = d.pop("kept", UNSET)

        discarded = d.pop("discarded", UNSET)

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

        _created_at = d.pop("created_at", UNSET)
        created_at: datetime.datetime | Unset
        if isinstance(_created_at, Unset):
            created_at = UNSET
        else:
            created_at = datetime.datetime.fromisoformat(_created_at)

        git_hub_project_conflict = cls(
            id=id,
            item_id=item_id,
            item_title=item_title,
            field_name=field_name,
            winner=winner,
            kept=kept,
            discarded=discarded,
            github_updated_at=github_updated_at,
            local_updated_at=local_updated_at,
            created_at=created_at,
        )

        git_hub_project_conflict.additional_properties = d
        return git_hub_project_conflict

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
