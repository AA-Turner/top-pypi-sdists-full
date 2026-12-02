from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.git_hub_project_summary import GitHubProjectSummary


T = TypeVar("T", bound="GitHubProjectDiscoveryResult")


@_attrs_define
class GitHubProjectDiscoveryResult:
    """
    Attributes:
        owner_login (str | Unset):
        count (int | Unset): Returned beside the list on purpose. An owner with genuinely no projects and a credential
            that cannot see any would otherwise be the same empty array.
        projects (list[GitHubProjectSummary] | Unset):
    """

    owner_login: str | Unset = UNSET
    count: int | Unset = UNSET
    projects: list[GitHubProjectSummary] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        owner_login = self.owner_login

        count = self.count

        projects: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.projects, Unset):
            projects = []
            for projects_item_data in self.projects:
                projects_item = projects_item_data.to_dict()
                projects.append(projects_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if owner_login is not UNSET:
            field_dict["owner_login"] = owner_login
        if count is not UNSET:
            field_dict["count"] = count
        if projects is not UNSET:
            field_dict["projects"] = projects

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.git_hub_project_summary import GitHubProjectSummary  # noqa: PLC0415

        d = dict(src_dict)
        owner_login = d.pop("owner_login", UNSET)

        count = d.pop("count", UNSET)

        _projects = d.pop("projects", UNSET)
        projects: list[GitHubProjectSummary] | Unset = UNSET
        if _projects is not UNSET:
            projects = []
            for projects_item_data in _projects:
                projects_item = GitHubProjectSummary.from_dict(projects_item_data)

                projects.append(projects_item)

        git_hub_project_discovery_result = cls(
            owner_login=owner_login,
            count=count,
            projects=projects,
        )

        git_hub_project_discovery_result.additional_properties = d
        return git_hub_project_discovery_result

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
