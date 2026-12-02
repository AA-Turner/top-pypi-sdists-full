from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.zinn_fixer_recent_item_outcome import ZinnFixerRecentItemOutcome
from ..types import UNSET, Unset

T = TypeVar("T", bound="ZinnFixerRecentItem")


@_attrs_define
class ZinnFixerRecentItem:
    """
    Attributes:
        id (UUID):
        run_id (UUID):
        remediation (str):
        stage (str):
        target (str):
        outcome (ZinnFixerRecentItemOutcome):
        evidence (str):
        created_at (datetime.datetime):
        label (str | Unset):
    """

    id: UUID
    run_id: UUID
    remediation: str
    stage: str
    target: str
    outcome: ZinnFixerRecentItemOutcome
    evidence: str
    created_at: datetime.datetime
    label: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        run_id = str(self.run_id)

        remediation = self.remediation

        stage = self.stage

        target = self.target

        outcome = self.outcome.value

        evidence = self.evidence

        created_at = self.created_at.isoformat()

        label = self.label

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "run_id": run_id,
                "remediation": remediation,
                "stage": stage,
                "target": target,
                "outcome": outcome,
                "evidence": evidence,
                "created_at": created_at,
            }
        )
        if label is not UNSET:
            field_dict["label"] = label

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        run_id = UUID(d.pop("run_id"))

        remediation = d.pop("remediation")

        stage = d.pop("stage")

        target = d.pop("target")

        outcome = ZinnFixerRecentItemOutcome(d.pop("outcome"))

        evidence = d.pop("evidence")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        label = d.pop("label", UNSET)

        zinn_fixer_recent_item = cls(
            id=id,
            run_id=run_id,
            remediation=remediation,
            stage=stage,
            target=target,
            outcome=outcome,
            evidence=evidence,
            created_at=created_at,
            label=label,
        )

        zinn_fixer_recent_item.additional_properties = d
        return zinn_fixer_recent_item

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
