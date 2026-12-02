from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="TimeProjectFromQuote")


@_attrs_define
class TimeProjectFromQuote:
    """
    Attributes:
        quote_id (UUID):
        amount_minor (int | None | Unset): The agreed price, NET, in minor units — only for a request that has not been
            priced. On a priced request omit it; a different figure is refused.
        currency (str | Unset):
        country (str | Unset): The client's ISO-2 country, used only when the request carries none (the public form does
            not ask). The bill on the checkout needs it; anything but two letters is refused.
        org_id (None | Unset | UUID):
    """

    quote_id: UUID
    amount_minor: int | None | Unset = UNSET
    currency: str | Unset = UNSET
    country: str | Unset = UNSET
    org_id: None | Unset | UUID = UNSET

    def to_dict(self) -> dict[str, Any]:
        quote_id = str(self.quote_id)

        amount_minor: int | None | Unset
        if isinstance(self.amount_minor, Unset):
            amount_minor = UNSET
        else:
            amount_minor = self.amount_minor

        currency = self.currency

        country = self.country

        org_id: None | str | Unset
        if isinstance(self.org_id, Unset):
            org_id = UNSET
        elif isinstance(self.org_id, UUID):
            org_id = str(self.org_id)
        else:
            org_id = self.org_id

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "quote_id": quote_id,
            }
        )
        if amount_minor is not UNSET:
            field_dict["amount_minor"] = amount_minor
        if currency is not UNSET:
            field_dict["currency"] = currency
        if country is not UNSET:
            field_dict["country"] = country
        if org_id is not UNSET:
            field_dict["org_id"] = org_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        quote_id = UUID(d.pop("quote_id"))

        def _parse_amount_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        amount_minor = _parse_amount_minor(d.pop("amount_minor", UNSET))

        currency = d.pop("currency", UNSET)

        country = d.pop("country", UNSET)

        def _parse_org_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                org_id_type_0 = UUID(data)

                return org_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        org_id = _parse_org_id(d.pop("org_id", UNSET))

        time_project_from_quote = cls(
            quote_id=quote_id,
            amount_minor=amount_minor,
            currency=currency,
            country=country,
            org_id=org_id,
        )

        return time_project_from_quote
