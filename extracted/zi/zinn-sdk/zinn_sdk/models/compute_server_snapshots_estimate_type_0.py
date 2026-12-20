from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ComputeServerSnapshotsEstimateType0")


@_attrs_define
class ComputeServerSnapshotsEstimateType0:
    """b: the most ONE new snapshot of this machine can cost per month (a snapshot the size of its whole disk), shown in
    the take-a-snapshot confirm before anything is taken. `null` when no figure can be stated right now.

        Attributes:
            price_minor (int): Minor units of price_currency.
            price_currency (str):
    """

    price_minor: int
    price_currency: str

    def to_dict(self) -> dict[str, Any]:
        price_minor = self.price_minor

        price_currency = self.price_currency

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "price_minor": price_minor,
                "price_currency": price_currency,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        price_minor = d.pop("price_minor")

        price_currency = d.pop("price_currency")

        compute_server_snapshots_estimate_type_0 = cls(
            price_minor=price_minor,
            price_currency=price_currency,
        )

        return compute_server_snapshots_estimate_type_0
