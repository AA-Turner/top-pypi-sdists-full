from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="GitHubProjectRollupPerProjectItem")


@_attrs_define
class GitHubProjectRollupPerProjectItem:
    """
    Attributes:
        link_id (UUID | Unset):
        title (str | Unset):
        owner_login (str | Unset):
        project_number (int | Unset):
        items (int | Unset):
        open_ (int | Unset):
        overdue (int | Unset):
        stale (int | Unset):
        last_synced_at (datetime.datetime | None | Unset):
        never_synced (bool | Unset):
        error (str | Unset):
    """

    link_id: UUID | Unset = UNSET
    title: str | Unset = UNSET
    owner_login: str | Unset = UNSET
    project_number: int | Unset = UNSET
    items: int | Unset = UNSET
    open_: int | Unset = UNSET
    overdue: int | Unset = UNSET
    stale: int | Unset = UNSET
    last_synced_at: datetime.datetime | None | Unset = UNSET
    never_synced: bool | Unset = UNSET
    error: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        link_id: str | Unset = UNSET
        if not isinstance(self.link_id, Unset):
            link_id = str(self.link_id)

        title = self.title

        owner_login = self.owner_login

        project_number = self.project_number

        items = self.items

        open_ = self.open_

        overdue = self.overdue

        stale = self.stale

        last_synced_at: None | str | Unset
        if isinstance(self.last_synced_at, Unset):
            last_synced_at = UNSET
        elif isinstance(self.last_synced_at, datetime.datetime):
            last_synced_at = self.last_synced_at.isoformat()
        else:
            last_synced_at = self.last_synced_at

        never_synced = self.never_synced

        error = self.error

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if link_id is not UNSET:
            field_dict["link_id"] = link_id
        if title is not UNSET:
            field_dict["title"] = title
        if owner_login is not UNSET:
            field_dict["owner_login"] = owner_login
        if project_number is not UNSET:
            field_dict["project_number"] = project_number
        if items is not UNSET:
            field_dict["items"] = items
        if open_ is not UNSET:
            field_dict["open"] = open_
        if overdue is not UNSET:
            field_dict["overdue"] = overdue
        if stale is not UNSET:
            field_dict["stale"] = stale
        if last_synced_at is not UNSET:
            field_dict["last_synced_at"] = last_synced_at
        if never_synced is not UNSET:
            field_dict["never_synced"] = never_synced
        if error is not UNSET:
            field_dict["error"] = error

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _link_id = d.pop("link_id", UNSET)
        link_id: UUID | Unset
        if isinstance(_link_id, Unset):
            link_id = UNSET
        else:
            link_id = UUID(_link_id)

        title = d.pop("title", UNSET)

        owner_login = d.pop("owner_login", UNSET)

        project_number = d.pop("project_number", UNSET)

        items = d.pop("items", UNSET)

        open_ = d.pop("open", UNSET)

        overdue = d.pop("overdue", UNSET)

        stale = d.pop("stale", UNSET)

        def _parse_last_synced_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_synced_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_synced_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_synced_at = _parse_last_synced_at(d.pop("last_synced_at", UNSET))

        never_synced = d.pop("never_synced", UNSET)

        error = d.pop("error", UNSET)

        git_hub_project_rollup_per_project_item = cls(
            link_id=link_id,
            title=title,
            owner_login=owner_login,
            project_number=project_number,
            items=items,
            open_=open_,
            overdue=overdue,
            stale=stale,
            last_synced_at=last_synced_at,
            never_synced=never_synced,
            error=error,
        )

        git_hub_project_rollup_per_project_item.additional_properties = d
        return git_hub_project_rollup_per_project_item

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
