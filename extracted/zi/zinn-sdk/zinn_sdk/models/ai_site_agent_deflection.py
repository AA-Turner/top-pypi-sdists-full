from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AiSiteAgentDeflection")


@_attrs_define
class AiSiteAgentDeflection:
    """
    Attributes:
        checks (int | None): Pre-ticket checks run in the window. `null` means the ledger could not be read — which is
            not the same as zero and must not render as it.
        tickets_opened (int | None):
        deflected (int | None):
        rate (float | None): `deflected / checks`. `null` when there were no checks to divide — a zero here would claim
            nothing was deflected, which is a different statement.
        fixes_applied (int | None | Unset):
        days (int | Unset):
    """

    checks: int | None
    tickets_opened: int | None
    deflected: int | None
    rate: float | None
    fixes_applied: int | None | Unset = UNSET
    days: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        checks: int | None
        checks = self.checks

        tickets_opened: int | None
        tickets_opened = self.tickets_opened

        deflected: int | None
        deflected = self.deflected

        rate: float | None
        rate = self.rate

        fixes_applied: int | None | Unset
        if isinstance(self.fixes_applied, Unset):
            fixes_applied = UNSET
        else:
            fixes_applied = self.fixes_applied

        days = self.days

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "checks": checks,
                "tickets_opened": tickets_opened,
                "deflected": deflected,
                "rate": rate,
            }
        )
        if fixes_applied is not UNSET:
            field_dict["fixes_applied"] = fixes_applied
        if days is not UNSET:
            field_dict["days"] = days

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_checks(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        checks = _parse_checks(d.pop("checks"))

        def _parse_tickets_opened(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        tickets_opened = _parse_tickets_opened(d.pop("tickets_opened"))

        def _parse_deflected(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        deflected = _parse_deflected(d.pop("deflected"))

        def _parse_rate(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        rate = _parse_rate(d.pop("rate"))

        def _parse_fixes_applied(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        fixes_applied = _parse_fixes_applied(d.pop("fixes_applied", UNSET))

        days = d.pop("days", UNSET)

        ai_site_agent_deflection = cls(
            checks=checks,
            tickets_opened=tickets_opened,
            deflected=deflected,
            rate=rate,
            fixes_applied=fixes_applied,
            days=days,
        )

        ai_site_agent_deflection.additional_properties = d
        return ai_site_agent_deflection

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
