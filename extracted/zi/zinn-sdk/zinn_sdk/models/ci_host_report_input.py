from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="CiHostReportInput")


@_attrs_define
class CiHostReportInput:
    """⛔ Every number is nullable on purpose. The reporter sends `null` for a field it could not read, and the engine
    stores `null` — never `0`, which is what a healthy box looks like.

        Attributes:
            hostname (str):  Example: zinn-ci-h7.
            reporter_version (str | Unset):
            disk_pct (int | None | Unset):
            inode_pct (int | None | Unset):
            disk_used_bytes (int | None | Unset):
            disk_total_bytes (int | None | Unset):
            inodes_used (int | None | Unset):
            inodes_total (int | None | Unset):
            docker_volumes (int | None | Unset):
            janitor_state (str | Unset):
            janitor_last_run_epoch (int | None | Unset): UNIX seconds. `0` means the unit has never completed and is stored
                as null.
            janitor_last_exit (int | None | Unset):
            mem_throttle_events (int | None | Unset): cgroup `memory.events:high` summed across the runner slots, monotonic
                since boot. `null` when no slot's cgroup was readable — never 0, which would report "no throttling" for a box
                that could not be measured.
            mem_throttled_slots (int | None | Unset):
            mem_total_mb (int | None | Unset):
            mem_slice_max_mb (int | None | Unset): The LIVE `memory.max` on `zinn-runners.slice`, in MB, read from the
                kernel rather than from the unit file — the apply path moves it with `set-property --runtime` and leaves the
                file behind, so only the kernel binds.
            mem_slot_high_mb (int | None | Unset):
            mem_slot_anon_max_mb (int | None | Unset): The busiest slot's ANONYMOUS memory. ⛔ Deliberately not
                `memory.peak`, which equals the ceiling on every busy slot and therefore means nothing.
            mem_system_slice_anon_mb (int | None | Unset):
            mem_plan_ok (int | None | Unset): `1` the box's live ceilings pass `ci-slot-memory.py --audit`, `0` they do not,
                **`null` the box could not be audited**. ⛔ An integer rather than a boolean because the producer is a shell
                script whose "unknown" convention is an empty string serialised as `null`; the engine accepts both spellings and
                refuses to coerce anything else — a door that guesses would be inventing a pass for a box nobody measured, on an
                endpoint reachable from the internet.
            mem_plan_problems (None | str | Unset): What `audit()` said is wrong, joined with `;`. Truncated to 500 chars.
            load1 (float | None | Unset):
            cores (int | None | Unset):
            reboot_pending_epoch (int | None | Unset): Unix time the box's reboot-required flag appeared, `0` when no reboot
                is pending. Omit or send `null` when the box cannot tell: unknown is stored as unknown, never as `0` (D40436).
    """

    hostname: str
    reporter_version: str | Unset = UNSET
    disk_pct: int | None | Unset = UNSET
    inode_pct: int | None | Unset = UNSET
    disk_used_bytes: int | None | Unset = UNSET
    disk_total_bytes: int | None | Unset = UNSET
    inodes_used: int | None | Unset = UNSET
    inodes_total: int | None | Unset = UNSET
    docker_volumes: int | None | Unset = UNSET
    janitor_state: str | Unset = UNSET
    janitor_last_run_epoch: int | None | Unset = UNSET
    janitor_last_exit: int | None | Unset = UNSET
    mem_throttle_events: int | None | Unset = UNSET
    mem_throttled_slots: int | None | Unset = UNSET
    mem_total_mb: int | None | Unset = UNSET
    mem_slice_max_mb: int | None | Unset = UNSET
    mem_slot_high_mb: int | None | Unset = UNSET
    mem_slot_anon_max_mb: int | None | Unset = UNSET
    mem_system_slice_anon_mb: int | None | Unset = UNSET
    mem_plan_ok: int | None | Unset = UNSET
    mem_plan_problems: None | str | Unset = UNSET
    load1: float | None | Unset = UNSET
    cores: int | None | Unset = UNSET
    reboot_pending_epoch: int | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        hostname = self.hostname

        reporter_version = self.reporter_version

        disk_pct: int | None | Unset
        if isinstance(self.disk_pct, Unset):
            disk_pct = UNSET
        else:
            disk_pct = self.disk_pct

        inode_pct: int | None | Unset
        if isinstance(self.inode_pct, Unset):
            inode_pct = UNSET
        else:
            inode_pct = self.inode_pct

        disk_used_bytes: int | None | Unset
        if isinstance(self.disk_used_bytes, Unset):
            disk_used_bytes = UNSET
        else:
            disk_used_bytes = self.disk_used_bytes

        disk_total_bytes: int | None | Unset
        if isinstance(self.disk_total_bytes, Unset):
            disk_total_bytes = UNSET
        else:
            disk_total_bytes = self.disk_total_bytes

        inodes_used: int | None | Unset
        if isinstance(self.inodes_used, Unset):
            inodes_used = UNSET
        else:
            inodes_used = self.inodes_used

        inodes_total: int | None | Unset
        if isinstance(self.inodes_total, Unset):
            inodes_total = UNSET
        else:
            inodes_total = self.inodes_total

        docker_volumes: int | None | Unset
        if isinstance(self.docker_volumes, Unset):
            docker_volumes = UNSET
        else:
            docker_volumes = self.docker_volumes

        janitor_state = self.janitor_state

        janitor_last_run_epoch: int | None | Unset
        if isinstance(self.janitor_last_run_epoch, Unset):
            janitor_last_run_epoch = UNSET
        else:
            janitor_last_run_epoch = self.janitor_last_run_epoch

        janitor_last_exit: int | None | Unset
        if isinstance(self.janitor_last_exit, Unset):
            janitor_last_exit = UNSET
        else:
            janitor_last_exit = self.janitor_last_exit

        mem_throttle_events: int | None | Unset
        if isinstance(self.mem_throttle_events, Unset):
            mem_throttle_events = UNSET
        else:
            mem_throttle_events = self.mem_throttle_events

        mem_throttled_slots: int | None | Unset
        if isinstance(self.mem_throttled_slots, Unset):
            mem_throttled_slots = UNSET
        else:
            mem_throttled_slots = self.mem_throttled_slots

        mem_total_mb: int | None | Unset
        if isinstance(self.mem_total_mb, Unset):
            mem_total_mb = UNSET
        else:
            mem_total_mb = self.mem_total_mb

        mem_slice_max_mb: int | None | Unset
        if isinstance(self.mem_slice_max_mb, Unset):
            mem_slice_max_mb = UNSET
        else:
            mem_slice_max_mb = self.mem_slice_max_mb

        mem_slot_high_mb: int | None | Unset
        if isinstance(self.mem_slot_high_mb, Unset):
            mem_slot_high_mb = UNSET
        else:
            mem_slot_high_mb = self.mem_slot_high_mb

        mem_slot_anon_max_mb: int | None | Unset
        if isinstance(self.mem_slot_anon_max_mb, Unset):
            mem_slot_anon_max_mb = UNSET
        else:
            mem_slot_anon_max_mb = self.mem_slot_anon_max_mb

        mem_system_slice_anon_mb: int | None | Unset
        if isinstance(self.mem_system_slice_anon_mb, Unset):
            mem_system_slice_anon_mb = UNSET
        else:
            mem_system_slice_anon_mb = self.mem_system_slice_anon_mb

        mem_plan_ok: int | None | Unset
        if isinstance(self.mem_plan_ok, Unset):
            mem_plan_ok = UNSET
        else:
            mem_plan_ok = self.mem_plan_ok

        mem_plan_problems: None | str | Unset
        if isinstance(self.mem_plan_problems, Unset):
            mem_plan_problems = UNSET
        else:
            mem_plan_problems = self.mem_plan_problems

        load1: float | None | Unset
        if isinstance(self.load1, Unset):
            load1 = UNSET
        else:
            load1 = self.load1

        cores: int | None | Unset
        if isinstance(self.cores, Unset):
            cores = UNSET
        else:
            cores = self.cores

        reboot_pending_epoch: int | None | Unset
        if isinstance(self.reboot_pending_epoch, Unset):
            reboot_pending_epoch = UNSET
        else:
            reboot_pending_epoch = self.reboot_pending_epoch

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "hostname": hostname,
            }
        )
        if reporter_version is not UNSET:
            field_dict["reporter_version"] = reporter_version
        if disk_pct is not UNSET:
            field_dict["disk_pct"] = disk_pct
        if inode_pct is not UNSET:
            field_dict["inode_pct"] = inode_pct
        if disk_used_bytes is not UNSET:
            field_dict["disk_used_bytes"] = disk_used_bytes
        if disk_total_bytes is not UNSET:
            field_dict["disk_total_bytes"] = disk_total_bytes
        if inodes_used is not UNSET:
            field_dict["inodes_used"] = inodes_used
        if inodes_total is not UNSET:
            field_dict["inodes_total"] = inodes_total
        if docker_volumes is not UNSET:
            field_dict["docker_volumes"] = docker_volumes
        if janitor_state is not UNSET:
            field_dict["janitor_state"] = janitor_state
        if janitor_last_run_epoch is not UNSET:
            field_dict["janitor_last_run_epoch"] = janitor_last_run_epoch
        if janitor_last_exit is not UNSET:
            field_dict["janitor_last_exit"] = janitor_last_exit
        if mem_throttle_events is not UNSET:
            field_dict["mem_throttle_events"] = mem_throttle_events
        if mem_throttled_slots is not UNSET:
            field_dict["mem_throttled_slots"] = mem_throttled_slots
        if mem_total_mb is not UNSET:
            field_dict["mem_total_mb"] = mem_total_mb
        if mem_slice_max_mb is not UNSET:
            field_dict["mem_slice_max_mb"] = mem_slice_max_mb
        if mem_slot_high_mb is not UNSET:
            field_dict["mem_slot_high_mb"] = mem_slot_high_mb
        if mem_slot_anon_max_mb is not UNSET:
            field_dict["mem_slot_anon_max_mb"] = mem_slot_anon_max_mb
        if mem_system_slice_anon_mb is not UNSET:
            field_dict["mem_system_slice_anon_mb"] = mem_system_slice_anon_mb
        if mem_plan_ok is not UNSET:
            field_dict["mem_plan_ok"] = mem_plan_ok
        if mem_plan_problems is not UNSET:
            field_dict["mem_plan_problems"] = mem_plan_problems
        if load1 is not UNSET:
            field_dict["load1"] = load1
        if cores is not UNSET:
            field_dict["cores"] = cores
        if reboot_pending_epoch is not UNSET:
            field_dict["reboot_pending_epoch"] = reboot_pending_epoch

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        hostname = d.pop("hostname")

        reporter_version = d.pop("reporter_version", UNSET)

        def _parse_disk_pct(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        disk_pct = _parse_disk_pct(d.pop("disk_pct", UNSET))

        def _parse_inode_pct(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        inode_pct = _parse_inode_pct(d.pop("inode_pct", UNSET))

        def _parse_disk_used_bytes(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        disk_used_bytes = _parse_disk_used_bytes(d.pop("disk_used_bytes", UNSET))

        def _parse_disk_total_bytes(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        disk_total_bytes = _parse_disk_total_bytes(d.pop("disk_total_bytes", UNSET))

        def _parse_inodes_used(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        inodes_used = _parse_inodes_used(d.pop("inodes_used", UNSET))

        def _parse_inodes_total(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        inodes_total = _parse_inodes_total(d.pop("inodes_total", UNSET))

        def _parse_docker_volumes(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        docker_volumes = _parse_docker_volumes(d.pop("docker_volumes", UNSET))

        janitor_state = d.pop("janitor_state", UNSET)

        def _parse_janitor_last_run_epoch(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        janitor_last_run_epoch = _parse_janitor_last_run_epoch(d.pop("janitor_last_run_epoch", UNSET))

        def _parse_janitor_last_exit(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        janitor_last_exit = _parse_janitor_last_exit(d.pop("janitor_last_exit", UNSET))

        def _parse_mem_throttle_events(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        mem_throttle_events = _parse_mem_throttle_events(d.pop("mem_throttle_events", UNSET))

        def _parse_mem_throttled_slots(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        mem_throttled_slots = _parse_mem_throttled_slots(d.pop("mem_throttled_slots", UNSET))

        def _parse_mem_total_mb(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        mem_total_mb = _parse_mem_total_mb(d.pop("mem_total_mb", UNSET))

        def _parse_mem_slice_max_mb(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        mem_slice_max_mb = _parse_mem_slice_max_mb(d.pop("mem_slice_max_mb", UNSET))

        def _parse_mem_slot_high_mb(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        mem_slot_high_mb = _parse_mem_slot_high_mb(d.pop("mem_slot_high_mb", UNSET))

        def _parse_mem_slot_anon_max_mb(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        mem_slot_anon_max_mb = _parse_mem_slot_anon_max_mb(d.pop("mem_slot_anon_max_mb", UNSET))

        def _parse_mem_system_slice_anon_mb(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        mem_system_slice_anon_mb = _parse_mem_system_slice_anon_mb(d.pop("mem_system_slice_anon_mb", UNSET))

        def _parse_mem_plan_ok(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        mem_plan_ok = _parse_mem_plan_ok(d.pop("mem_plan_ok", UNSET))

        def _parse_mem_plan_problems(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        mem_plan_problems = _parse_mem_plan_problems(d.pop("mem_plan_problems", UNSET))

        def _parse_load1(data: object) -> float | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(float | None | Unset, data)

        load1 = _parse_load1(d.pop("load1", UNSET))

        def _parse_cores(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        cores = _parse_cores(d.pop("cores", UNSET))

        def _parse_reboot_pending_epoch(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        reboot_pending_epoch = _parse_reboot_pending_epoch(d.pop("reboot_pending_epoch", UNSET))

        ci_host_report_input = cls(
            hostname=hostname,
            reporter_version=reporter_version,
            disk_pct=disk_pct,
            inode_pct=inode_pct,
            disk_used_bytes=disk_used_bytes,
            disk_total_bytes=disk_total_bytes,
            inodes_used=inodes_used,
            inodes_total=inodes_total,
            docker_volumes=docker_volumes,
            janitor_state=janitor_state,
            janitor_last_run_epoch=janitor_last_run_epoch,
            janitor_last_exit=janitor_last_exit,
            mem_throttle_events=mem_throttle_events,
            mem_throttled_slots=mem_throttled_slots,
            mem_total_mb=mem_total_mb,
            mem_slice_max_mb=mem_slice_max_mb,
            mem_slot_high_mb=mem_slot_high_mb,
            mem_slot_anon_max_mb=mem_slot_anon_max_mb,
            mem_system_slice_anon_mb=mem_system_slice_anon_mb,
            mem_plan_ok=mem_plan_ok,
            mem_plan_problems=mem_plan_problems,
            load1=load1,
            cores=cores,
            reboot_pending_epoch=reboot_pending_epoch,
        )

        ci_host_report_input.additional_properties = d
        return ci_host_report_input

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
