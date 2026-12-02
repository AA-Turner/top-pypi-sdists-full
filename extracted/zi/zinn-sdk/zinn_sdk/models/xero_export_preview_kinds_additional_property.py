from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="XeroExportPreviewKindsAdditionalProperty")


@_attrs_define
class XeroExportPreviewKindsAdditionalProperty:
    """
    Attributes:
        rows (int): Rows the file would contain. `0` is a period that traded nothing.
        over_limit (bool): `true` when `rows` exceeds `max_rows`, so `exportXero` would refuse. Refusing rather than
            truncating is deliberate: a short set of books looks complete.
        excluded (int | Unset): Q46 — documents in the period left OUT because their organisation is ours (a root staff
            org, or one flagged `internal`). Counted beside `rows`, never dropped silently. Always `0` for `fees` and
            `crypto_settlements`.
    """

    rows: int
    over_limit: bool
    excluded: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        rows = self.rows

        over_limit = self.over_limit

        excluded = self.excluded

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "rows": rows,
                "over_limit": over_limit,
            }
        )
        if excluded is not UNSET:
            field_dict["excluded"] = excluded

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        rows = d.pop("rows")

        over_limit = d.pop("over_limit")

        excluded = d.pop("excluded", UNSET)

        xero_export_preview_kinds_additional_property = cls(
            rows=rows,
            over_limit=over_limit,
            excluded=excluded,
        )

        xero_export_preview_kinds_additional_property.additional_properties = d
        return xero_export_preview_kinds_additional_property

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
