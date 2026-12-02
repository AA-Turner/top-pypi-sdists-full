from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminQuotaDefaultPlanSpanType0")


@_attrs_define
class AdminQuotaDefaultPlanSpanType0:
    """What this line's ACTIVE plans actually SELL for this resource, in sold units. ⛔ A default outside this span is the
    money defect this field exists to expose: production carried a `mainstream` default of 20 GB while its plans sold
    10, 30 and 60 GB, so customers on the two larger plans were provisioned less than they bought. `null` when no active
    plan states this resource — the `footprint_free` case, which is correct rather than a gap, because PBN plans sell
    site *slots*, not site *size*.

        Attributes:
            min_ (float | Unset):
            max_ (float | Unset):
    """

    min_: float | Unset = UNSET
    max_: float | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        min_ = self.min_

        max_ = self.max_

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if min_ is not UNSET:
            field_dict["min"] = min_
        if max_ is not UNSET:
            field_dict["max"] = max_

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        min_ = d.pop("min", UNSET)

        max_ = d.pop("max", UNSET)

        admin_quota_default_plan_span_type_0 = cls(
            min_=min_,
            max_=max_,
        )

        admin_quota_default_plan_span_type_0.additional_properties = d
        return admin_quota_default_plan_span_type_0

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
