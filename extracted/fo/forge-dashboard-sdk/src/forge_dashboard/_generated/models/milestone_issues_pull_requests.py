from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from typing import cast

if TYPE_CHECKING:
  from ..models.linked_pull_request import LinkedPullRequest





T = TypeVar("T", bound="MilestoneIssuesPullRequests")



@_attrs_define
class MilestoneIssuesPullRequests:
    """ Every pull request that an item's `linked` names, once, keyed by
    `<forge>:<owner>/<name>#<number>` of the pull request, for example
    `github:alrayyes/hush-hush#7`: its own repository, not always the
    milestone's. It is the exact key the pull request rows of the
    dashboard feed are identified by (forge, `repo` and `number`
    joined this way, the repository's case as the feed gives it).
    Only open pull requests the dashboard already holds, so it is
    empty when nothing links.

     """

    additional_properties: dict[str, LinkedPullRequest] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        from ..models.linked_pull_request import LinkedPullRequest # noqa: PLC0415
        
        field_dict: dict[str, Any] = {}
        for prop_name, prop in self.additional_properties.items():
            field_dict[prop_name] = prop.to_dict()


        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.linked_pull_request import LinkedPullRequest # noqa: PLC0415
        d = dict(src_dict)
        milestone_issues_pull_requests = cls(
        )


        from ..models.check_counts import CheckCounts # noqa: PLC0415
        additional_properties = {}
        for prop_name, prop_dict in d.items():
            additional_property = LinkedPullRequest.from_dict(prop_dict)



            additional_properties[prop_name] = additional_property

        milestone_issues_pull_requests.additional_properties = additional_properties
        return milestone_issues_pull_requests

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> LinkedPullRequest:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: LinkedPullRequest) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
