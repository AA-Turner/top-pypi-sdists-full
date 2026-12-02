from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ResellerProgramNotEnrolled")


@_attrs_define
class ResellerProgramNotEnrolled:
    """The org has no reseller programme yet. The screen shows the programme and, when `can_apply` is true, the way to join
    (`POST /v1/reseller/program`).

        Attributes:
            enrolled (bool):
            can_apply (bool): Whether this caller holds `reseller.manage` here, so may apply.
    """

    enrolled: bool
    can_apply: bool

    def to_dict(self) -> dict[str, Any]:
        enrolled = self.enrolled

        can_apply = self.can_apply

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "enrolled": enrolled,
                "can_apply": can_apply,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        enrolled = d.pop("enrolled")

        can_apply = d.pop("can_apply")

        reseller_program_not_enrolled = cls(
            enrolled=enrolled,
            can_apply=can_apply,
        )

        return reseller_program_not_enrolled
