from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="AdminComputeLimits")


@_attrs_define
class AdminComputeLimits:
    """
    Attributes:
        max_servers (int | None):
        max_vcpus (int | None):
        max_monthly_spend_minor (int | None):
        note (str):
    """

    max_servers: int | None
    max_vcpus: int | None
    max_monthly_spend_minor: int | None
    note: str

    def to_dict(self) -> dict[str, Any]:
        max_servers: int | None
        max_servers = self.max_servers

        max_vcpus: int | None
        max_vcpus = self.max_vcpus

        max_monthly_spend_minor: int | None
        max_monthly_spend_minor = self.max_monthly_spend_minor

        note = self.note

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "max_servers": max_servers,
                "max_vcpus": max_vcpus,
                "max_monthly_spend_minor": max_monthly_spend_minor,
                "note": note,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_max_servers(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        max_servers = _parse_max_servers(d.pop("max_servers"))

        def _parse_max_vcpus(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        max_vcpus = _parse_max_vcpus(d.pop("max_vcpus"))

        def _parse_max_monthly_spend_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        max_monthly_spend_minor = _parse_max_monthly_spend_minor(d.pop("max_monthly_spend_minor"))

        note = d.pop("note")

        admin_compute_limits = cls(
            max_servers=max_servers,
            max_vcpus=max_vcpus,
            max_monthly_spend_minor=max_monthly_spend_minor,
            note=note,
        )

        return admin_compute_limits
