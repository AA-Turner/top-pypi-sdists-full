from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.overage_rate import OverageRate


T = TypeVar("T", bound="PublishOverageLadderVersionBody")


@_attrs_define
class PublishOverageLadderVersionBody:
    """
    Attributes:
        thresholds_minor (list[int]): The running accrued totals a charge is raised at, ascending, in minor units of the
            ladder's currency. Strictly ascending: they are a running total, so a lower rung firing after a higher one would
            collect the same money twice.
        hard_ceiling_minor (int): At or above the top rung. Crossing it suspends the machine.
        poll_interval_minutes (int): How often each machine is metered. Bounded at both ends: slower than the maximum
            and a rung caps nothing, faster than the minimum and fleet metering exhausts the shared provider rate limit that
            provisioning needs.
        rates (list[OverageRate]):
        reason (str): Why the ladder is changing. Stored on the version row.
        extension_min_successes (int | Unset):  Default: 2.
        extension_failure_lookback_hours (int | Unset):  Default: 72.
    """

    thresholds_minor: list[int]
    hard_ceiling_minor: int
    poll_interval_minutes: int
    rates: list[OverageRate]
    reason: str
    extension_min_successes: int | Unset = 2
    extension_failure_lookback_hours: int | Unset = 72
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        thresholds_minor = self.thresholds_minor

        hard_ceiling_minor = self.hard_ceiling_minor

        poll_interval_minutes = self.poll_interval_minutes

        rates = []
        for rates_item_data in self.rates:
            rates_item = rates_item_data.to_dict()
            rates.append(rates_item)

        reason = self.reason

        extension_min_successes = self.extension_min_successes

        extension_failure_lookback_hours = self.extension_failure_lookback_hours

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "thresholds_minor": thresholds_minor,
                "hard_ceiling_minor": hard_ceiling_minor,
                "poll_interval_minutes": poll_interval_minutes,
                "rates": rates,
                "reason": reason,
            }
        )
        if extension_min_successes is not UNSET:
            field_dict["extension_min_successes"] = extension_min_successes
        if extension_failure_lookback_hours is not UNSET:
            field_dict["extension_failure_lookback_hours"] = extension_failure_lookback_hours

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.overage_rate import OverageRate  # noqa: PLC0415

        d = dict(src_dict)
        thresholds_minor = cast(list[int], d.pop("thresholds_minor"))

        hard_ceiling_minor = d.pop("hard_ceiling_minor")

        poll_interval_minutes = d.pop("poll_interval_minutes")

        rates = []
        _rates = d.pop("rates")
        for rates_item_data in _rates:
            rates_item = OverageRate.from_dict(rates_item_data)

            rates.append(rates_item)

        reason = d.pop("reason")

        extension_min_successes = d.pop("extension_min_successes", UNSET)

        extension_failure_lookback_hours = d.pop("extension_failure_lookback_hours", UNSET)

        publish_overage_ladder_version_body = cls(
            thresholds_minor=thresholds_minor,
            hard_ceiling_minor=hard_ceiling_minor,
            poll_interval_minutes=poll_interval_minutes,
            rates=rates,
            reason=reason,
            extension_min_successes=extension_min_successes,
            extension_failure_lookback_hours=extension_failure_lookback_hours,
        )

        publish_overage_ladder_version_body.additional_properties = d
        return publish_overage_ladder_version_body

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
