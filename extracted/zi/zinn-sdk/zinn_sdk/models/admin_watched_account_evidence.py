from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_watched_account_evidence_kind import AdminWatchedAccountEvidenceKind

T = TypeVar("T", bound="AdminWatchedAccountEvidence")


@_attrs_define
class AdminWatchedAccountEvidence:
    """
    Attributes:
        kind (AdminWatchedAccountEvidenceKind):
        weight (int):
        summary (str): One-line evidence. Never an IP or a raw e-mail.
    """

    kind: AdminWatchedAccountEvidenceKind
    weight: int
    summary: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        weight = self.weight

        summary = self.summary

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "weight": weight,
                "summary": summary,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = AdminWatchedAccountEvidenceKind(d.pop("kind"))

        weight = d.pop("weight")

        summary = d.pop("summary")

        admin_watched_account_evidence = cls(
            kind=kind,
            weight=weight,
            summary=summary,
        )

        admin_watched_account_evidence.additional_properties = d
        return admin_watched_account_evidence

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
