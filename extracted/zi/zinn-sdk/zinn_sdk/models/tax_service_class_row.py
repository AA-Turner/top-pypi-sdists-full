from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.tax_service_class_row_resolution import TaxServiceClassRowResolution
from ..models.tax_service_class_row_subject_type import TaxServiceClassRowSubjectType
from ..models.tax_service_type_value import TaxServiceTypeValue
from ..types import UNSET, Unset

T = TypeVar("T", bound="TaxServiceClassRow")


@_attrs_define
class TaxServiceClassRow:
    """
    Attributes:
        subject_type (TaxServiceClassRowSubjectType): Which catalogue the thing lives in. `listing_type` appears only in
            the list response and is never writable — see the endpoint description.
        subject_key (str): The line kind, product-line code, extra code or listing-type key.
        tax_service_type (TaxServiceTypeValue): `electronically_supplied` — automated, taxed where the customer belongs
            (Annex I of Implementing Regulation 282/2011 names website hosting outright) — or `general_service`, a service a
            human performs, taxed where the supplier belongs (Art 7).
        resolution (TaxServiceClassRowResolution): How this subject gets its answer. `explicit` — this row decides.
            `inherits` — it has no row and the line kind's answer is used, which is correct and refuses nothing; a product
            line or an extra is an **override**, not a required field. `none` — nothing answers, and a sale refuses once a
            registration is in force.

            ⛔ Only `none` is a gap. Counting every blank row as one over-reports, and a gap report that over-counts is one
            an operator learns to ignore.
        label (str | Unset):
        editable (bool | Unset): False for marketplace listing types, edited on the marketplace screen.
        changed_by (str | Unset):
        changed_at (datetime.datetime | None | Unset):
    """

    subject_type: TaxServiceClassRowSubjectType
    subject_key: str
    tax_service_type: TaxServiceTypeValue
    resolution: TaxServiceClassRowResolution
    label: str | Unset = UNSET
    editable: bool | Unset = UNSET
    changed_by: str | Unset = UNSET
    changed_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        subject_type = self.subject_type.value

        subject_key = self.subject_key

        tax_service_type = self.tax_service_type.value

        resolution = self.resolution.value

        label = self.label

        editable = self.editable

        changed_by = self.changed_by

        changed_at: None | str | Unset
        if isinstance(self.changed_at, Unset):
            changed_at = UNSET
        elif isinstance(self.changed_at, datetime.datetime):
            changed_at = self.changed_at.isoformat()
        else:
            changed_at = self.changed_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "subject_type": subject_type,
                "subject_key": subject_key,
                "tax_service_type": tax_service_type,
                "resolution": resolution,
            }
        )
        if label is not UNSET:
            field_dict["label"] = label
        if editable is not UNSET:
            field_dict["editable"] = editable
        if changed_by is not UNSET:
            field_dict["changed_by"] = changed_by
        if changed_at is not UNSET:
            field_dict["changed_at"] = changed_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        subject_type = TaxServiceClassRowSubjectType(d.pop("subject_type"))

        subject_key = d.pop("subject_key")

        tax_service_type = TaxServiceTypeValue(d.pop("tax_service_type"))

        resolution = TaxServiceClassRowResolution(d.pop("resolution"))

        label = d.pop("label", UNSET)

        editable = d.pop("editable", UNSET)

        changed_by = d.pop("changed_by", UNSET)

        def _parse_changed_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                changed_at_type_0 = datetime.datetime.fromisoformat(data)

                return changed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        changed_at = _parse_changed_at(d.pop("changed_at", UNSET))

        tax_service_class_row = cls(
            subject_type=subject_type,
            subject_key=subject_key,
            tax_service_type=tax_service_type,
            resolution=resolution,
            label=label,
            editable=editable,
            changed_by=changed_by,
            changed_at=changed_at,
        )

        tax_service_class_row.additional_properties = d
        return tax_service_class_row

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
