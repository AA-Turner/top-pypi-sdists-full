from typing import Any, Dict, List, Type, TypeVar, Union

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="DeleteForkBranchResponse200Item")


@_attrs_define
class DeleteForkBranchResponse200Item:
    """
    Attributes:
        git_repo_resource_path (str):
        branch (str):
        deleted (bool): False when the branch was already gone.
        error (Union[Unset, str]):
    """

    git_repo_resource_path: str
    branch: str
    deleted: bool
    error: Union[Unset, str] = UNSET
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        git_repo_resource_path = self.git_repo_resource_path
        branch = self.branch
        deleted = self.deleted
        error = self.error

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "git_repo_resource_path": git_repo_resource_path,
                "branch": branch,
                "deleted": deleted,
            }
        )
        if error is not UNSET:
            field_dict["error"] = error

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        d = src_dict.copy()
        git_repo_resource_path = d.pop("git_repo_resource_path")

        branch = d.pop("branch")

        deleted = d.pop("deleted")

        error = d.pop("error", UNSET)

        delete_fork_branch_response_200_item = cls(
            git_repo_resource_path=git_repo_resource_path,
            branch=branch,
            deleted=deleted,
            error=error,
        )

        delete_fork_branch_response_200_item.additional_properties = d
        return delete_fork_branch_response_200_item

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
