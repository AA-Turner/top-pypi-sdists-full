from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="SetSiteDeletionPolicyBody")


@_attrs_define
class SetSiteDeletionPolicyBody:
    """
    Attributes:
        grace_days (int):  Example: 7.
    """

    grace_days: int

    def to_dict(self) -> dict[str, Any]:
        grace_days = self.grace_days

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "grace_days": grace_days,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        grace_days = d.pop("grace_days")

        set_site_deletion_policy_body = cls(
            grace_days=grace_days,
        )

        return set_site_deletion_policy_body
