from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="TimeReportBucket")


@_attrs_define
class TimeReportBucket:
    """
    Attributes:
        key (str):
        minutes (int):
        billed_minutes (int):
        unbilled_minutes (int):
        non_billable_minutes (int):
        label (str | Unset):
        duration_label (str | Unset):
        billed_minor (int | Unset):
        currency (str | Unset):
        entry_count (int | Unset):
        proof_entry_count (int | Unset): How many of this row's entries carry proof of work.
        proof_minutes (int | Unset): The minutes those entries cover.
    """

    key: str
    minutes: int
    billed_minutes: int
    unbilled_minutes: int
    non_billable_minutes: int
    label: str | Unset = UNSET
    duration_label: str | Unset = UNSET
    billed_minor: int | Unset = UNSET
    currency: str | Unset = UNSET
    entry_count: int | Unset = UNSET
    proof_entry_count: int | Unset = UNSET
    proof_minutes: int | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        minutes = self.minutes

        billed_minutes = self.billed_minutes

        unbilled_minutes = self.unbilled_minutes

        non_billable_minutes = self.non_billable_minutes

        label = self.label

        duration_label = self.duration_label

        billed_minor = self.billed_minor

        currency = self.currency

        entry_count = self.entry_count

        proof_entry_count = self.proof_entry_count

        proof_minutes = self.proof_minutes

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "key": key,
                "minutes": minutes,
                "billed_minutes": billed_minutes,
                "unbilled_minutes": unbilled_minutes,
                "non_billable_minutes": non_billable_minutes,
            }
        )
        if label is not UNSET:
            field_dict["label"] = label
        if duration_label is not UNSET:
            field_dict["duration_label"] = duration_label
        if billed_minor is not UNSET:
            field_dict["billed_minor"] = billed_minor
        if currency is not UNSET:
            field_dict["currency"] = currency
        if entry_count is not UNSET:
            field_dict["entry_count"] = entry_count
        if proof_entry_count is not UNSET:
            field_dict["proof_entry_count"] = proof_entry_count
        if proof_minutes is not UNSET:
            field_dict["proof_minutes"] = proof_minutes

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = d.pop("key")

        minutes = d.pop("minutes")

        billed_minutes = d.pop("billed_minutes")

        unbilled_minutes = d.pop("unbilled_minutes")

        non_billable_minutes = d.pop("non_billable_minutes")

        label = d.pop("label", UNSET)

        duration_label = d.pop("duration_label", UNSET)

        billed_minor = d.pop("billed_minor", UNSET)

        currency = d.pop("currency", UNSET)

        entry_count = d.pop("entry_count", UNSET)

        proof_entry_count = d.pop("proof_entry_count", UNSET)

        proof_minutes = d.pop("proof_minutes", UNSET)

        time_report_bucket = cls(
            key=key,
            minutes=minutes,
            billed_minutes=billed_minutes,
            unbilled_minutes=unbilled_minutes,
            non_billable_minutes=non_billable_minutes,
            label=label,
            duration_label=duration_label,
            billed_minor=billed_minor,
            currency=currency,
            entry_count=entry_count,
            proof_entry_count=proof_entry_count,
            proof_minutes=proof_minutes,
        )

        return time_report_bucket
