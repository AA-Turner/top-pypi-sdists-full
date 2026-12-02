from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_qs_diagnosis_fix_kind import AdsQsDiagnosisFixKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsQsDiagnosisFix")


@_attrs_define
class AdsQsDiagnosisFix:
    """
    Attributes:
        kind (AdsQsDiagnosisFixKind):
        status (str): `proposed:<change status>`, `gateRefused`, `advice`, `tooLongForHeadline`, `noLiveAd`,
            `noNewLines`, `slow`, `fast` or `unread`.
        target (str | Unset): move_keyword: the ad group it moves to.
        reasons (list[str] | Unset):
        hosted (bool | Unset):
    """

    kind: AdsQsDiagnosisFixKind
    status: str
    target: str | Unset = UNSET
    reasons: list[str] | Unset = UNSET
    hosted: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        status = self.status

        target = self.target

        reasons: list[str] | Unset = UNSET
        if not isinstance(self.reasons, Unset):
            reasons = self.reasons

        hosted = self.hosted

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "status": status,
            }
        )
        if target is not UNSET:
            field_dict["target"] = target
        if reasons is not UNSET:
            field_dict["reasons"] = reasons
        if hosted is not UNSET:
            field_dict["hosted"] = hosted

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = AdsQsDiagnosisFixKind(d.pop("kind"))

        status = d.pop("status")

        target = d.pop("target", UNSET)

        reasons = cast(list[str], d.pop("reasons", UNSET))

        hosted = d.pop("hosted", UNSET)

        ads_qs_diagnosis_fix = cls(
            kind=kind,
            status=status,
            target=target,
            reasons=reasons,
            hosted=hosted,
        )

        ads_qs_diagnosis_fix.additional_properties = d
        return ads_qs_diagnosis_fix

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
