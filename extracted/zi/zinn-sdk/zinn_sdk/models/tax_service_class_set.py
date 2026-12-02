from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.tax_service_class_set_subject_type import TaxServiceClassSetSubjectType
from ..models.tax_service_type_value import TaxServiceTypeValue
from ..types import UNSET, Unset

T = TypeVar("T", bound="TaxServiceClassSet")


@_attrs_define
class TaxServiceClassSet:
    """
    Attributes:
        subject_type (TaxServiceClassSetSubjectType):
        subject_key (str):
        tax_service_type (TaxServiceTypeValue): `electronically_supplied` — automated, taxed where the customer belongs
            (Annex I of Implementing Regulation 282/2011 names website hosting outright) — or `general_service`, a service a
            human performs, taxed where the supplier belongs (Art 7).
        note (str | Unset): Why — this decides which return money lands on, so it is audited.
    """

    subject_type: TaxServiceClassSetSubjectType
    subject_key: str
    tax_service_type: TaxServiceTypeValue
    note: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        subject_type = self.subject_type.value

        subject_key = self.subject_key

        tax_service_type = self.tax_service_type.value

        note = self.note

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "subject_type": subject_type,
                "subject_key": subject_key,
                "tax_service_type": tax_service_type,
            }
        )
        if note is not UNSET:
            field_dict["note"] = note

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        subject_type = TaxServiceClassSetSubjectType(d.pop("subject_type"))

        subject_key = d.pop("subject_key")

        tax_service_type = TaxServiceTypeValue(d.pop("tax_service_type"))

        note = d.pop("note", UNSET)

        tax_service_class_set = cls(
            subject_type=subject_type,
            subject_key=subject_key,
            tax_service_type=tax_service_type,
            note=note,
        )

        tax_service_class_set.additional_properties = d
        return tax_service_class_set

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
