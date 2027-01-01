from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..models.needs_you_list import NeedsYouList
from typing import cast






T = TypeVar("T", bound="NeedsYouCount")



@_attrs_define
class NeedsYouCount:
    """ How much needs the account, for the number beside the avatar. Left out
    until every list has been read once, so an unread list never looks like
    nothing to do. MCP's `get_dashboard` leaves it out, like the lists it
    counts.

        Attributes:
            total (int): Open lines, hidden and dismissed ones left out. Each pull request
                and default branch with an `approval` is one line, drafts too.
            urgent (int): The open lines that report something broken or exposed. A forge notification, an access token
                running out, a missed scheduled run, an inactive schedule and a run waiting for approval only warn: they count
                in `total` and not here.
            unread (list[NeedsYouList]): The lists that could not be read in full. Their last lines are still
                counted, so `total` covers what is known. A list the forge refuses,
                for a missing permission or a feature that is off, is not named.
     """

    total: int
    urgent: int
    unread: list[NeedsYouList]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        total = self.total

        urgent = self.urgent

        unread = []
        for unread_item_data in self.unread:
            unread_item = unread_item_data.value
            unread.append(unread_item)




        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "total": total,
            "urgent": urgent,
            "unread": unread,
        })

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        total = d.pop("total")

        urgent = d.pop("urgent")

        unread = []
        _unread = d.pop("unread")
        for unread_item_data in (_unread):
            unread_item = NeedsYouList(unread_item_data)



            unread.append(unread_item)


        needs_you_count = cls(
            total=total,
            urgent=urgent,
            unread=unread,
        )


        needs_you_count.additional_properties = d
        return needs_you_count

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
