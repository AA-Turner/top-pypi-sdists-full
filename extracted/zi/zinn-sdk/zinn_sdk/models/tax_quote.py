from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.tax_quote_display_mode import TaxQuoteDisplayMode
from ..models.tax_quote_notice import TaxQuoteNotice
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.tax_quote_lines_item import TaxQuoteLinesItem
    from ..models.tax_quote_vat_check import TaxQuoteVatCheck


T = TypeVar("T", bound="TaxQuote")


@_attrs_define
class TaxQuote:
    """The same net price expressed both ways, plus which one to show this buyer.

    Attributes:
        currency (str):
        country (str): The destination the figures were rated for, or `""` if none was known.
        display_mode (TaxQuoteDisplayMode): Which figure leads. `gross` for a consumer (with the VAT shown separately),
            `net` for a validated business and for any supply carrying no VAT. ⛔ Read it; do not re-derive it — the
            validation state behind it is not reachable from a frontend.
        notice (TaxQuoteNotice): A **key**, never rendered prose — every user-facing string goes through the frontend
            i18n layer in all 58 locales (§2.7, §2.19), so a wording change is a translation change rather than an engine
            deploy. A basket whose every line is net 0 (a free plan or a trial line) answers `no_vat`; `vat_at_checkout`
            means a paid basket the engine could not rate here.
        rate_bps (int): The single rate behind `notice`, or `0` where the basket carries more than one. A mixed basket
            (hosting at the buyer's rate, a website build at UK 20%) genuinely has no single rate, and naming one of them
            would be a false statement.
        estimated (bool): The figures ran on weak evidence (a geo hint, no billing address) and are indicative. The
            charge is rated again at checkout against full place-of-supply evidence, and **that** is the number on the
            invoice. On the authenticated route a body `country` equal to the buyer's saved billing country is not a guess
            and answers `false`; only a country that differs from the saved one (or no saved country at all) answers `true`.
        indeterminate (bool): The supply could not be rated and the **net** figure is being shown with `notice:
            vat_at_checkout`. Never true alongside a non-zero `tax_total_minor`.
        net_total_minor (int):
        tax_total_minor (int):
        gross_total_minor (int): ⛔ Equal to net in the `indeterminate` fallback, **never 0** — a caller rendering this
            field unconditionally must show the price rather than a free product.
        lines (list[TaxQuoteLinesItem]):
        prefill_country (str | Unset): COUNTRYFIELD (owner 2026-11-25): the billing country a purchase form should PRE-
            FILL for the signed-in buyer: their saved billing country, else their primary card's issuing country, else `""`
            (the field is then required). A suggestion for the form only, never the country this quote was rated on. Present
            on the authenticated route only.
        vat_check (TaxQuoteVatCheck | Unset): Present only when the public request carried a `vat_number`. What the
            server's own registry check said, and the figures above are priced on it.
    """

    currency: str
    country: str
    display_mode: TaxQuoteDisplayMode
    notice: TaxQuoteNotice
    rate_bps: int
    estimated: bool
    indeterminate: bool
    net_total_minor: int
    tax_total_minor: int
    gross_total_minor: int
    lines: list[TaxQuoteLinesItem]
    prefill_country: str | Unset = UNSET
    vat_check: TaxQuoteVatCheck | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        currency = self.currency

        country = self.country

        display_mode = self.display_mode.value

        notice = self.notice.value

        rate_bps = self.rate_bps

        estimated = self.estimated

        indeterminate = self.indeterminate

        net_total_minor = self.net_total_minor

        tax_total_minor = self.tax_total_minor

        gross_total_minor = self.gross_total_minor

        lines = []
        for lines_item_data in self.lines:
            lines_item = lines_item_data.to_dict()
            lines.append(lines_item)

        prefill_country = self.prefill_country

        vat_check: dict[str, Any] | Unset = UNSET
        if not isinstance(self.vat_check, Unset):
            vat_check = self.vat_check.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "currency": currency,
                "country": country,
                "display_mode": display_mode,
                "notice": notice,
                "rate_bps": rate_bps,
                "estimated": estimated,
                "indeterminate": indeterminate,
                "net_total_minor": net_total_minor,
                "tax_total_minor": tax_total_minor,
                "gross_total_minor": gross_total_minor,
                "lines": lines,
            }
        )
        if prefill_country is not UNSET:
            field_dict["prefill_country"] = prefill_country
        if vat_check is not UNSET:
            field_dict["vat_check"] = vat_check

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.tax_quote_lines_item import TaxQuoteLinesItem  # noqa: PLC0415
        from ..models.tax_quote_vat_check import TaxQuoteVatCheck  # noqa: PLC0415

        d = dict(src_dict)
        currency = d.pop("currency")

        country = d.pop("country")

        display_mode = TaxQuoteDisplayMode(d.pop("display_mode"))

        notice = TaxQuoteNotice(d.pop("notice"))

        rate_bps = d.pop("rate_bps")

        estimated = d.pop("estimated")

        indeterminate = d.pop("indeterminate")

        net_total_minor = d.pop("net_total_minor")

        tax_total_minor = d.pop("tax_total_minor")

        gross_total_minor = d.pop("gross_total_minor")

        lines = []
        _lines = d.pop("lines")
        for lines_item_data in _lines:
            lines_item = TaxQuoteLinesItem.from_dict(lines_item_data)

            lines.append(lines_item)

        prefill_country = d.pop("prefill_country", UNSET)

        _vat_check = d.pop("vat_check", UNSET)
        vat_check: TaxQuoteVatCheck | Unset
        if isinstance(_vat_check, Unset):
            vat_check = UNSET
        else:
            vat_check = TaxQuoteVatCheck.from_dict(_vat_check)

        tax_quote = cls(
            currency=currency,
            country=country,
            display_mode=display_mode,
            notice=notice,
            rate_bps=rate_bps,
            estimated=estimated,
            indeterminate=indeterminate,
            net_total_minor=net_total_minor,
            tax_total_minor=tax_total_minor,
            gross_total_minor=gross_total_minor,
            lines=lines,
            prefill_country=prefill_country,
            vat_check=vat_check,
        )

        tax_quote.additional_properties = d
        return tax_quote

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
