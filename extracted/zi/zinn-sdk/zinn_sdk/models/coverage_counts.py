from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="CoverageCounts")


@_attrs_define
class CoverageCounts:
    """A tally of locales by translation status for one (surface, locale) group. Every status of `TranslationStatus`
    appears, always — the engine derives this from `StatusCounts.as_payload()` rather than enumerating keys per call
    site.

        Attributes:
            up_to_date (int | Unset):
            stale (int | Unset):
            translating (int | Unset):
            needs_human (int | Unset): Rows waiting on a person. ⛔ IN the completeness denominator — a string a human still
                has to write is outstanding work, not a row that does not exist. Absent from this schema and from every response
                until W27-D, while the consoles had carried it since W26-H: the admin screen reported `Locale-strings tracked
                1,169,581` against 1,169,697 real rows, the difference being exactly the 116 awaiting a human, and so read 100%
                complete with 116 strings untranslated.
            missing (int | Unset):
            failed (int | Unset):
    """

    up_to_date: int | Unset = UNSET
    stale: int | Unset = UNSET
    translating: int | Unset = UNSET
    needs_human: int | Unset = UNSET
    missing: int | Unset = UNSET
    failed: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        up_to_date = self.up_to_date

        stale = self.stale

        translating = self.translating

        needs_human = self.needs_human

        missing = self.missing

        failed = self.failed

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if up_to_date is not UNSET:
            field_dict["up_to_date"] = up_to_date
        if stale is not UNSET:
            field_dict["stale"] = stale
        if translating is not UNSET:
            field_dict["translating"] = translating
        if needs_human is not UNSET:
            field_dict["needs_human"] = needs_human
        if missing is not UNSET:
            field_dict["missing"] = missing
        if failed is not UNSET:
            field_dict["failed"] = failed

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        up_to_date = d.pop("up_to_date", UNSET)

        stale = d.pop("stale", UNSET)

        translating = d.pop("translating", UNSET)

        needs_human = d.pop("needs_human", UNSET)

        missing = d.pop("missing", UNSET)

        failed = d.pop("failed", UNSET)

        coverage_counts = cls(
            up_to_date=up_to_date,
            stale=stale,
            translating=translating,
            needs_human=needs_human,
            missing=missing,
            failed=failed,
        )

        coverage_counts.additional_properties = d
        return coverage_counts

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
