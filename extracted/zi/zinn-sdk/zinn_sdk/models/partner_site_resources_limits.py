from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="PartnerSiteResourcesLimits")


@_attrs_define
class PartnerSiteResourcesLimits:
    """
    Attributes:
        cpu_percent (int): 100 = one core.
        memory_mb (int):
        entry_processes (int):
    """

    cpu_percent: int
    memory_mb: int
    entry_processes: int

    def to_dict(self) -> dict[str, Any]:
        cpu_percent = self.cpu_percent

        memory_mb = self.memory_mb

        entry_processes = self.entry_processes

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "cpu_percent": cpu_percent,
                "memory_mb": memory_mb,
                "entry_processes": entry_processes,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        cpu_percent = d.pop("cpu_percent")

        memory_mb = d.pop("memory_mb")

        entry_processes = d.pop("entry_processes")

        partner_site_resources_limits = cls(
            cpu_percent=cpu_percent,
            memory_mb=memory_mb,
            entry_processes=entry_processes,
        )

        return partner_site_resources_limits
