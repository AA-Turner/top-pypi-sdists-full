from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="ComputeResizeQuote")


@_attrs_define
class ComputeResizeQuote:
    """What a resize would cost, as the provider stated it. ⛔ `amount` is the provider's own **string**, unparsed, and
    there is deliberately **no currency field**: inventing one to fit a money type would put a number in front of a
    customer in the wrong currency (§2.8).

        Attributes:
            spec (str): The size the figure is for. ⛔⛔ An opaque `sz-…` id on a customer response (SUPPLYCHK: a supplier's
                machine code names the supplier, and server suppliers are never shown to customers).
            plan_code (str): The plan quoted, on an own-account range. `""` on the resold range.
            price_minor (int | None): ⛔ D24975 (W43-48). OUR price for the plan, in minor units, in the machine's own data
                centre at its own cadence. On an own-account range this is the only figure; `amount` and `detail` are blank,
                because the provider's figure there is our cost. `null` on the resold range.
            currency (str): ISO currency of `price_minor`, or `""`.
            interval (str): `monthly` or `annual` — the machine's billing cadence — or `""`.
            amount (str): The provider's figure, verbatim. Rendered as the provider stated it and labelled as the provider's
                estimate, never reformatted.
            detail (str): Whatever else the provider said about the change, or `""`. Blank is common and is not an error.
    """

    spec: str
    plan_code: str
    price_minor: int | None
    currency: str
    interval: str
    amount: str
    detail: str

    def to_dict(self) -> dict[str, Any]:
        spec = self.spec

        plan_code = self.plan_code

        price_minor: int | None
        price_minor = self.price_minor

        currency = self.currency

        interval = self.interval

        amount = self.amount

        detail = self.detail

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "spec": spec,
                "plan_code": plan_code,
                "price_minor": price_minor,
                "currency": currency,
                "interval": interval,
                "amount": amount,
                "detail": detail,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        spec = d.pop("spec")

        plan_code = d.pop("plan_code")

        def _parse_price_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        price_minor = _parse_price_minor(d.pop("price_minor"))

        currency = d.pop("currency")

        interval = d.pop("interval")

        amount = d.pop("amount")

        detail = d.pop("detail")

        compute_resize_quote = cls(
            spec=spec,
            plan_code=plan_code,
            price_minor=price_minor,
            currency=currency,
            interval=interval,
            amount=amount,
            detail=detail,
        )

        return compute_resize_quote
