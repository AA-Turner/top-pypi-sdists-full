from typing import Any, Dict, List, Type, TypeVar, Union

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.branch_pull_request_state import BranchPullRequestState
from ..types import UNSET, Unset

T = TypeVar("T", bound="BranchPullRequest")


@_attrs_define
class BranchPullRequest:
    """
    Attributes:
        number (int): GitHub's PR number or GitLab's project-scoped iid.
        title (str):
        url (str):
        state (BranchPullRequestState):
        base (str):
        updated_at (Union[Unset, str]):
    """

    number: int
    title: str
    url: str
    state: BranchPullRequestState
    base: str
    updated_at: Union[Unset, str] = UNSET
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        number = self.number
        title = self.title
        url = self.url
        state = self.state.value

        base = self.base
        updated_at = self.updated_at

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "number": number,
                "title": title,
                "url": url,
                "state": state,
                "base": base,
            }
        )
        if updated_at is not UNSET:
            field_dict["updated_at"] = updated_at

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        d = src_dict.copy()
        number = d.pop("number")

        title = d.pop("title")

        url = d.pop("url")

        state = BranchPullRequestState(d.pop("state"))

        base = d.pop("base")

        updated_at = d.pop("updated_at", UNSET)

        branch_pull_request = cls(
            number=number,
            title=title,
            url=url,
            state=state,
            base=base,
            updated_at=updated_at,
        )

        branch_pull_request.additional_properties = d
        return branch_pull_request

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
