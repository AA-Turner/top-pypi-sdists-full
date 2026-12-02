from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="ReportTrialGuestBody")


@_attrs_define
class ReportTrialGuestBody:
    """
    Attributes:
        cpu_percent (int): Whole-machine CPU busy percent over the last sample interval.
        cores (int | Unset):
        pool_connections (int | Unset): ESTABLISHED TCP connections whose remote port is a common mining-pool port. Sent
            as 0 by a machine not paid for by the trial credit (DAY-0466).
        memory_used_percent (int | None | Unset): DAY-0466 graph reading: memory in use (total less available), 0-100.
            `null` or absent = not measured this time, drawn as a gap.
        disk_used_percent (int | None | Unset): DAY-0466 graph reading, the root filesystem's used share, 0-100.
        network_in_bps (int | None | Unset): DAY-0466 graph reading, bytes per second received since the previous report
            (`null` on the first report and after a counter reset).
        network_out_bps (int | None | Unset):
        disk_read_bps (int | None | Unset):
        disk_write_bps (int | None | Unset):
    """

    cpu_percent: int
    cores: int | Unset = UNSET
    pool_connections: int | Unset = UNSET
    memory_used_percent: int | None | Unset = UNSET
    disk_used_percent: int | None | Unset = UNSET
    network_in_bps: int | None | Unset = UNSET
    network_out_bps: int | None | Unset = UNSET
    disk_read_bps: int | None | Unset = UNSET
    disk_write_bps: int | None | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        cpu_percent = self.cpu_percent

        cores = self.cores

        pool_connections = self.pool_connections

        memory_used_percent: int | None | Unset
        if isinstance(self.memory_used_percent, Unset):
            memory_used_percent = UNSET
        else:
            memory_used_percent = self.memory_used_percent

        disk_used_percent: int | None | Unset
        if isinstance(self.disk_used_percent, Unset):
            disk_used_percent = UNSET
        else:
            disk_used_percent = self.disk_used_percent

        network_in_bps: int | None | Unset
        if isinstance(self.network_in_bps, Unset):
            network_in_bps = UNSET
        else:
            network_in_bps = self.network_in_bps

        network_out_bps: int | None | Unset
        if isinstance(self.network_out_bps, Unset):
            network_out_bps = UNSET
        else:
            network_out_bps = self.network_out_bps

        disk_read_bps: int | None | Unset
        if isinstance(self.disk_read_bps, Unset):
            disk_read_bps = UNSET
        else:
            disk_read_bps = self.disk_read_bps

        disk_write_bps: int | None | Unset
        if isinstance(self.disk_write_bps, Unset):
            disk_write_bps = UNSET
        else:
            disk_write_bps = self.disk_write_bps

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "cpu_percent": cpu_percent,
            }
        )
        if cores is not UNSET:
            field_dict["cores"] = cores
        if pool_connections is not UNSET:
            field_dict["pool_connections"] = pool_connections
        if memory_used_percent is not UNSET:
            field_dict["memory_used_percent"] = memory_used_percent
        if disk_used_percent is not UNSET:
            field_dict["disk_used_percent"] = disk_used_percent
        if network_in_bps is not UNSET:
            field_dict["network_in_bps"] = network_in_bps
        if network_out_bps is not UNSET:
            field_dict["network_out_bps"] = network_out_bps
        if disk_read_bps is not UNSET:
            field_dict["disk_read_bps"] = disk_read_bps
        if disk_write_bps is not UNSET:
            field_dict["disk_write_bps"] = disk_write_bps

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        cpu_percent = d.pop("cpu_percent")

        cores = d.pop("cores", UNSET)

        pool_connections = d.pop("pool_connections", UNSET)

        def _parse_memory_used_percent(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        memory_used_percent = _parse_memory_used_percent(d.pop("memory_used_percent", UNSET))

        def _parse_disk_used_percent(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        disk_used_percent = _parse_disk_used_percent(d.pop("disk_used_percent", UNSET))

        def _parse_network_in_bps(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        network_in_bps = _parse_network_in_bps(d.pop("network_in_bps", UNSET))

        def _parse_network_out_bps(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        network_out_bps = _parse_network_out_bps(d.pop("network_out_bps", UNSET))

        def _parse_disk_read_bps(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        disk_read_bps = _parse_disk_read_bps(d.pop("disk_read_bps", UNSET))

        def _parse_disk_write_bps(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        disk_write_bps = _parse_disk_write_bps(d.pop("disk_write_bps", UNSET))

        report_trial_guest_body = cls(
            cpu_percent=cpu_percent,
            cores=cores,
            pool_connections=pool_connections,
            memory_used_percent=memory_used_percent,
            disk_used_percent=disk_used_percent,
            network_in_bps=network_in_bps,
            network_out_bps=network_out_bps,
            disk_read_bps=disk_read_bps,
            disk_write_bps=disk_write_bps,
        )

        return report_trial_guest_body
