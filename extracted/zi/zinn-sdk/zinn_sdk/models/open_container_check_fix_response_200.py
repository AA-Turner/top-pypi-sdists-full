from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.open_container_check_fix_response_200_status import OpenContainerCheckFixResponse200Status

T = TypeVar("T", bound="OpenContainerCheckFixResponse200")


@_attrs_define
class OpenContainerCheckFixResponse200:
    """
    Attributes:
        status (OpenContainerCheckFixResponse200Status):
        reason (str): Empty when opened; else invalid, no_source, not_github, lockfile, no_requirements, not_pinned,
            already_pinned, no_github_access or push_failed.
        command (str):
        branch (str):
        compare_url (str):
        commit_sha (str):
    """

    status: OpenContainerCheckFixResponse200Status
    reason: str
    command: str
    branch: str
    compare_url: str
    commit_sha: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        status = self.status.value

        reason = self.reason

        command = self.command

        branch = self.branch

        compare_url = self.compare_url

        commit_sha = self.commit_sha

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "status": status,
                "reason": reason,
                "command": command,
                "branch": branch,
                "compare_url": compare_url,
                "commit_sha": commit_sha,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        status = OpenContainerCheckFixResponse200Status(d.pop("status"))

        reason = d.pop("reason")

        command = d.pop("command")

        branch = d.pop("branch")

        compare_url = d.pop("compare_url")

        commit_sha = d.pop("commit_sha")

        open_container_check_fix_response_200 = cls(
            status=status,
            reason=reason,
            command=command,
            branch=branch,
            compare_url=compare_url,
            commit_sha=commit_sha,
        )

        open_container_check_fix_response_200.additional_properties = d
        return open_container_check_fix_response_200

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
