from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..types import UNSET, Unset






T = TypeVar("T", bound="PullRequestMilestone")



@_attrs_define
class PullRequestMilestone:
    """ The milestone a pull request is in: enough to name it on the row and
    open its dialog. Left out for a pull request in none.

        Attributes:
            number (int):
            title (str):
            open_count (int | Unset): Open issues in the milestone, pull requests left out, as on
                Milestone. Absent while the count isn't known.
            closed_count (int | Unset): Closed issues in the milestone, pull requests left out. Absent
                while the count isn't known.
     """

    number: int
    title: str
    open_count: int | Unset = UNSET
    closed_count: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        number = self.number

        title = self.title

        open_count = self.open_count

        closed_count = self.closed_count


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "number": number,
            "title": title,
        })
        if open_count is not UNSET:
            field_dict["openCount"] = open_count
        if closed_count is not UNSET:
            field_dict["closedCount"] = closed_count

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        number = d.pop("number")

        title = d.pop("title")

        open_count = d.pop("openCount", UNSET)

        closed_count = d.pop("closedCount", UNSET)

        pull_request_milestone = cls(
            number=number,
            title=title,
            open_count=open_count,
            closed_count=closed_count,
        )


        pull_request_milestone.additional_properties = d
        return pull_request_milestone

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
