from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_orphan_debit_resolve_request_action import AdminOrphanDebitResolveRequestAction
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminOrphanDebitResolveRequest")


@_attrs_define
class AdminOrphanDebitResolveRequest:
    """
    Attributes:
        action (AdminOrphanDebitResolveRequestAction):
        reason (str): Recorded on the resolution and in the audit row.
        already_given_back (bool | Unset): Only with `give_back`, and only after a 422 `later_credit_found`: staff
            confirm that the credit it named already gave this debit back. Records the resolution and moves no money.
            Refused (`no_later_credit`) when no such credit exists. Default: False.
    """

    action: AdminOrphanDebitResolveRequestAction
    reason: str
    already_given_back: bool | Unset = False
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        action = self.action.value

        reason = self.reason

        already_given_back = self.already_given_back

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "action": action,
                "reason": reason,
            }
        )
        if already_given_back is not UNSET:
            field_dict["already_given_back"] = already_given_back

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        action = AdminOrphanDebitResolveRequestAction(d.pop("action"))

        reason = d.pop("reason")

        already_given_back = d.pop("already_given_back", UNSET)

        admin_orphan_debit_resolve_request = cls(
            action=action,
            reason=reason,
            already_given_back=already_given_back,
        )

        admin_orphan_debit_resolve_request.additional_properties = d
        return admin_orphan_debit_resolve_request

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
