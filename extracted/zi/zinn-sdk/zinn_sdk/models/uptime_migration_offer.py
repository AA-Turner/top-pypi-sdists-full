from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.uptime_migration_offer_reason import UptimeMigrationOfferReason
from ..types import UNSET, Unset

T = TypeVar("T", bound="UptimeMigrationOffer")


@_attrs_define
class UptimeMigrationOffer:
    """Present only when the address measured badly enough, for long enough, and is NOT already hosted with us. ⛔ It
    carries **numbers and a reason code, never a rendered sentence**: the client composes the copy from its own
    catalogue, because a sentence built server-side would be English in a UI shipped in 58 languages.

        Attributes:
            reason (UptimeMigrationOfferReason):
            checks (int): Checks made in the window — what makes the claim checkable.
            failures (int | Unset):
            uptime_percent (float | None | Unset):
            average_response_ms (int | None | Unset):
    """

    reason: UptimeMigrationOfferReason
    checks: int
    failures: int | Unset = UNSET
    uptime_percent: float | None | Unset = UNSET
    average_response_ms: int | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        reason = self.reason.value

        checks = self.checks

        failures = self.failures

        uptime_percent: float | None | Unset
        if isinstance(self.uptime_percent, Unset):
            uptime_percent = UNSET
        else:
            uptime_percent = self.uptime_percent

        average_response_ms: int | None | Unset
        if isinstance(self.average_response_ms, Unset):
            average_response_ms = UNSET
        else:
            average_response_ms = self.average_response_ms

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "reason": reason,
                "checks": checks,
            }
        )
        if failures is not UNSET:
            field_dict["failures"] = failures
        if uptime_percent is not UNSET:
            field_dict["uptime_percent"] = uptime_percent
        if average_response_ms is not UNSET:
            field_dict["average_response_ms"] = average_response_ms

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        reason = UptimeMigrationOfferReason(d.pop("reason"))

        checks = d.pop("checks")

        failures = d.pop("failures", UNSET)

        def _parse_uptime_percent(data: object) -> float | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(float | None | Unset, data)

        uptime_percent = _parse_uptime_percent(d.pop("uptime_percent", UNSET))

        def _parse_average_response_ms(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        average_response_ms = _parse_average_response_ms(d.pop("average_response_ms", UNSET))

        uptime_migration_offer = cls(
            reason=reason,
            checks=checks,
            failures=failures,
            uptime_percent=uptime_percent,
            average_response_ms=average_response_ms,
        )

        uptime_migration_offer.additional_properties = d
        return uptime_migration_offer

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
