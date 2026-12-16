from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.partner_seo_plan_end_reason import PartnerSeoPlanEndReason
from ..types import UNSET, Unset

T = TypeVar("T", bound="PartnerSeoPlanEnd")


@_attrs_define
class PartnerSeoPlanEnd:
    """
    Attributes:
        reason (PartnerSeoPlanEndReason):
        credit (bool | Unset):  Default: False.
    """

    reason: PartnerSeoPlanEndReason
    credit: bool | Unset = False
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        reason = self.reason.value

        credit = self.credit

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "reason": reason,
            }
        )
        if credit is not UNSET:
            field_dict["credit"] = credit

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        reason = PartnerSeoPlanEndReason(d.pop("reason"))

        credit = d.pop("credit", UNSET)

        partner_seo_plan_end = cls(
            reason=reason,
            credit=credit,
        )

        partner_seo_plan_end.additional_properties = d
        return partner_seo_plan_end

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
