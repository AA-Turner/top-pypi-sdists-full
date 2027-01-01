from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..models.issue_link_state import IssueLinkState
from ..types import UNSET, Unset
from typing import cast

if TYPE_CHECKING:
  from ..models.blocked_by import BlockedBy





T = TypeVar("T", bound="IssueLink")



@_attrs_define
class IssueLink:
    """ An issue named in another one's dialog: a sub-issue or a blocker, in any
    repository.

        Attributes:
            repo (str): The issue's repository, as `owner/name`.
            number (int):
            title (str):
            state (IssueLinkState):
            blocked_by (BlockedBy | Unset): What still blocks an issue. Left out for an issue nothing open blocks,
                and in a repository with dependencies turned off. A blocker that is
                closed doesn't count. On GitHub it comes with the issue list. Forgejo
                takes a read per issue, kept while an issue without dependencies is
                unchanged.
     """

    repo: str
    number: int
    title: str
    state: IssueLinkState
    blocked_by: BlockedBy | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        from ..models.blocked_by import BlockedBy # noqa: PLC0415
        repo = self.repo

        number = self.number

        title = self.title

        state = self.state.value

        blocked_by: dict[str, Any] | Unset = UNSET
        if not isinstance(self.blocked_by, Unset):
            blocked_by = self.blocked_by.to_dict()


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "repo": repo,
            "number": number,
            "title": title,
            "state": state,
        })
        if blocked_by is not UNSET:
            field_dict["blockedBy"] = blocked_by

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.blocked_by import BlockedBy # noqa: PLC0415
        d = dict(src_dict)
        repo = d.pop("repo")

        number = d.pop("number")

        title = d.pop("title")

        state = IssueLinkState(d.pop("state"))




        _blocked_by = d.pop("blockedBy", UNSET)
        blocked_by: BlockedBy | Unset
        if isinstance(_blocked_by,  Unset):
            blocked_by = UNSET
        else:
            blocked_by = BlockedBy.from_dict(_blocked_by)




        issue_link = cls(
            repo=repo,
            number=number,
            title=title,
            state=state,
            blocked_by=blocked_by,
        )


        issue_link.additional_properties = d
        return issue_link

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
