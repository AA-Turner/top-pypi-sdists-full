from typing import Any, Dict, List, Type, TypeVar, Union

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="CloseForkPullRequestsResponse200Item")


@_attrs_define
class CloseForkPullRequestsResponse200Item:
    """
    Attributes:
        git_repo_resource_path (str):
        number (int):
        url (str):
        error (Union[Unset, str]): Set when the host refused; the request is still open.
    """

    git_repo_resource_path: str
    number: int
    url: str
    error: Union[Unset, str] = UNSET
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        git_repo_resource_path = self.git_repo_resource_path
        number = self.number
        url = self.url
        error = self.error

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "git_repo_resource_path": git_repo_resource_path,
                "number": number,
                "url": url,
            }
        )
        if error is not UNSET:
            field_dict["error"] = error

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        d = src_dict.copy()
        git_repo_resource_path = d.pop("git_repo_resource_path")

        number = d.pop("number")

        url = d.pop("url")

        error = d.pop("error", UNSET)

        close_fork_pull_requests_response_200_item = cls(
            git_repo_resource_path=git_repo_resource_path,
            number=number,
            url=url,
            error=error,
        )

        close_fork_pull_requests_response_200_item.additional_properties = d
        return close_fork_pull_requests_response_200_item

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
