from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SecuritySummary")


@_attrs_define
class SecuritySummary:
    """Counts over **every** site on the platform, not over the returned page. `suspended` counts only sites this ladder
    suspended.

        Attributes:
            infected (int):
            scanning (int):
            clean (int): Sites **scanned and found clean** — a completed scan is required. A never-scanned site is counted
                in `unscanned`, never here.
            unscanned (int): Sites carrying no verdict at all (`last_scan_at` is null). Reported separately because "we
                looked and it is fine" and "nobody has looked" are different facts, and counting the second as the first told
                staff the estate was healthier than it was.

                It is a QUEUE DEPTH and not a fault: a site created twenty minutes ago legitimately has no verdict yet and the
                rotation puts it at the front, so on a live estate this is rarely zero. Use `overdue_unscanned` for the promise.
            overdue_unscanned (int): Sites held **longer than the daily scan promise** with no verdict at all - 24 hours,
                the owner's ruling of 2026-08-27, shared with the `zinn_malware_sites_never_scanned` gauge rather than restated.

                This is the field that can honestly be asserted against zero, and it is why it exists: `unscanned == 0` is
                unachievable by design, and something was asserting it as proof this capability worked - so a subsystem
                answering `200` on every endpoint was reported as broken because one site was eleven minutes old. A non-zero
                here means a customer is not getting what they pay for.
            suspended (int):
    """

    infected: int
    scanning: int
    clean: int
    unscanned: int
    overdue_unscanned: int
    suspended: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        infected = self.infected

        scanning = self.scanning

        clean = self.clean

        unscanned = self.unscanned

        overdue_unscanned = self.overdue_unscanned

        suspended = self.suspended

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "infected": infected,
                "scanning": scanning,
                "clean": clean,
                "unscanned": unscanned,
                "overdue_unscanned": overdue_unscanned,
                "suspended": suspended,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        infected = d.pop("infected")

        scanning = d.pop("scanning")

        clean = d.pop("clean")

        unscanned = d.pop("unscanned")

        overdue_unscanned = d.pop("overdue_unscanned")

        suspended = d.pop("suspended")

        security_summary = cls(
            infected=infected,
            scanning=scanning,
            clean=clean,
            unscanned=unscanned,
            overdue_unscanned=overdue_unscanned,
            suspended=suspended,
        )

        security_summary.additional_properties = d
        return security_summary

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
