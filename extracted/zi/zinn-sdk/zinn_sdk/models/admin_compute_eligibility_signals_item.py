from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_compute_eligibility_signals_item_code import AdminComputeEligibilitySignalsItemCode
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminComputeEligibilitySignalsItem")


@_attrs_define
class AdminComputeEligibilitySignalsItem:
    """
    Attributes:
        code (AdminComputeEligibilitySignalsItemCode):
        detail (str):
        detected_at (datetime.datetime):
        by (str | Unset):
    """

    code: AdminComputeEligibilitySignalsItemCode
    detail: str
    detected_at: datetime.datetime
    by: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code.value

        detail = self.detail

        detected_at = self.detected_at.isoformat()

        by = self.by

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "detail": detail,
                "detected_at": detected_at,
            }
        )
        if by is not UNSET:
            field_dict["by"] = by

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = AdminComputeEligibilitySignalsItemCode(d.pop("code"))

        detail = d.pop("detail")

        detected_at = datetime.datetime.fromisoformat(d.pop("detected_at"))

        by = d.pop("by", UNSET)

        admin_compute_eligibility_signals_item = cls(
            code=code,
            detail=detail,
            detected_at=detected_at,
            by=by,
        )

        admin_compute_eligibility_signals_item.additional_properties = d
        return admin_compute_eligibility_signals_item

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
