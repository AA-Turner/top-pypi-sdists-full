from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ComputeUsage")


@_attrs_define
class ComputeUsage:
    """What the account runs now, measured the way `ComputeLimits` bounds it.

    Attributes:
        servers (int):
        vcpus (int):
        monthly_spend_minor (int):
        unmeasured (int): Machines whose size or price could not be read. Reported rather than counted as zero — an
            estate of unmeasurable machines looks exactly like an empty one.
    """

    servers: int
    vcpus: int
    monthly_spend_minor: int
    unmeasured: int

    def to_dict(self) -> dict[str, Any]:
        servers = self.servers

        vcpus = self.vcpus

        monthly_spend_minor = self.monthly_spend_minor

        unmeasured = self.unmeasured

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "servers": servers,
                "vcpus": vcpus,
                "monthly_spend_minor": monthly_spend_minor,
                "unmeasured": unmeasured,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        servers = d.pop("servers")

        vcpus = d.pop("vcpus")

        monthly_spend_minor = d.pop("monthly_spend_minor")

        unmeasured = d.pop("unmeasured")

        compute_usage = cls(
            servers=servers,
            vcpus=vcpus,
            monthly_spend_minor=monthly_spend_minor,
            unmeasured=unmeasured,
        )

        return compute_usage
