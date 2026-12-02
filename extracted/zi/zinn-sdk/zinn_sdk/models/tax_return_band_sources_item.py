from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="TaxReturnBandSourcesItem")


@_attrs_define
class TaxReturnBandSourcesItem:
    """
    Attributes:
        currency (str):
        net_minor (int):
        vat_minor (int):
        rate (str): Decimal as a string — an exact multiplier, never a float (§2.8).
        rate_source (str | Unset): Which published table `rate` came from: `frankfurter:ecb` (ECB, OSS),
            `inforeuro:monthly` (European Commission, OSS currencies the ECB does not publish), `hmrc:monthly` (HMRC period
            rate, UK), `inforeuro:monthly:via-EUR` (UK currencies HMRC does not publish: EUR/X over EUR/GBP of one month),
            or `exact` when the amount was already in the filing currency.
        rate_date (datetime.date | None | Unset): The date the rate is cited by: the ECB publication day, or the first
            day of the HMRC/InforEuro month it is valid for. On the UK return each tax-point month has its own row. `null`
            when nothing was converted.
    """

    currency: str
    net_minor: int
    vat_minor: int
    rate: str
    rate_source: str | Unset = UNSET
    rate_date: datetime.date | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        currency = self.currency

        net_minor = self.net_minor

        vat_minor = self.vat_minor

        rate = self.rate

        rate_source = self.rate_source

        rate_date: None | str | Unset
        if isinstance(self.rate_date, Unset):
            rate_date = UNSET
        elif isinstance(self.rate_date, datetime.date):
            rate_date = self.rate_date.isoformat()
        else:
            rate_date = self.rate_date

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "currency": currency,
                "net_minor": net_minor,
                "vat_minor": vat_minor,
                "rate": rate,
            }
        )
        if rate_source is not UNSET:
            field_dict["rate_source"] = rate_source
        if rate_date is not UNSET:
            field_dict["rate_date"] = rate_date

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        currency = d.pop("currency")

        net_minor = d.pop("net_minor")

        vat_minor = d.pop("vat_minor")

        rate = d.pop("rate")

        rate_source = d.pop("rate_source", UNSET)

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

        tax_return_band_sources_item = cls(
            currency=currency,
            net_minor=net_minor,
            vat_minor=vat_minor,
            rate=rate,
            rate_source=rate_source,
            rate_date=rate_date,
        )

        tax_return_band_sources_item.additional_properties = d
        return tax_return_band_sources_item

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
