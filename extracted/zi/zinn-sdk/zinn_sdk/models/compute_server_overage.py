from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.compute_server_overage_price_per_tb_type_0 import ComputeServerOveragePricePerTbType0
    from ..models.overage_charge_attempt import OverageChargeAttempt


T = TypeVar("T", bound="ComputeServerOverage")


@_attrs_define
class ComputeServerOverage:
    """What one machine owes for bandwidth beyond its allowance in the current metering period, and what has already been
    charged for it.

        Attributes:
            metering_active (bool | None): Whether the traffic meter runs right now (TRAFFIC-PACKS r8): the live state of
                the `zinn-bandwidth-overage` schedule. `false` while it is on hold, when nothing is metered and no server is
                powered off for traffic; `null` when it could not be read. Traffic is prepaid in every state: nothing is charged
                automatically.
            price_per_tb (ComputeServerOveragePricePerTbType0 | None): ⚖️ Owner decision D73: what one TB beyond the
                included traffic costs THIS customer (their price, never our cost), for a machine on our own cloud — the rate
                the period is pinned to once metering has started, else the one it would be priced at. `null` for a machine on
                another range, or one whose location the ladder does not price (the meter counts that and charges nothing).
            period (str): The **provider's** metering month, `YYYY-MM` in UTC — not the subscription's billing period. The
                provider resets the counter at their month boundary and the two disagree for anyone who bought mid-month.
            overage_gb (float): The highest overage reading seen this period, in gigabytes. A high-water mark, not a sum:
                the provider states the month to date, so adding successive readings would count the same gigabyte once per
                poll.
            accrued_minor (int): What that traffic costs the customer, in minor units of `currency`.
            settled_minor (int): How much of it has actually been **captured**. The gap up to `accrued_minor` is what the
                next threshold charges for.
            currency (str): ISO 4217, or `""` when nothing has been metered this period.
            next_threshold_minor (int | None): The next accrued total at which a charge is raised, or `null` when the
                ladder's rungs are all settled or none is configured.
            hard_ceiling_minor (int | None): The accrued total at which this machine is stopped regardless of payment, or
                `null` before the period has been priced.
            last_known_at (datetime.datetime | None): When a reading was last actually obtained. ⛔ `null` beside a zero
                accrual means we have never had a number this period — **not** that the machine owes nothing. The same
                distinction the usage gauges make between `0` and "the provider did not say".
            charges (list[OverageChargeAttempt]): Every threshold already raised this period, ascending.
    """

    metering_active: bool | None
    price_per_tb: ComputeServerOveragePricePerTbType0 | None
    period: str
    overage_gb: float
    accrued_minor: int
    settled_minor: int
    currency: str
    next_threshold_minor: int | None
    hard_ceiling_minor: int | None
    last_known_at: datetime.datetime | None
    charges: list[OverageChargeAttempt]

    def to_dict(self) -> dict[str, Any]:
        from ..models.compute_server_overage_price_per_tb_type_0 import ComputeServerOveragePricePerTbType0  # noqa: PLC0415

        metering_active: bool | None
        metering_active = self.metering_active

        price_per_tb: dict[str, Any] | None
        if isinstance(self.price_per_tb, ComputeServerOveragePricePerTbType0):
            price_per_tb = self.price_per_tb.to_dict()
        else:
            price_per_tb = self.price_per_tb

        period = self.period

        overage_gb = self.overage_gb

        accrued_minor = self.accrued_minor

        settled_minor = self.settled_minor

        currency = self.currency

        next_threshold_minor: int | None
        next_threshold_minor = self.next_threshold_minor

        hard_ceiling_minor: int | None
        hard_ceiling_minor = self.hard_ceiling_minor

        last_known_at: None | str
        if isinstance(self.last_known_at, datetime.datetime):
            last_known_at = self.last_known_at.isoformat()
        else:
            last_known_at = self.last_known_at

        charges = []
        for charges_item_data in self.charges:
            charges_item = charges_item_data.to_dict()
            charges.append(charges_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "metering_active": metering_active,
                "price_per_tb": price_per_tb,
                "period": period,
                "overage_gb": overage_gb,
                "accrued_minor": accrued_minor,
                "settled_minor": settled_minor,
                "currency": currency,
                "next_threshold_minor": next_threshold_minor,
                "hard_ceiling_minor": hard_ceiling_minor,
                "last_known_at": last_known_at,
                "charges": charges,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.compute_server_overage_price_per_tb_type_0 import ComputeServerOveragePricePerTbType0  # noqa: PLC0415
        from ..models.overage_charge_attempt import OverageChargeAttempt  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_metering_active(data: object) -> bool | None:
            if data is None:
                return data
            return cast(bool | None, data)

        metering_active = _parse_metering_active(d.pop("metering_active"))

        def _parse_price_per_tb(data: object) -> ComputeServerOveragePricePerTbType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                price_per_tb_type_0 = ComputeServerOveragePricePerTbType0.from_dict(data)

                return price_per_tb_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ComputeServerOveragePricePerTbType0 | None, data)

        price_per_tb = _parse_price_per_tb(d.pop("price_per_tb"))

        period = d.pop("period")

        overage_gb = d.pop("overage_gb")

        accrued_minor = d.pop("accrued_minor")

        settled_minor = d.pop("settled_minor")

        currency = d.pop("currency")

        def _parse_next_threshold_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        next_threshold_minor = _parse_next_threshold_minor(d.pop("next_threshold_minor"))

        def _parse_hard_ceiling_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        hard_ceiling_minor = _parse_hard_ceiling_minor(d.pop("hard_ceiling_minor"))

        def _parse_last_known_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_known_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_known_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_known_at = _parse_last_known_at(d.pop("last_known_at"))

        charges = []
        _charges = d.pop("charges")
        for charges_item_data in _charges:
            charges_item = OverageChargeAttempt.from_dict(charges_item_data)

            charges.append(charges_item)

        compute_server_overage = cls(
            metering_active=metering_active,
            price_per_tb=price_per_tb,
            period=period,
            overage_gb=overage_gb,
            accrued_minor=accrued_minor,
            settled_minor=settled_minor,
            currency=currency,
            next_threshold_minor=next_threshold_minor,
            hard_ceiling_minor=hard_ceiling_minor,
            last_known_at=last_known_at,
            charges=charges,
        )

        return compute_server_overage
