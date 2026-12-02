from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="OverageRate")


@_attrs_define
class OverageRate:
    """What one gigabyte over the allowance costs **us** on one provider, in millionths of a minor unit of the ladder's
    currency.

    The scale is not decoration. £0.09/GB (one provider) and £0.12/GB (another) are a third apart, and a real reading is
    fractional — 12.5 GB at £0.09 is 112.5 pence. Held as a whole minor unit the rate would round per gigabyte, and the
    rounding error is where the margin between the two providers goes. `9000000` is £0.09/GB; `8500000` is £0.085/GB and
    loses nothing.

    ⛔ This is a **cost** figure and is served only to staff.

        Attributes:
            provider (str): Our provider id (`20i`, `aws`, `gcp`) as `ComputeServer.provider` records it. A provider with no
                rate here is metered and charged nothing, so the meter refuses and counts it rather than pricing its traffic at
                zero.
            per_gb_micros (int): Millionths of one minor unit, per gigabyte.
    """

    provider: str
    per_gb_micros: int

    def to_dict(self) -> dict[str, Any]:
        provider = self.provider

        per_gb_micros = self.per_gb_micros

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "provider": provider,
                "per_gb_micros": per_gb_micros,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        provider = d.pop("provider")

        per_gb_micros = d.pop("per_gb_micros")

        overage_rate = cls(
            provider=provider,
            per_gb_micros=per_gb_micros,
        )

        return overage_rate
