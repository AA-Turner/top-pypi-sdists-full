from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset







T = TypeVar("T", bound="MilestoneCountsDue")



@_attrs_define
class MilestoneCountsDue:
    """ 
        Attributes:
            any_ (int):
            overdue (int):
            soon (int):
            none (int):
     """

    any_: int
    overdue: int
    soon: int
    none: int





    def to_dict(self) -> dict[str, Any]:
        any_ = self.any_

        overdue = self.overdue

        soon = self.soon

        none = self.none


        field_dict: dict[str, Any] = {}

        field_dict.update({
            "any": any_,
            "overdue": overdue,
            "soon": soon,
            "none": none,
        })

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        any_ = d.pop("any")

        overdue = d.pop("overdue")

        soon = d.pop("soon")

        none = d.pop("none")

        milestone_counts_due = cls(
            any_=any_,
            overdue=overdue,
            soon=soon,
            none=none,
        )

        return milestone_counts_due

