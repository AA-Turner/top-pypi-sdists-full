from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.tax_rate_category import TaxRateCategory
from ..types import UNSET, Unset

T = TypeVar("T", bound="TaxRate")


@_attrs_define
class TaxRate:
    """One dated VAT rate for one country and category (docs/34 §2.4).

    Attributes:
        id (UUID):
        jurisdiction (str):  Example: DE.
        category (TaxRateCategory): Which of a jurisdiction's rates this row is. Reduced rates are per-country.
        rate_bps (int): **Basis points** — 20% is `2000`. Values between 1 and 99 are refused on write: no real rate is
            under 1%, so `20` there is a percentage in a basis-points field, and it would undercharge by a factor of 100
            while displaying as a plausible "0.20%".
        effective_from (datetime.date):
        effective_to (datetime.date | None):
        in_force (bool):
        source (str | Unset): Free text — where the number came from, so a future reader can re-check it.
    """

    id: UUID
    jurisdiction: str
    category: TaxRateCategory
    rate_bps: int
    effective_from: datetime.date
    effective_to: datetime.date | None
    in_force: bool
    source: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        jurisdiction = self.jurisdiction

        category = self.category.value

        rate_bps = self.rate_bps

        effective_from = self.effective_from.isoformat()

        effective_to: None | str
        if isinstance(self.effective_to, datetime.date):
            effective_to = self.effective_to.isoformat()
        else:
            effective_to = self.effective_to

        in_force = self.in_force

        source = self.source

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "jurisdiction": jurisdiction,
                "category": category,
                "rate_bps": rate_bps,
                "effective_from": effective_from,
                "effective_to": effective_to,
                "in_force": in_force,
            }
        )
        if source is not UNSET:
            field_dict["source"] = source

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        jurisdiction = d.pop("jurisdiction")

        category = TaxRateCategory(d.pop("category"))

        rate_bps = d.pop("rate_bps")

        effective_from = datetime.date.fromisoformat(d.pop("effective_from"))

        def _parse_effective_to(data: object) -> datetime.date | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                effective_to_type_0 = datetime.date.fromisoformat(data)

                return effective_to_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None, data)

        effective_to = _parse_effective_to(d.pop("effective_to"))

        in_force = d.pop("in_force")

        source = d.pop("source", UNSET)

        tax_rate = cls(
            id=id,
            jurisdiction=jurisdiction,
            category=category,
            rate_bps=rate_bps,
            effective_from=effective_from,
            effective_to=effective_to,
            in_force=in_force,
            source=source,
        )

        tax_rate.additional_properties = d
        return tax_rate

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
