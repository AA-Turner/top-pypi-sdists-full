from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.compute_server_billing_hold import ComputeServerBillingHold
from ..models.compute_server_billing_mode import ComputeServerBillingMode

T = TypeVar("T", bound="ComputeServerBilling")


@_attrs_define
class ComputeServerBilling:
    """How a machine is paid for. `term` machines are charged ahead by a per-machine subscription. `metered` machines are
    charged per started hour from the account balance, at the rate pinned when they were ordered, and a calendar month
    never costs more than `monthly_cap_minor`.

        Attributes:
            mode (ComputeServerBillingMode):
            hourly_rate_minor (None | str): The hourly rate in minor units as a DECIMAL STRING with six places
                (`"0.683562"`). An hour costs a fraction of a cent, which an integer cannot carry and a float would round.
                `null` on a term machine — never a zero that reads as free.
            monthly_cap_minor (int | None): The pinned monthly price, which one calendar month of hours never exceeds.
            currency (str): ISO 4217. The balance the hours are drawn from; on a term machine, read by itself, the currency
                its subscription is held in. Blank in a list of term machines.
            hold (ComputeServerBillingHold): Why the meter stopped the machine, or blank. `funds` lifts within the hour of a
                top-up, `spend_cap` when the limit is raised or the month turns, `standing` when the account is restored.
                Starting a held machine is refused; stopping and deleting it are not.
    """

    mode: ComputeServerBillingMode
    hourly_rate_minor: None | str
    monthly_cap_minor: int | None
    currency: str
    hold: ComputeServerBillingHold

    def to_dict(self) -> dict[str, Any]:
        mode = self.mode.value

        hourly_rate_minor: None | str
        hourly_rate_minor = self.hourly_rate_minor

        monthly_cap_minor: int | None
        monthly_cap_minor = self.monthly_cap_minor

        currency = self.currency

        hold = self.hold.value

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "mode": mode,
                "hourly_rate_minor": hourly_rate_minor,
                "monthly_cap_minor": monthly_cap_minor,
                "currency": currency,
                "hold": hold,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        mode = ComputeServerBillingMode(d.pop("mode"))

        def _parse_hourly_rate_minor(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        hourly_rate_minor = _parse_hourly_rate_minor(d.pop("hourly_rate_minor"))

        def _parse_monthly_cap_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        monthly_cap_minor = _parse_monthly_cap_minor(d.pop("monthly_cap_minor"))

        currency = d.pop("currency")

        hold = ComputeServerBillingHold(d.pop("hold"))

        compute_server_billing = cls(
            mode=mode,
            hourly_rate_minor=hourly_rate_minor,
            monthly_cap_minor=monthly_cap_minor,
            currency=currency,
            hold=hold,
        )

        return compute_server_billing
