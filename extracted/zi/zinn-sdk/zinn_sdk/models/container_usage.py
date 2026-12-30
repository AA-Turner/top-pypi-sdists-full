from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.container_usage_meter import ContainerUsageMeter
    from ..models.container_usage_meters import ContainerUsageMeters


T = TypeVar("T", bound="ContainerUsage")


@_attrs_define
class ContainerUsage:
    """
    Attributes:
        period (datetime.date): First day of the UTC month.
        sampled_at (datetime.datetime | None):
        bytes_in (int):
        egress_bytes (int): Bytes the app's pods transmitted this month, whoever opened the connection (the bandwidth
            meter is the larger of this and bytes_out).
        throttled (bool): True when a free app near its bandwidth allowance runs with its outbound speed limited.
        meters (ContainerUsageMeters):
        memory (ContainerUsageMeter | None | Unset): Memory the app needed over the last two days, of what its plan
            includes (of 1 GB for a free app allowed to use that much); null while not known (awake for less than a day).
    """

    period: datetime.date
    sampled_at: datetime.datetime | None
    bytes_in: int
    egress_bytes: int
    throttled: bool
    meters: ContainerUsageMeters
    memory: ContainerUsageMeter | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.container_usage_meter import ContainerUsageMeter  # noqa: PLC0415

        period = self.period.isoformat()

        sampled_at: None | str
        if isinstance(self.sampled_at, datetime.datetime):
            sampled_at = self.sampled_at.isoformat()
        else:
            sampled_at = self.sampled_at

        bytes_in = self.bytes_in

        egress_bytes = self.egress_bytes

        throttled = self.throttled

        meters = self.meters.to_dict()

        memory: dict[str, Any] | None | Unset
        if isinstance(self.memory, Unset):
            memory = UNSET
        elif isinstance(self.memory, ContainerUsageMeter):
            memory = self.memory.to_dict()
        else:
            memory = self.memory

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "period": period,
                "sampled_at": sampled_at,
                "bytes_in": bytes_in,
                "egress_bytes": egress_bytes,
                "throttled": throttled,
                "meters": meters,
            }
        )
        if memory is not UNSET:
            field_dict["memory"] = memory

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.container_usage_meter import ContainerUsageMeter  # noqa: PLC0415
        from ..models.container_usage_meters import ContainerUsageMeters  # noqa: PLC0415

        d = dict(src_dict)
        period = datetime.date.fromisoformat(d.pop("period"))

        def _parse_sampled_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                sampled_at_type_0 = datetime.datetime.fromisoformat(data)

                return sampled_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        sampled_at = _parse_sampled_at(d.pop("sampled_at"))

        bytes_in = d.pop("bytes_in")

        egress_bytes = d.pop("egress_bytes")

        throttled = d.pop("throttled")

        meters = ContainerUsageMeters.from_dict(d.pop("meters"))

        def _parse_memory(data: object) -> ContainerUsageMeter | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                memory_type_0 = ContainerUsageMeter.from_dict(data)

                return memory_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ContainerUsageMeter | None | Unset, data)

        memory = _parse_memory(d.pop("memory", UNSET))

        container_usage = cls(
            period=period,
            sampled_at=sampled_at,
            bytes_in=bytes_in,
            egress_bytes=egress_bytes,
            throttled=throttled,
            meters=meters,
            memory=memory,
        )

        container_usage.additional_properties = d
        return container_usage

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
