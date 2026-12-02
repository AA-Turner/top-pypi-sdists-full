from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="ComputeServerHealth")


@_attrs_define
class ComputeServerHealth:
    """What the machine is made of and how hard it is working, read live from the provider.

    ⛔⛔ **Every usage figure is `null` when the provider did not answer, and it used to be `-1`.** That is **not** zero:
    a gauge that renders an unknown as `0%` tells the customer their machine is idle when the truth is that we could not
    ask. Memory and disk carry both halves of the ratio as byte counts so a screen can state "224 MB of 1 GB" and not
    only a percentage.

    The change from `-1` to `null` closes a collision rather than tidying a style. `-1` is this platform's ratified
    sentinel for **unlimited** (#379) and the entitlement seam treats any negative integer as unlimited, so an
    unreadable gauge was one consumer away from meaning "no ceiling". The convention across every allowance on this API
    is now: **`null` not stated, `-1` unlimited, `>= 0` a real quantity — three states, never two.** Only
    `bandwidth_allowance_gb` can legitimately be `-1`: an allowance may have no ceiling, a measurement cannot.

    There is deliberately **no hostname here**. The provider also states the guest hostname and the physical host it
    runs on; both name our supplier and neither is ever shown to a customer.

        Attributes:
            cores (int): Virtual CPU cores the machine is sold with.
            ram_mb (int): Memory the machine is sold with, in megabytes.
            disk_gb (int): Primary disk the machine is sold with, in gigabytes.
            os_name (str): The provider's own name for the operating system image, or `""`.
            ram_used_bytes (int | None): Memory in use, in bytes. `null` when the provider did not say.
            ram_total_bytes (int | None): Total memory, in bytes. `null` when the provider did not say.
            disk_used_bytes (int | None): Disk in use, in bytes. `null` when the provider did not say.
            disk_total_bytes (int | None): Total disk, in bytes. `null` when the provider did not say.
            cpu_percent (float | None): Processor in use, 0-100. `null` when the provider did not say.

                ⛔ **Normalised to a real percentage at the boundary, on every range.** One provider reports every non-idle CPU
                class summed (it publishes no idle series); another reports a figure summed across cores, which reaches 746 on
                an 8-core machine and 260 on a 4-core one — measured on two live machines of different widths, because one
                machine cannot show the scaling. A client receives 0-100 and never has to know which range it is looking at.
            bandwidth_used_gb (float | None): This month's transfer, in gigabytes. `null` when not stated.
            bandwidth_allowance_gb (float | None): The monthly transfer allowance, in gigabytes. ⭐ **The one field on this
                schema that may be `-1`**, meaning the allowance has no ceiling; `null` means the provider did not state one. A
                client renders three branches, never two — an unlimited allowance shown as "not stated" is a different and wrong
                sentence.
            bandwidth_overage_gb (float | None): Transfer used beyond the allowance this month, in gigabytes, as the
                provider states it — the figure overage charges are computed from. `null` when not stated, and a client must
                render that as "not stated" rather than as `0`: an unknown shown as zero tells the customer they owe nothing
                when we simply could not ask.

                ⛔ It is never `-1`. "Unlimited overage" is not a sentence, and the meter refuses a negative here rather than
                reading it as no ceiling.
            power_state (str): The provider's own word for the machine's state (`running`, `shut off`), verbatim and never
                rounded to a boolean, or `""`.
    """

    cores: int
    ram_mb: int
    disk_gb: int
    os_name: str
    ram_used_bytes: int | None
    ram_total_bytes: int | None
    disk_used_bytes: int | None
    disk_total_bytes: int | None
    cpu_percent: float | None
    bandwidth_used_gb: float | None
    bandwidth_allowance_gb: float | None
    bandwidth_overage_gb: float | None
    power_state: str

    def to_dict(self) -> dict[str, Any]:
        cores = self.cores

        ram_mb = self.ram_mb

        disk_gb = self.disk_gb

        os_name = self.os_name

        ram_used_bytes: int | None
        ram_used_bytes = self.ram_used_bytes

        ram_total_bytes: int | None
        ram_total_bytes = self.ram_total_bytes

        disk_used_bytes: int | None
        disk_used_bytes = self.disk_used_bytes

        disk_total_bytes: int | None
        disk_total_bytes = self.disk_total_bytes

        cpu_percent: float | None
        cpu_percent = self.cpu_percent

        bandwidth_used_gb: float | None
        bandwidth_used_gb = self.bandwidth_used_gb

        bandwidth_allowance_gb: float | None
        bandwidth_allowance_gb = self.bandwidth_allowance_gb

        bandwidth_overage_gb: float | None
        bandwidth_overage_gb = self.bandwidth_overage_gb

        power_state = self.power_state

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "cores": cores,
                "ram_mb": ram_mb,
                "disk_gb": disk_gb,
                "os_name": os_name,
                "ram_used_bytes": ram_used_bytes,
                "ram_total_bytes": ram_total_bytes,
                "disk_used_bytes": disk_used_bytes,
                "disk_total_bytes": disk_total_bytes,
                "cpu_percent": cpu_percent,
                "bandwidth_used_gb": bandwidth_used_gb,
                "bandwidth_allowance_gb": bandwidth_allowance_gb,
                "bandwidth_overage_gb": bandwidth_overage_gb,
                "power_state": power_state,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        cores = d.pop("cores")

        ram_mb = d.pop("ram_mb")

        disk_gb = d.pop("disk_gb")

        os_name = d.pop("os_name")

        def _parse_ram_used_bytes(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        ram_used_bytes = _parse_ram_used_bytes(d.pop("ram_used_bytes"))

        def _parse_ram_total_bytes(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        ram_total_bytes = _parse_ram_total_bytes(d.pop("ram_total_bytes"))

        def _parse_disk_used_bytes(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        disk_used_bytes = _parse_disk_used_bytes(d.pop("disk_used_bytes"))

        def _parse_disk_total_bytes(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        disk_total_bytes = _parse_disk_total_bytes(d.pop("disk_total_bytes"))

        def _parse_cpu_percent(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        cpu_percent = _parse_cpu_percent(d.pop("cpu_percent"))

        def _parse_bandwidth_used_gb(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        bandwidth_used_gb = _parse_bandwidth_used_gb(d.pop("bandwidth_used_gb"))

        def _parse_bandwidth_allowance_gb(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        bandwidth_allowance_gb = _parse_bandwidth_allowance_gb(d.pop("bandwidth_allowance_gb"))

        def _parse_bandwidth_overage_gb(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        bandwidth_overage_gb = _parse_bandwidth_overage_gb(d.pop("bandwidth_overage_gb"))

        power_state = d.pop("power_state")

        compute_server_health = cls(
            cores=cores,
            ram_mb=ram_mb,
            disk_gb=disk_gb,
            os_name=os_name,
            ram_used_bytes=ram_used_bytes,
            ram_total_bytes=ram_total_bytes,
            disk_used_bytes=disk_used_bytes,
            disk_total_bytes=disk_total_bytes,
            cpu_percent=cpu_percent,
            bandwidth_used_gb=bandwidth_used_gb,
            bandwidth_allowance_gb=bandwidth_allowance_gb,
            bandwidth_overage_gb=bandwidth_overage_gb,
            power_state=power_state,
        )

        return compute_server_health
