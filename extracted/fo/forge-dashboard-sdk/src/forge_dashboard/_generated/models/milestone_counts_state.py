from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset







T = TypeVar("T", bound="MilestoneCountsState")



@_attrs_define
class MilestoneCountsState:
    """ 
        Attributes:
            open_ (int):
            closed (int):
            all_ (int):
     """

    open_: int
    closed: int
    all_: int





    def to_dict(self) -> dict[str, Any]:
        open_ = self.open_

        closed = self.closed

        all_ = self.all_


        field_dict: dict[str, Any] = {}

        field_dict.update({
            "open": open_,
            "closed": closed,
            "all": all_,
        })

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        open_ = d.pop("open")

        closed = d.pop("closed")

        all_ = d.pop("all")

        milestone_counts_state = cls(
            open_=open_,
            closed=closed,
            all_=all_,
        )

        return milestone_counts_state

