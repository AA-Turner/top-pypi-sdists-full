from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.tax_return_filing_return_type import TaxReturnFilingReturnType
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.tax_return_band import TaxReturnBand


T = TypeVar("T", bound="TaxReturnFiling")


@_attrs_define
class TaxReturnFiling:
    """A record that a period's return was submitted to a tax authority. Write-once — it is evidence of an act that already
    happened, and a row that agrees with whatever the code says today would be worthless as evidence. The one exception:
    a record that is wrong about its own act is corrected or deleted by staff with a reason, audit-logged with before
    and after (`PATCH`/`DELETE` on `/filings/{filingId}`).

        Attributes:
            id (UUID):
            return_type (TaxReturnFilingReturnType):
            period_start (datetime.date):
            period_end (datetime.date):
            currency (str):
            net_minor (int):
            vat_minor (int):
            filed_at (datetime.datetime):
            is_nil (bool | Unset):
            bands (list[TaxReturnBand] | Unset):
            rate_date (datetime.date | None | Unset):
            rate_source (str | Unset):
            reference (str | Unset): The authority's own submission reference, where it gives one.
            notes (str | Unset):
            filed_by (str | Unset): Who recorded it — a string rather than a user reference, for the same reason an invoice
                snapshots its buyer: the record must survive the account.
    """

    id: UUID
    return_type: TaxReturnFilingReturnType
    period_start: datetime.date
    period_end: datetime.date
    currency: str
    net_minor: int
    vat_minor: int
    filed_at: datetime.datetime
    is_nil: bool | Unset = UNSET
    bands: list[TaxReturnBand] | Unset = UNSET
    rate_date: datetime.date | None | Unset = UNSET
    rate_source: str | Unset = UNSET
    reference: str | Unset = UNSET
    notes: str | Unset = UNSET
    filed_by: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        return_type = self.return_type.value

        period_start = self.period_start.isoformat()

        period_end = self.period_end.isoformat()

        currency = self.currency

        net_minor = self.net_minor

        vat_minor = self.vat_minor

        filed_at = self.filed_at.isoformat()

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

        filed_by = self.filed_by

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "return_type": return_type,
                "period_start": period_start,
                "period_end": period_end,
                "currency": currency,
                "net_minor": net_minor,
                "vat_minor": vat_minor,
                "filed_at": filed_at,
            }
        )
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
        if filed_by is not UNSET:
            field_dict["filed_by"] = filed_by

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.tax_return_band import TaxReturnBand  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        return_type = TaxReturnFilingReturnType(d.pop("return_type"))

        period_start = datetime.date.fromisoformat(d.pop("period_start"))

        period_end = datetime.date.fromisoformat(d.pop("period_end"))

        currency = d.pop("currency")

        net_minor = d.pop("net_minor")

        vat_minor = d.pop("vat_minor")

        filed_at = datetime.datetime.fromisoformat(d.pop("filed_at"))

        is_nil = d.pop("is_nil", UNSET)

        _bands = d.pop("bands", UNSET)
        bands: list[TaxReturnBand] | Unset = UNSET
        if _bands is not UNSET:
            bands = []
            for bands_item_data in _bands:
                bands_item = TaxReturnBand.from_dict(bands_item_data)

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

        filed_by = d.pop("filed_by", UNSET)

        tax_return_filing = cls(
            id=id,
            return_type=return_type,
            period_start=period_start,
            period_end=period_end,
            currency=currency,
            net_minor=net_minor,
            vat_minor=vat_minor,
            filed_at=filed_at,
            is_nil=is_nil,
            bands=bands,
            rate_date=rate_date,
            rate_source=rate_source,
            reference=reference,
            notes=notes,
            filed_by=filed_by,
        )

        tax_return_filing.additional_properties = d
        return tax_return_filing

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
