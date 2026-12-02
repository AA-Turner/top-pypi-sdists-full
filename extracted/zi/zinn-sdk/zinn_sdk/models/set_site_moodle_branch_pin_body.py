from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="SetSiteMoodleBranchPinBody")


@_attrs_define
class SetSiteMoodleBranchPinBody:
    """
    Attributes:
        stay_on_branch (bool):
    """

    stay_on_branch: bool

    def to_dict(self) -> dict[str, Any]:
        stay_on_branch = self.stay_on_branch

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "stay_on_branch": stay_on_branch,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        stay_on_branch = d.pop("stay_on_branch")

        set_site_moodle_branch_pin_body = cls(
            stay_on_branch=stay_on_branch,
        )

        return set_site_moodle_branch_pin_body
