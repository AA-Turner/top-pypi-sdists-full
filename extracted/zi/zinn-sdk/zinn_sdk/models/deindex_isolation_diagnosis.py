from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="DeindexIsolationDiagnosis")


@_attrs_define
class DeindexIsolationDiagnosis:
    """What the diagnosis found (the rule, the second check, how many paid checks) and, since the diagnosis report, the
    free checks on the site: `not_indexed_since` (ISO date), `phishing` (`flagged` / `clean` / `not_scanned`) with
    `phishing_verdict` and `phishing_reasons`, `downtime` (`found` / `clean` / `not_monitored`) with
    `downtime_incidents` (7 days) and `downtime_reasons`, and `other_causes` (`phishing`, `downtime` or `none_found`). A
    check that could not run says so (`not_scanned`, `not_monitored`), never `clean`. Isolations written before the
    report carry none of these keys.

    """

    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        deindex_isolation_diagnosis = cls()

        deindex_isolation_diagnosis.additional_properties = d
        return deindex_isolation_diagnosis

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
