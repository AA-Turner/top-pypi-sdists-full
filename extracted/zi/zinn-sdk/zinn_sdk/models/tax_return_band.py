from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.tax_return_band_sources_item import TaxReturnBandSourcesItem


T = TypeVar("T", bound="TaxReturnBand")


@_attrs_define
class TaxReturnBand:
    """One row of a VAT return — a country at one rate, in the filing currency.

    Attributes:
        country (str): Member state of consumption (`GB` on the UK return).
        rate_bps (int): The rate actually charged. Two bands for one country is normal and correct — a standard and a
            reduced supply are declared separately.
        net_minor (int): Taxable amount in the filing currency. ⛔ **May be negative** where a period's credit notes for
            this band exceed its sales; that is a real correction to declare, not an error to clamp at zero.
        vat_minor (int):
        currency (str):
        sources (list[TaxReturnBandSourcesItem] | Unset): What was charged per transaction currency, before conversion,
            with the rate applied — the auditable intermediate. Present so a figure can be checked by hand rather than
            trusted; a number the filer cannot verify is one he has to take on faith. Summed per currency and converted
            **once each**, because converting per line accumulates a rounding error proportional to the number of lines.
    """

    country: str
    rate_bps: int
    net_minor: int
    vat_minor: int
    currency: str
    sources: list[TaxReturnBandSourcesItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        country = self.country

        rate_bps = self.rate_bps

        net_minor = self.net_minor

        vat_minor = self.vat_minor

        currency = self.currency

        sources: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.sources, Unset):
            sources = []
            for sources_item_data in self.sources:
                sources_item = sources_item_data.to_dict()
                sources.append(sources_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "country": country,
                "rate_bps": rate_bps,
                "net_minor": net_minor,
                "vat_minor": vat_minor,
                "currency": currency,
            }
        )
        if sources is not UNSET:
            field_dict["sources"] = sources

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.tax_return_band_sources_item import TaxReturnBandSourcesItem  # noqa: PLC0415

        d = dict(src_dict)
        country = d.pop("country")

        rate_bps = d.pop("rate_bps")

        net_minor = d.pop("net_minor")

        vat_minor = d.pop("vat_minor")

        currency = d.pop("currency")

        _sources = d.pop("sources", UNSET)
        sources: list[TaxReturnBandSourcesItem] | Unset = UNSET
        if _sources is not UNSET:
            sources = []
            for sources_item_data in _sources:
                sources_item = TaxReturnBandSourcesItem.from_dict(sources_item_data)

                sources.append(sources_item)

        tax_return_band = cls(
            country=country,
            rate_bps=rate_bps,
            net_minor=net_minor,
            vat_minor=vat_minor,
            currency=currency,
            sources=sources,
        )

        tax_return_band.additional_properties = d
        return tax_return_band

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
