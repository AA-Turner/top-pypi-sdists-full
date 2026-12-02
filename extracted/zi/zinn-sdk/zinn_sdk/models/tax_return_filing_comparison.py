from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.tax_return_filing import TaxReturnFiling
    from ..models.tax_return_filing_comparison_bands_item import TaxReturnFilingComparisonBandsItem


T = TypeVar("T", bound="TaxReturnFilingComparison")


@_attrs_define
class TaxReturnFilingComparison:
    """A filed period against what it computes to now. ⭐ A divergence is **normal and is not an error** — a credit note
    raised after filing genuinely changes the period, and the scheme's own remedy is to declare the correction on a
    later return. It cannot be declared by someone who does not know it happened.

        Attributes:
            filing (TaxReturnFiling): A record that a period's return was submitted to a tax authority. Write-once — it is
                evidence of an act that already happened, and a row that agrees with whatever the code says today would be
                worthless as evidence. The one exception: a record that is wrong about its own act is corrected or deleted by
                staff with a reason, audit-logged with before and after (`PATCH`/`DELETE` on `/filings/{filingId}`).
            diverged (bool):
            vat_delta_minor (int): ⛔ Summed over the **band** deltas, not `current − filed` on the totals. OSS is declared
                per member state, so a quarter where Germany fell and France rose by the same amount has a **zero** total delta
                and two corrections to declare.
            bands (list[TaxReturnFilingComparisonBandsItem]):
    """

    filing: TaxReturnFiling
    diverged: bool
    vat_delta_minor: int
    bands: list[TaxReturnFilingComparisonBandsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        filing = self.filing.to_dict()

        diverged = self.diverged

        vat_delta_minor = self.vat_delta_minor

        bands = []
        for bands_item_data in self.bands:
            bands_item = bands_item_data.to_dict()
            bands.append(bands_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "filing": filing,
                "diverged": diverged,
                "vat_delta_minor": vat_delta_minor,
                "bands": bands,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.tax_return_filing import TaxReturnFiling  # noqa: PLC0415
        from ..models.tax_return_filing_comparison_bands_item import TaxReturnFilingComparisonBandsItem  # noqa: PLC0415

        d = dict(src_dict)
        filing = TaxReturnFiling.from_dict(d.pop("filing"))

        diverged = d.pop("diverged")

        vat_delta_minor = d.pop("vat_delta_minor")

        bands = []
        _bands = d.pop("bands")
        for bands_item_data in _bands:
            bands_item = TaxReturnFilingComparisonBandsItem.from_dict(bands_item_data)

            bands.append(bands_item)

        tax_return_filing_comparison = cls(
            filing=filing,
            diverged=diverged,
            vat_delta_minor=vat_delta_minor,
            bands=bands,
        )

        tax_return_filing_comparison.additional_properties = d
        return tax_return_filing_comparison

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
