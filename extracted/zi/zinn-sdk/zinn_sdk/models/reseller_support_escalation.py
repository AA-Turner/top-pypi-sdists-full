from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ResellerSupportEscalation")


@_attrs_define
class ResellerSupportEscalation:
    """
    Attributes:
        note (str): What you need from platform support. Shown first, above the client's thread.
    """

    note: str

    def to_dict(self) -> dict[str, Any]:
        note = self.note

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "note": note,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        note = d.pop("note")

        reseller_support_escalation = cls(
            note=note,
        )

        return reseller_support_escalation
