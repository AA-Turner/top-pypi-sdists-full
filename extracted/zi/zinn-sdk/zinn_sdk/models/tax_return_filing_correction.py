from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.tax_return_filing_correction_changes import TaxReturnFilingCorrectionChanges


T = TypeVar("T", bound="TaxReturnFilingCorrection")


@_attrs_define
class TaxReturnFilingCorrection:
    """
    Attributes:
        reason (str): What was wrong with the record. Kept in the audit row.
        changes (TaxReturnFilingCorrectionChanges): Only the fields to change; at least one must differ from the record.
    """

    reason: str
    changes: TaxReturnFilingCorrectionChanges
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        reason = self.reason

        changes = self.changes.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "reason": reason,
                "changes": changes,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.tax_return_filing_correction_changes import TaxReturnFilingCorrectionChanges  # noqa: PLC0415

        d = dict(src_dict)
        reason = d.pop("reason")

        changes = TaxReturnFilingCorrectionChanges.from_dict(d.pop("changes"))

        tax_return_filing_correction = cls(
            reason=reason,
            changes=changes,
        )

        tax_return_filing_correction.additional_properties = d
        return tax_return_filing_correction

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
