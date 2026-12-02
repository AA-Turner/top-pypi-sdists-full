from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="TaxReturnFilingCorrectionChangesBandsItem")


@_attrs_define
class TaxReturnFilingCorrectionChangesBandsItem:
    """
    Attributes:
        country (str):
        rate_bps (int):
        net_minor (int):
        vat_minor (int):
        currency (str):
    """

    country: str
    rate_bps: int
    net_minor: int
    vat_minor: int
    currency: str

    def to_dict(self) -> dict[str, Any]:
        country = self.country

        rate_bps = self.rate_bps

        net_minor = self.net_minor

        vat_minor = self.vat_minor

        currency = self.currency

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "country": country,
                "rate_bps": rate_bps,
                "net_minor": net_minor,
                "vat_minor": vat_minor,
                "currency": currency,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        country = d.pop("country")

        rate_bps = d.pop("rate_bps")

        net_minor = d.pop("net_minor")

        vat_minor = d.pop("vat_minor")

        currency = d.pop("currency")

        tax_return_filing_correction_changes_bands_item = cls(
            country=country,
            rate_bps=rate_bps,
            net_minor=net_minor,
            vat_minor=vat_minor,
            currency=currency,
        )

        return tax_return_filing_correction_changes_bands_item
