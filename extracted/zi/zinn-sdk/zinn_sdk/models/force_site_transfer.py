from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ForceSiteTransfer")


@_attrs_define
class ForceSiteTransfer:
    """
    Attributes:
        reason (str): Why the refusal is being overridden. ⛔ A minimum length rather than merely "required": an empty
            string satisfies required and records nothing, and an override nobody can account for afterwards is worse than
            no override at all.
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

        force_site_transfer = cls(
            reason=reason,
        )

        return force_site_transfer
