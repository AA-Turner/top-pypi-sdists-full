from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.git_hub_project_roadmap_entry import GitHubProjectRoadmapEntry


T = TypeVar("T", bound="GitHubProjectRoadmap")


@_attrs_define
class GitHubProjectRoadmap:
    """
    Attributes:
        count (int | Unset):
        items_without_dates (int | Unset): Omitted from the timeline and counted here. A chart that invented a date for
            undated work would be a chart of our guesses.
        coverage_is_complete (bool | Unset):
        entries (list[GitHubProjectRoadmapEntry] | Unset):
    """

    count: int | Unset = UNSET
    items_without_dates: int | Unset = UNSET
    coverage_is_complete: bool | Unset = UNSET
    entries: list[GitHubProjectRoadmapEntry] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        count = self.count

        items_without_dates = self.items_without_dates

        coverage_is_complete = self.coverage_is_complete

        entries: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.entries, Unset):
            entries = []
            for entries_item_data in self.entries:
                entries_item = entries_item_data.to_dict()
                entries.append(entries_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if count is not UNSET:
            field_dict["count"] = count
        if items_without_dates is not UNSET:
            field_dict["items_without_dates"] = items_without_dates
        if coverage_is_complete is not UNSET:
            field_dict["coverage_is_complete"] = coverage_is_complete
        if entries is not UNSET:
            field_dict["entries"] = entries

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.git_hub_project_roadmap_entry import GitHubProjectRoadmapEntry  # noqa: PLC0415

        d = dict(src_dict)
        count = d.pop("count", UNSET)

        items_without_dates = d.pop("items_without_dates", UNSET)

        coverage_is_complete = d.pop("coverage_is_complete", UNSET)

        _entries = d.pop("entries", UNSET)
        entries: list[GitHubProjectRoadmapEntry] | Unset = UNSET
        if _entries is not UNSET:
            entries = []
            for entries_item_data in _entries:
                entries_item = GitHubProjectRoadmapEntry.from_dict(entries_item_data)

                entries.append(entries_item)

        git_hub_project_roadmap = cls(
            count=count,
            items_without_dates=items_without_dates,
            coverage_is_complete=coverage_is_complete,
            entries=entries,
        )

        git_hub_project_roadmap.additional_properties = d
        return git_hub_project_roadmap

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
