from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.tax_return_filing_correction_changes_bands_item import TaxReturnFilingCorrectionChangesBandsItem


T = TypeVar("T", bound="TaxReturnFilingCorrectionChanges")


@_attrs_define
class TaxReturnFilingCorrectionChanges:
    """Only the fields to change; at least one must differ from the record.

    Attributes:
        net_minor (int | Unset):
        vat_minor (int | Unset):
        is_nil (bool | Unset):
        bands (list[TaxReturnFilingCorrectionChangesBandsItem] | Unset): The per-band figures as filed, exactly the five
            keys a filing stores.
        rate_date (datetime.date | None | Unset):
        rate_source (str | Unset):
        reference (str | Unset):
        notes (str | Unset):
        filed_at (datetime.datetime | Unset):
    """

    net_minor: int | Unset = UNSET
    vat_minor: int | Unset = UNSET
    is_nil: bool | Unset = UNSET
    bands: list[TaxReturnFilingCorrectionChangesBandsItem] | Unset = UNSET
    rate_date: datetime.date | None | Unset = UNSET
    rate_source: str | Unset = UNSET
    reference: str | Unset = UNSET
    notes: str | Unset = UNSET
    filed_at: datetime.datetime | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        net_minor = self.net_minor

        vat_minor = self.vat_minor

        is_nil = self.is_nil

        bands: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.bands, Unset):
            bands = []
            for bands_item_data in self.bands:
                bands_item = bands_item_data.to_dict()
                bands.append(bands_item)

        rate_date: None | str | Unset
        if isinstance(self.rate_date, Unset):
            rate_date = UNSET
        elif isinstance(self.rate_date, datetime.date):
            rate_date = self.rate_date.isoformat()
        else:
            rate_date = self.rate_date

        rate_source = self.rate_source

        reference = self.reference

        notes = self.notes

        filed_at: str | Unset = UNSET
        if not isinstance(self.filed_at, Unset):
            filed_at = self.filed_at.isoformat()

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if net_minor is not UNSET:
            field_dict["net_minor"] = net_minor
        if vat_minor is not UNSET:
            field_dict["vat_minor"] = vat_minor
        if is_nil is not UNSET:
            field_dict["is_nil"] = is_nil
        if bands is not UNSET:
            field_dict["bands"] = bands
        if rate_date is not UNSET:
            field_dict["rate_date"] = rate_date
        if rate_source is not UNSET:
            field_dict["rate_source"] = rate_source
        if reference is not UNSET:
            field_dict["reference"] = reference
        if notes is not UNSET:
            field_dict["notes"] = notes
        if filed_at is not UNSET:
            field_dict["filed_at"] = filed_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.tax_return_filing_correction_changes_bands_item import TaxReturnFilingCorrectionChangesBandsItem  # noqa: PLC0415

        d = dict(src_dict)
        net_minor = d.pop("net_minor", UNSET)

        vat_minor = d.pop("vat_minor", UNSET)

        is_nil = d.pop("is_nil", UNSET)

        _bands = d.pop("bands", UNSET)
        bands: list[TaxReturnFilingCorrectionChangesBandsItem] | Unset = UNSET
        if _bands is not UNSET:
            bands = []
            for bands_item_data in _bands:
                bands_item = TaxReturnFilingCorrectionChangesBandsItem.from_dict(bands_item_data)

                bands.append(bands_item)

        def _parse_rate_date(data: object) -> datetime.date | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                rate_date_type_0 = datetime.date.fromisoformat(data)

                return rate_date_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None | Unset, data)

        rate_date = _parse_rate_date(d.pop("rate_date", UNSET))

        rate_source = d.pop("rate_source", UNSET)

        reference = d.pop("reference", UNSET)

        notes = d.pop("notes", UNSET)

        _filed_at = d.pop("filed_at", UNSET)
        filed_at: datetime.datetime | Unset
        if isinstance(_filed_at, Unset):
            filed_at = UNSET
        else:
            filed_at = datetime.datetime.fromisoformat(_filed_at)

        tax_return_filing_correction_changes = cls(
            net_minor=net_minor,
            vat_minor=vat_minor,
            is_nil=is_nil,
            bands=bands,
            rate_date=rate_date,
            rate_source=rate_source,
            reference=reference,
            notes=notes,
            filed_at=filed_at,
        )

        return tax_return_filing_correction_changes
