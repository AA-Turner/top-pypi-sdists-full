from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.git_hub_project_rollup_per_project_item import GitHubProjectRollupPerProjectItem
    from ..models.git_hub_project_status_count import GitHubProjectStatusCount


T = TypeVar("T", bound="GitHubProjectRollup")


@_attrs_define
class GitHubProjectRollup:
    """
    Attributes:
        links_total (int | Unset):
        links_never_synced (int | Unset):
        links_failing (int | Unset):
        coverage_is_complete (bool | Unset): Whether the counts describe every connected project. Named as a question
            about COVERAGE rather than health: a project that has never synced is not unhealthy, it is unmeasured, and only
            the second word is honest.
        items_total (int | Unset):
        items_open (int | Unset):
        items_archived (int | Unset):
        items_unassigned (int | Unset):
        items_no_status (int | Unset):
        overdue (int | Unset):
        stale (int | Unset):
        due_next_7_days (int | Unset):
        by_status (list[GitHubProjectStatusCount] | Unset):
        per_project (list[GitHubProjectRollupPerProjectItem] | Unset):
    """

    links_total: int | Unset = UNSET
    links_never_synced: int | Unset = UNSET
    links_failing: int | Unset = UNSET
    coverage_is_complete: bool | Unset = UNSET
    items_total: int | Unset = UNSET
    items_open: int | Unset = UNSET
    items_archived: int | Unset = UNSET
    items_unassigned: int | Unset = UNSET
    items_no_status: int | Unset = UNSET
    overdue: int | Unset = UNSET
    stale: int | Unset = UNSET
    due_next_7_days: int | Unset = UNSET
    by_status: list[GitHubProjectStatusCount] | Unset = UNSET
    per_project: list[GitHubProjectRollupPerProjectItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        links_total = self.links_total

        links_never_synced = self.links_never_synced

        links_failing = self.links_failing

        coverage_is_complete = self.coverage_is_complete

        items_total = self.items_total

        items_open = self.items_open

        items_archived = self.items_archived

        items_unassigned = self.items_unassigned

        items_no_status = self.items_no_status

        overdue = self.overdue

        stale = self.stale

        due_next_7_days = self.due_next_7_days

        by_status: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.by_status, Unset):
            by_status = []
            for by_status_item_data in self.by_status:
                by_status_item = by_status_item_data.to_dict()
                by_status.append(by_status_item)

        per_project: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.per_project, Unset):
            per_project = []
            for per_project_item_data in self.per_project:
                per_project_item = per_project_item_data.to_dict()
                per_project.append(per_project_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if links_total is not UNSET:
            field_dict["links_total"] = links_total
        if links_never_synced is not UNSET:
            field_dict["links_never_synced"] = links_never_synced
        if links_failing is not UNSET:
            field_dict["links_failing"] = links_failing
        if coverage_is_complete is not UNSET:
            field_dict["coverage_is_complete"] = coverage_is_complete
        if items_total is not UNSET:
            field_dict["items_total"] = items_total
        if items_open is not UNSET:
            field_dict["items_open"] = items_open
        if items_archived is not UNSET:
            field_dict["items_archived"] = items_archived
        if items_unassigned is not UNSET:
            field_dict["items_unassigned"] = items_unassigned
        if items_no_status is not UNSET:
            field_dict["items_no_status"] = items_no_status
        if overdue is not UNSET:
            field_dict["overdue"] = overdue
        if stale is not UNSET:
            field_dict["stale"] = stale
        if due_next_7_days is not UNSET:
            field_dict["due_next_7_days"] = due_next_7_days
        if by_status is not UNSET:
            field_dict["by_status"] = by_status
        if per_project is not UNSET:
            field_dict["per_project"] = per_project

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.git_hub_project_rollup_per_project_item import GitHubProjectRollupPerProjectItem  # noqa: PLC0415
        from ..models.git_hub_project_status_count import GitHubProjectStatusCount  # noqa: PLC0415

        d = dict(src_dict)
        links_total = d.pop("links_total", UNSET)

        links_never_synced = d.pop("links_never_synced", UNSET)

        links_failing = d.pop("links_failing", UNSET)

        coverage_is_complete = d.pop("coverage_is_complete", UNSET)

        items_total = d.pop("items_total", UNSET)

        items_open = d.pop("items_open", UNSET)

        items_archived = d.pop("items_archived", UNSET)

        items_unassigned = d.pop("items_unassigned", UNSET)

        items_no_status = d.pop("items_no_status", UNSET)

        overdue = d.pop("overdue", UNSET)

        stale = d.pop("stale", UNSET)

        due_next_7_days = d.pop("due_next_7_days", UNSET)

        _by_status = d.pop("by_status", UNSET)
        by_status: list[GitHubProjectStatusCount] | Unset = UNSET
        if _by_status is not UNSET:
            by_status = []
            for by_status_item_data in _by_status:
                by_status_item = GitHubProjectStatusCount.from_dict(by_status_item_data)

                by_status.append(by_status_item)

        _per_project = d.pop("per_project", UNSET)
        per_project: list[GitHubProjectRollupPerProjectItem] | Unset = UNSET
        if _per_project is not UNSET:
            per_project = []
            for per_project_item_data in _per_project:
                per_project_item = GitHubProjectRollupPerProjectItem.from_dict(per_project_item_data)

                per_project.append(per_project_item)

        git_hub_project_rollup = cls(
            links_total=links_total,
            links_never_synced=links_never_synced,
            links_failing=links_failing,
            coverage_is_complete=coverage_is_complete,
            items_total=items_total,
            items_open=items_open,
            items_archived=items_archived,
            items_unassigned=items_unassigned,
            items_no_status=items_no_status,
            overdue=overdue,
            stale=stale,
            due_next_7_days=due_next_7_days,
            by_status=by_status,
            per_project=per_project,
        )

        git_hub_project_rollup.additional_properties = d
        return git_hub_project_rollup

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
