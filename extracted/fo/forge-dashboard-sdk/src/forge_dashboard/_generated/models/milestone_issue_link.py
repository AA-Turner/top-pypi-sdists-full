from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..models.milestone_issue_link_relation import MilestoneIssueLinkRelation






T = TypeVar("T", bound="MilestoneIssueLink")



@_attrs_define
class MilestoneIssueLink:
    """ 
        Attributes:
            key (str): A key of the answer's `pullRequests`, in the same format.
            relation (MilestoneIssueLinkRelation): `closes`: the pull request will close the issue when it merges.
                GitHub takes this from its own closing references; Forgejo reads
                the closing keywords in the pull request's description, so a
                keyword it doesn't read isn't shown. `references`: Refs, Related
                to or See in the title or description. `mentions`: any other
                mention in the title or description. Both of the last two are read
                from text on both forges.
     """

    key: str
    relation: MilestoneIssueLinkRelation
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        key = self.key

        relation = self.relation.value


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "key": key,
            "relation": relation,
        })

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = d.pop("key")

        relation = MilestoneIssueLinkRelation(d.pop("relation"))




        milestone_issue_link = cls(
            key=key,
            relation=relation,
        )


        milestone_issue_link.additional_properties = d
        return milestone_issue_link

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
