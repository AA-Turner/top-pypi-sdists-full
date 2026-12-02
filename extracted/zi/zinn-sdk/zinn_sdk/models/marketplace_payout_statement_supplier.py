from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="MarketplacePayoutStatementSupplier")


@_attrs_define
class MarketplacePayoutStatementSupplier:
    """The seller — the supplier on a self-billed invoice.

    Attributes:
        name (str | Unset):
        address (str | Unset):
        country (str | Unset):
        vat_number (str | Unset):
        self_billing_accepted_at (datetime.datetime | None | Unset):
    """

    name: str | Unset = UNSET
    address: str | Unset = UNSET
    country: str | Unset = UNSET
    vat_number: str | Unset = UNSET
    self_billing_accepted_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        address = self.address

        country = self.country

        vat_number = self.vat_number

        self_billing_accepted_at: None | str | Unset
        if isinstance(self.self_billing_accepted_at, Unset):
            self_billing_accepted_at = UNSET
        elif isinstance(self.self_billing_accepted_at, datetime.datetime):
            self_billing_accepted_at = self.self_billing_accepted_at.isoformat()
        else:
            self_billing_accepted_at = self.self_billing_accepted_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if name is not UNSET:
            field_dict["name"] = name
        if address is not UNSET:
            field_dict["address"] = address
        if country is not UNSET:
            field_dict["country"] = country
        if vat_number is not UNSET:
            field_dict["vat_number"] = vat_number
        if self_billing_accepted_at is not UNSET:
            field_dict["self_billing_accepted_at"] = self_billing_accepted_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name", UNSET)

        address = d.pop("address", UNSET)

        country = d.pop("country", UNSET)

        vat_number = d.pop("vat_number", UNSET)

        def _parse_self_billing_accepted_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                self_billing_accepted_at_type_0 = datetime.datetime.fromisoformat(data)

                return self_billing_accepted_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        self_billing_accepted_at = _parse_self_billing_accepted_at(d.pop("self_billing_accepted_at", UNSET))

        marketplace_payout_statement_supplier = cls(
            name=name,
            address=address,
            country=country,
            vat_number=vat_number,
            self_billing_accepted_at=self_billing_accepted_at,
        )

        marketplace_payout_statement_supplier.additional_properties = d
        return marketplace_payout_statement_supplier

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
