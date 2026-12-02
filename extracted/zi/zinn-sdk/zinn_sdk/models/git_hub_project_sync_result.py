from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="GitHubProjectSyncResult")


@_attrs_define
class GitHubProjectSyncResult:
    """
    Attributes:
        ok (bool | Unset): A distinct field rather than something inferred from the counts. A project that legitimately
            has no items and a sync that could not see anything are the same zeros.
        error (str | Unset):
        items_seen (int | Unset):
        items_created (int | Unset):
        items_updated (int | Unset):
        items_archived (int | Unset):
        fields_seen (int | Unset):
        conflicts (int | Unset):
        pushed_back (int | Unset): Fields OUR value won and were therefore re-pushed to GitHub. Keeping a won value only
            on our side would be a resolution that resolves nothing and reports the same conflict on the next pull.
        pages (int | Unset):
        last_synced_at (datetime.datetime | None | Unset):
        last_attempted_at (datetime.datetime | None | Unset):
    """

    ok: bool | Unset = UNSET
    error: str | Unset = UNSET
    items_seen: int | Unset = UNSET
    items_created: int | Unset = UNSET
    items_updated: int | Unset = UNSET
    items_archived: int | Unset = UNSET
    fields_seen: int | Unset = UNSET
    conflicts: int | Unset = UNSET
    pushed_back: int | Unset = UNSET
    pages: int | Unset = UNSET
    last_synced_at: datetime.datetime | None | Unset = UNSET
    last_attempted_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        ok = self.ok

        error = self.error

        items_seen = self.items_seen

        items_created = self.items_created

        items_updated = self.items_updated

        items_archived = self.items_archived

        fields_seen = self.fields_seen

        conflicts = self.conflicts

        pushed_back = self.pushed_back

        pages = self.pages

        last_synced_at: None | str | Unset
        if isinstance(self.last_synced_at, Unset):
            last_synced_at = UNSET
        elif isinstance(self.last_synced_at, datetime.datetime):
            last_synced_at = self.last_synced_at.isoformat()
        else:
            last_synced_at = self.last_synced_at

        last_attempted_at: None | str | Unset
        if isinstance(self.last_attempted_at, Unset):
            last_attempted_at = UNSET
        elif isinstance(self.last_attempted_at, datetime.datetime):
            last_attempted_at = self.last_attempted_at.isoformat()
        else:
            last_attempted_at = self.last_attempted_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if ok is not UNSET:
            field_dict["ok"] = ok
        if error is not UNSET:
            field_dict["error"] = error
        if items_seen is not UNSET:
            field_dict["items_seen"] = items_seen
        if items_created is not UNSET:
            field_dict["items_created"] = items_created
        if items_updated is not UNSET:
            field_dict["items_updated"] = items_updated
        if items_archived is not UNSET:
            field_dict["items_archived"] = items_archived
        if fields_seen is not UNSET:
            field_dict["fields_seen"] = fields_seen
        if conflicts is not UNSET:
            field_dict["conflicts"] = conflicts
        if pushed_back is not UNSET:
            field_dict["pushed_back"] = pushed_back
        if pages is not UNSET:
            field_dict["pages"] = pages
        if last_synced_at is not UNSET:
            field_dict["last_synced_at"] = last_synced_at
        if last_attempted_at is not UNSET:
            field_dict["last_attempted_at"] = last_attempted_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        ok = d.pop("ok", UNSET)

        error = d.pop("error", UNSET)

        items_seen = d.pop("items_seen", UNSET)

        items_created = d.pop("items_created", UNSET)

        items_updated = d.pop("items_updated", UNSET)

        items_archived = d.pop("items_archived", UNSET)

        fields_seen = d.pop("fields_seen", UNSET)

        conflicts = d.pop("conflicts", UNSET)

        pushed_back = d.pop("pushed_back", UNSET)

        pages = d.pop("pages", UNSET)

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

        def _parse_last_attempted_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_attempted_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_attempted_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_attempted_at = _parse_last_attempted_at(d.pop("last_attempted_at", UNSET))

        git_hub_project_sync_result = cls(
            ok=ok,
            error=error,
            items_seen=items_seen,
            items_created=items_created,
            items_updated=items_updated,
            items_archived=items_archived,
            fields_seen=fields_seen,
            conflicts=conflicts,
            pushed_back=pushed_back,
            pages=pages,
            last_synced_at=last_synced_at,
            last_attempted_at=last_attempted_at,
        )

        git_hub_project_sync_result.additional_properties = d
        return git_hub_project_sync_result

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
