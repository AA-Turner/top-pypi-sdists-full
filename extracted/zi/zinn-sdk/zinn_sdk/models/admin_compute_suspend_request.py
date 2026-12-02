from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="AdminComputeSuspendRequest")


@_attrs_define
class AdminComputeSuspendRequest:
    """
    Attributes:
        reason (str): Why. ⛔ Required, and shown to the customer verbatim: a suspension with no reason is a support
            ticket we have already lost, and an operator who cannot remember why either.
    """

    reason: str

    def to_dict(self) -> dict[str, Any]:
        reason = self.reason

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "reason": reason,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        reason = d.pop("reason")

        admin_compute_suspend_request = cls(
            reason=reason,
        )

        return admin_compute_suspend_request
