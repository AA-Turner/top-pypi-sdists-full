from typing import TYPE_CHECKING, Any, Dict, List, Type, TypeVar, Union

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.list_fork_pull_requests_response_200_item_pull_requests_item import (
        ListForkPullRequestsResponse200ItemPullRequestsItem,
    )


T = TypeVar("T", bound="ListForkPullRequestsResponse200Item")


@_attrs_define
class ListForkPullRequestsResponse200Item:
    """
    Attributes:
        git_repo_resource_path (str):
        branch (str): The branch the workspace deploys to; every listed request has it as its head.
        pull_requests (List['ListForkPullRequestsResponse200ItemPullRequestsItem']):
        error (Union[Unset, str]): Set when the git host could not be asked.
    """

    git_repo_resource_path: str
    branch: str
    pull_requests: List["ListForkPullRequestsResponse200ItemPullRequestsItem"]
    error: Union[Unset, str] = UNSET
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        git_repo_resource_path = self.git_repo_resource_path
        branch = self.branch
        pull_requests = []
        for pull_requests_item_data in self.pull_requests:
            pull_requests_item = pull_requests_item_data.to_dict()

            pull_requests.append(pull_requests_item)

        error = self.error

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "git_repo_resource_path": git_repo_resource_path,
                "branch": branch,
                "pull_requests": pull_requests,
            }
        )
        if error is not UNSET:
            field_dict["error"] = error

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        from ..models.list_fork_pull_requests_response_200_item_pull_requests_item import (
            ListForkPullRequestsResponse200ItemPullRequestsItem,
        )

        d = src_dict.copy()
        git_repo_resource_path = d.pop("git_repo_resource_path")

        branch = d.pop("branch")

        pull_requests = []
        _pull_requests = d.pop("pull_requests")
        for pull_requests_item_data in _pull_requests:
            pull_requests_item = ListForkPullRequestsResponse200ItemPullRequestsItem.from_dict(pull_requests_item_data)

            pull_requests.append(pull_requests_item)

        error = d.pop("error", UNSET)

        list_fork_pull_requests_response_200_item = cls(
            git_repo_resource_path=git_repo_resource_path,
            branch=branch,
            pull_requests=pull_requests,
            error=error,
        )

        list_fork_pull_requests_response_200_item.additional_properties = d
        return list_fork_pull_requests_response_200_item

    @property
    def additional_keys(self) -> List[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
