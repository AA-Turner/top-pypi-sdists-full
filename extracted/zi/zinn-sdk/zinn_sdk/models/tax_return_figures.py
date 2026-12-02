from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.tax_return_figures_return_type import TaxReturnFiguresReturnType
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.tax_return_band import TaxReturnBand
    from ..models.tax_return_filing_comparison import TaxReturnFilingComparison


T = TypeVar("T", bound="TaxReturnFigures")


@_attrs_define
class TaxReturnFigures:
    """A period's return figures, and how they compare to what was filed.

    Attributes:
        return_type (TaxReturnFiguresReturnType):
        period_start (datetime.date):
        period_end (datetime.date):
        currency (str): EUR for non-Union OSS (the scheme's currency), GBP for the UK return.
        net_minor (int):
        vat_minor (int):
        invoice_count (int): How many documents stand behind the figures — the trace count.
        credit_note_count (int):
        is_nil (bool): ⛔ **A nil return is still required.** Three consecutive missed returns is exclusion from the
            scheme plus a two-year quarantine, so this states "nil" rather than leaving a caller to infer it from an empty
            list.
        bands (list[TaxReturnBand]):
        rate_date (datetime.date | None | Unset): OSS: the date the ECB **published** the rate used for the period's
            last day — the next publication day when that day has none (Art. 366(2), forward). UK: the first day of the
            latest HMRC month used; each source row carries its own date. `null` when every supply was already in the filing
            currency and nothing was converted.
        rate_source (str | Unset): Which tables produced the rates, named so a figure on a filed return is attributable,
            e.g. `frankfurter:ecb+inforeuro:monthly:2026-12` (OSS) or `hmrc:monthly:2026-10..2026-12` (UK). `exact:no-
            conversion-required` where nothing was converted.
        reverse_charge_net_minor (int | Unset): Zero-VAT but **not nothing**: cross-border B2B supplies the customer
            accounts for. Kept apart from the declared bands because declaring one as a taxable supply in the member state
            is exactly the error the separation prevents (`docs/34` §5.1).
        outside_scope_net_minor (int | Unset):
        unattributed_count (int | Unset): ⛔⛔ Lines in the period that are on **no return at all**, because nobody has
            attributed them. `issue.py` writes a blank `tax_return` when a document's lines disagree — a partial credit note
            against a mixed basket is the everyday case — and blank means "a human must decide". A reader that treated blank
            as "not on this return" left VAT declared on money already refunded to the customer, permanently, with no figure
            anywhere that could reveal it. Non-zero here means the return is **incomplete**, not merely small.
        unattributed_net_minor (int | Unset): Net of the unattributed lines, in the filing currency.
        unattributed_vat_minor (int | Unset): VAT of the unattributed lines, in the filing currency.
        filing (None | TaxReturnFilingComparison | Unset): The period's most recent filing and how the figures have
            moved since, or `null` if it has never been filed.
    """

    return_type: TaxReturnFiguresReturnType
    period_start: datetime.date
    period_end: datetime.date
    currency: str
    net_minor: int
    vat_minor: int
    invoice_count: int
    credit_note_count: int
    is_nil: bool
    bands: list[TaxReturnBand]
    rate_date: datetime.date | None | Unset = UNSET
    rate_source: str | Unset = UNSET
    reverse_charge_net_minor: int | Unset = UNSET
    outside_scope_net_minor: int | Unset = UNSET
    unattributed_count: int | Unset = UNSET
    unattributed_net_minor: int | Unset = UNSET
    unattributed_vat_minor: int | Unset = UNSET
    filing: None | TaxReturnFilingComparison | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.tax_return_filing_comparison import TaxReturnFilingComparison  # noqa: PLC0415

        return_type = self.return_type.value

        period_start = self.period_start.isoformat()

        period_end = self.period_end.isoformat()

        currency = self.currency

        net_minor = self.net_minor

        vat_minor = self.vat_minor

        invoice_count = self.invoice_count

        credit_note_count = self.credit_note_count

        is_nil = self.is_nil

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

        reverse_charge_net_minor = self.reverse_charge_net_minor

        outside_scope_net_minor = self.outside_scope_net_minor

        unattributed_count = self.unattributed_count

        unattributed_net_minor = self.unattributed_net_minor

        unattributed_vat_minor = self.unattributed_vat_minor

        filing: dict[str, Any] | None | Unset
        if isinstance(self.filing, Unset):
            filing = UNSET
        elif isinstance(self.filing, TaxReturnFilingComparison):
            filing = self.filing.to_dict()
        else:
            filing = self.filing

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "return_type": return_type,
                "period_start": period_start,
                "period_end": period_end,
                "currency": currency,
                "net_minor": net_minor,
                "vat_minor": vat_minor,
                "invoice_count": invoice_count,
                "credit_note_count": credit_note_count,
                "is_nil": is_nil,
                "bands": bands,
            }
        )
        if rate_date is not UNSET:
            field_dict["rate_date"] = rate_date
        if rate_source is not UNSET:
            field_dict["rate_source"] = rate_source
        if reverse_charge_net_minor is not UNSET:
            field_dict["reverse_charge_net_minor"] = reverse_charge_net_minor
        if outside_scope_net_minor is not UNSET:
            field_dict["outside_scope_net_minor"] = outside_scope_net_minor
        if unattributed_count is not UNSET:
            field_dict["unattributed_count"] = unattributed_count
        if unattributed_net_minor is not UNSET:
            field_dict["unattributed_net_minor"] = unattributed_net_minor
        if unattributed_vat_minor is not UNSET:
            field_dict["unattributed_vat_minor"] = unattributed_vat_minor
        if filing is not UNSET:
            field_dict["filing"] = filing

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.tax_return_band import TaxReturnBand  # noqa: PLC0415
        from ..models.tax_return_filing_comparison import TaxReturnFilingComparison  # noqa: PLC0415

        d = dict(src_dict)
        return_type = TaxReturnFiguresReturnType(d.pop("return_type"))

        period_start = datetime.date.fromisoformat(d.pop("period_start"))

        period_end = datetime.date.fromisoformat(d.pop("period_end"))

        currency = d.pop("currency")

        net_minor = d.pop("net_minor")

        vat_minor = d.pop("vat_minor")

        invoice_count = d.pop("invoice_count")

        credit_note_count = d.pop("credit_note_count")

        is_nil = d.pop("is_nil")

        bands = []
        _bands = d.pop("bands")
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

        reverse_charge_net_minor = d.pop("reverse_charge_net_minor", UNSET)

        outside_scope_net_minor = d.pop("outside_scope_net_minor", UNSET)

        unattributed_count = d.pop("unattributed_count", UNSET)

        unattributed_net_minor = d.pop("unattributed_net_minor", UNSET)

        unattributed_vat_minor = d.pop("unattributed_vat_minor", UNSET)

        def _parse_filing(data: object) -> None | TaxReturnFilingComparison | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                filing_type_1 = TaxReturnFilingComparison.from_dict(data)

                return filing_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | TaxReturnFilingComparison | Unset, data)

        filing = _parse_filing(d.pop("filing", UNSET))

        tax_return_figures = cls(
            return_type=return_type,
            period_start=period_start,
            period_end=period_end,
            currency=currency,
            net_minor=net_minor,
            vat_minor=vat_minor,
            invoice_count=invoice_count,
            credit_note_count=credit_note_count,
            is_nil=is_nil,
            bands=bands,
            rate_date=rate_date,
            rate_source=rate_source,
            reverse_charge_net_minor=reverse_charge_net_minor,
            outside_scope_net_minor=outside_scope_net_minor,
            unattributed_count=unattributed_count,
            unattributed_net_minor=unattributed_net_minor,
            unattributed_vat_minor=unattributed_vat_minor,
            filing=filing,
        )

        tax_return_figures.additional_properties = d
        return tax_return_figures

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
