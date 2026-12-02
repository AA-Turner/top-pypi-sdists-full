from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ImpersonationStart")


@_attrs_define
class ImpersonationStart:
    """Why a staff member is entering a customer's account. Owner ruling 2026-08-15: a reason and an audit log, with no
    second approver (single-maintainer platform) and no time box. The reason is stored on the session AND written into
    the audit row — the audit row being the immutable half, since the session record is edited by exit and expiry.

        Attributes:
            reason (str): A ticket reference and/or a sentence. Refused with 422 if blank, before any session is minted.
                Keep customer personal data out of it — staff read this table. Example: ZD-4182 — customer reports checkout
                failing, reproducing on their cart.
    """

    reason: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        reason = self.reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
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

        impersonation_start = cls(
            reason=reason,
        )

        impersonation_start.additional_properties = d
        return impersonation_start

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
