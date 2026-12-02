from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="PatchStatusRenovate")


@_attrs_define
class PatchStatusRenovate:
    """
    Attributes:
        last_dependency_commit_at (str):
        last_dependency_commit (str):
        open_branches (int | None):
        stale (bool): True when no dependency update has landed on main for 7 days.
    """

    last_dependency_commit_at: str
    last_dependency_commit: str
    open_branches: int | None
    stale: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        last_dependency_commit_at = self.last_dependency_commit_at

        last_dependency_commit = self.last_dependency_commit

        open_branches: int | None
        open_branches = self.open_branches

        stale = self.stale

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "last_dependency_commit_at": last_dependency_commit_at,
                "last_dependency_commit": last_dependency_commit,
                "open_branches": open_branches,
                "stale": stale,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        last_dependency_commit_at = d.pop("last_dependency_commit_at")

        last_dependency_commit = d.pop("last_dependency_commit")

        def _parse_open_branches(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        open_branches = _parse_open_branches(d.pop("open_branches"))

        stale = d.pop("stale")

        patch_status_renovate = cls(
            last_dependency_commit_at=last_dependency_commit_at,
            last_dependency_commit=last_dependency_commit,
            open_branches=open_branches,
            stale=stale,
        )

        patch_status_renovate.additional_properties = d
        return patch_status_renovate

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
