from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.worker_phish_watch_finding_confidence import WorkerPhishWatchFindingConfidence
from ..types import UNSET, Unset

T = TypeVar("T", bound="WorkerPhishWatchFinding")


@_attrs_define
class WorkerPhishWatchFinding:
    """One document root graded MEDIUM/HIGH by the box's upload watch. Names only, never file content.

    Attributes:
        docroot (str):
        confidence (WorkerPhishWatchFindingConfidence):
        reasons (list[str] | Unset):
        markers (list[str] | Unset):
        changed (list[str] | Unset):
    """

    docroot: str
    confidence: WorkerPhishWatchFindingConfidence
    reasons: list[str] | Unset = UNSET
    markers: list[str] | Unset = UNSET
    changed: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        docroot = self.docroot

        confidence = self.confidence.value

        reasons: list[str] | Unset = UNSET
        if not isinstance(self.reasons, Unset):
            reasons = self.reasons

        markers: list[str] | Unset = UNSET
        if not isinstance(self.markers, Unset):
            markers = self.markers

        changed: list[str] | Unset = UNSET
        if not isinstance(self.changed, Unset):
            changed = self.changed

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "docroot": docroot,
                "confidence": confidence,
            }
        )
        if reasons is not UNSET:
            field_dict["reasons"] = reasons
        if markers is not UNSET:
            field_dict["markers"] = markers
        if changed is not UNSET:
            field_dict["changed"] = changed

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        docroot = d.pop("docroot")

        confidence = WorkerPhishWatchFindingConfidence(d.pop("confidence"))

        reasons = cast(list[str], d.pop("reasons", UNSET))

        markers = cast(list[str], d.pop("markers", UNSET))

        changed = cast(list[str], d.pop("changed", UNSET))

        worker_phish_watch_finding = cls(
            docroot=docroot,
            confidence=confidence,
            reasons=reasons,
            markers=markers,
            changed=changed,
        )

        worker_phish_watch_finding.additional_properties = d
        return worker_phish_watch_finding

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
