from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.dns_preset_row import DnsPresetRow


T = TypeVar("T", bound="DnsPresetApplyResult")


@_attrs_define
class DnsPresetApplyResult:
    """
    Attributes:
        applied (int):
        failed (int):
        rows (list[DnsPresetRow]):
    """

    applied: int
    failed: int
    rows: list[DnsPresetRow]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        applied = self.applied

        failed = self.failed

        rows = []
        for rows_item_data in self.rows:
            rows_item = rows_item_data.to_dict()
            rows.append(rows_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "applied": applied,
                "failed": failed,
                "rows": rows,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.dns_preset_row import DnsPresetRow  # noqa: PLC0415

        d = dict(src_dict)
        applied = d.pop("applied")

        failed = d.pop("failed")

        rows = []
        _rows = d.pop("rows")
        for rows_item_data in _rows:
            rows_item = DnsPresetRow.from_dict(rows_item_data)

            rows.append(rows_item)

        dns_preset_apply_result = cls(
            applied=applied,
            failed=failed,
            rows=rows,
        )

        dns_preset_apply_result.additional_properties = d
        return dns_preset_apply_result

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
