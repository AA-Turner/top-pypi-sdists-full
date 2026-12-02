from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdminDomainVettingOrgLedgerItem")


@_attrs_define
class AdminDomainVettingOrgLedgerItem:
    """
    Attributes:
        kind (str):
        delta (int):
        balance_after (int):
        note (str):
        actor (str):
        at (datetime.datetime):
    """

    kind: str
    delta: int
    balance_after: int
    note: str
    actor: str
    at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind

        delta = self.delta

        balance_after = self.balance_after

        note = self.note

        actor = self.actor

        at = self.at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "delta": delta,
                "balance_after": balance_after,
                "note": note,
                "actor": actor,
                "at": at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = d.pop("kind")

        delta = d.pop("delta")

        balance_after = d.pop("balance_after")

        note = d.pop("note")

        actor = d.pop("actor")

        at = datetime.datetime.fromisoformat(d.pop("at"))

        admin_domain_vetting_org_ledger_item = cls(
            kind=kind,
            delta=delta,
            balance_after=balance_after,
            note=note,
            actor=actor,
            at=at,
        )

        admin_domain_vetting_org_ledger_item.additional_properties = d
        return admin_domain_vetting_org_ledger_item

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
