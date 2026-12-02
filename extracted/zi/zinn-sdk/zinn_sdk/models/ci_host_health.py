from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ci_host_health_state import CiHostHealthState
from ..types import UNSET, Unset

T = TypeVar("T", bound="CiHostHealth")


@_attrs_define
class CiHostHealth:
    """One CI runner box. ⛔ Every reading is nullable: a box that has not reported has `null` everywhere and `state:
    unknown`, never `0`.

        Attributes:
            hostname (str):  Example: zinn-ci-h7.
            state (CiHostHealthState): `unknown` means the box is on the roster and has not reported inside the freshness
                window. It is an ALARM, not a quiet fourth state — a box that has run out of inodes may be unable to do anything
                at all, and its silence is what a dying box looks like. `retired` is the opposite shape (D20300): the box has NO
                runner registered any more AND its last report is stale — it has left the fleet (deleted and replaced), is kept
                visible because its report row is the only record it left, and is not expected to report.
            reasons (list[str]): Stable machine-readable slugs the console translates — `inodes_critical`, `inodes_high`,
                `disk_critical`, `disk_high`, `janitor_not_running`, `janitor_never_ran`, `janitor_silent`,
                `janitor_exit_nonzero`, `memory_overcommit`, `never_reported`, `report_stale`. ⛔ Slugs rather than sentences: an
                English reason string from the engine would be an untranslatable string on a screen that ships in two locales.
            disk_pct (int | None | Unset):
            inode_pct (int | None | Unset): The number the incident was. Read it before `disk_pct`, not after — a box can be
                at 3% disk and 100% inodes and fail every job that lands on it.
            disk_used_bytes (int | None | Unset):
            disk_total_bytes (int | None | Unset):
            inodes_used (int | None | Unset):
            inodes_total (int | None | Unset):
            docker_volumes (int | None | Unset): The leading indicator. One anonymous Postgres volume per `python` job,
                never pruned, is what consumed 14.4M of 14.8M inodes.
            janitor_state (str | Unset): `zinn-ci-janitor.timer`'s systemd `ActiveState`, or `absent` when the unit does not
                exist. Read from systemd rather than from the heartbeat file the janitor writes: a dead janitor leaves a file
                that still parses, and a box with no free inodes may be unable to write one at all.
            janitor_last_run_at (datetime.datetime | None | Unset):
            janitor_last_exit (int | None | Unset): 0 clean, 1 still >=80% after a full clean, 2 still >=90%.
            mem_throttle_events (int | None | Unset): cgroup `memory.events:high` summed across the box's runner slots — a
                monotonic counter since boot. Take `rate()`: throttling is bursty, so any instantaneous reading is 0 almost
                always. `null` when no slot's cgroup could be read, which is NOT the same as no throttling. ⛔ Free memory cannot
                substitute for this: the ceiling is per SLOT (7G) while the boxes have 31G, so one measured at 25.9G free was
                carrying 1.17M lifetime reclaim events.
            mem_throttled_slots (int | None | Unset): Slots that contributed to `mem_throttle_events`, so a per-slot rate
                has a denominator. `null` rather than 0 — zero slots would divide to infinity.
            mem_total_mb (int | None | Unset): The box's REAL `MemTotal` in MB — the kernel's figure, which is ~4.6% below
                Hetzner's advertised size. Sizing a memory reserve from the advertised number is the defect this group of fields
                exists to report: it left a cx53 617 MB for the whole OS against a measured `system.slice` anon peak of 874 MB,
                on 14 of 36 boxes, for weeks.
            mem_slice_max_mb (int | None | Unset): The LIVE `memory.max` on `zinn-runners.slice`. `mem_total_mb` minus this
                is the OS reserve. Read from the kernel rather than from the unit file, because the apply path moves the ceiling
                with `set-property --runtime` and deliberately leaves the file behind — so the two legitimately disagree and
                only the kernel binds.
            mem_slot_high_mb (int | None | Unset): The LARGEST per-slot `memory.high`. `mem_throttled_slots x` this is the
                soft ceiling the box has promised; where it exceeds the slice ceiling, throttling cannot engage before the hard
                cap.
            mem_slot_anon_max_mb (int | None | Unset): The busiest slot's ANONYMOUS memory. ⛔ Not `memory.peak`, which
                equals the ceiling on every busy slot because page cache counts toward `memory.current` and is reclaimed at the
                boundary. These boxes have no swap, so anon cannot be reclaimed at all and is the whole story.
            mem_system_slice_anon_mb (int | None | Unset): `system.slice` anonymous memory — what the OS reserve actually
                has to cover. Includes the job's service containers, which live in `/system.slice/docker-<id>.scope` and OUTSIDE
                the slot budget entirely.
            mem_plan_ok (bool | None | Unset): `true` the live cgroup ceilings pass `scripts/ci-slot-memory.py --audit`,
                `false` they do not, **`null` the box could not be audited at all** — the reporter is older than v3, the audit
                script is missing, or a cgroup was unreadable. ⛔ Three states, and collapsing the third is the whole failure:
                `null → true` is how this class of defect survives a second time, and `null → false` paints the fleet red during
                a reporter rollout.
            mem_plan_problems (str | Unset): What `audit()` said is wrong, joined with `;`, empty when sound or unaudited.
                English diagnostic detail from the box, rendered beside the translated `memory_overcommit` reason slug rather
                than instead of it.
            load1 (float | None | Unset): 1-minute load average. Uninterpretable without `cores`: 6.4 is idle on 16 cores
                and desperate on 2.
            cores (int | None | Unset):
            reboot_pending_epoch (int | None | Unset): Unix time the box's reboot-required flag appeared, `0` when none is
                pending, `null` when the box did not say (D40436).
            janitor_age_seconds (int | None | Unset):
            reported_at (datetime.datetime | None | Unset):
            report_age_seconds (int | None | Unset): Measured on OUR clock, so a box with a skewed clock cannot bank
                freshness.
            runners_total (int | Unset):
            runners_online (int | Unset):
            runners_busy (int | Unset):
    """

    hostname: str
    state: CiHostHealthState
    reasons: list[str]
    disk_pct: int | None | Unset = UNSET
    inode_pct: int | None | Unset = UNSET
    disk_used_bytes: int | None | Unset = UNSET
    disk_total_bytes: int | None | Unset = UNSET
    inodes_used: int | None | Unset = UNSET
    inodes_total: int | None | Unset = UNSET
    docker_volumes: int | None | Unset = UNSET
    janitor_state: str | Unset = UNSET
    janitor_last_run_at: datetime.datetime | None | Unset = UNSET
    janitor_last_exit: int | None | Unset = UNSET
    mem_throttle_events: int | None | Unset = UNSET
    mem_throttled_slots: int | None | Unset = UNSET
    mem_total_mb: int | None | Unset = UNSET
    mem_slice_max_mb: int | None | Unset = UNSET
    mem_slot_high_mb: int | None | Unset = UNSET
    mem_slot_anon_max_mb: int | None | Unset = UNSET
    mem_system_slice_anon_mb: int | None | Unset = UNSET
    mem_plan_ok: bool | None | Unset = UNSET
    mem_plan_problems: str | Unset = UNSET
    load1: float | None | Unset = UNSET
    cores: int | None | Unset = UNSET
    reboot_pending_epoch: int | None | Unset = UNSET
    janitor_age_seconds: int | None | Unset = UNSET
    reported_at: datetime.datetime | None | Unset = UNSET
    report_age_seconds: int | None | Unset = UNSET
    runners_total: int | Unset = UNSET
    runners_online: int | Unset = UNSET
    runners_busy: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        hostname = self.hostname

        state = self.state.value

        reasons = self.reasons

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

        janitor_last_run_at: None | str | Unset
        if isinstance(self.janitor_last_run_at, Unset):
            janitor_last_run_at = UNSET
        elif isinstance(self.janitor_last_run_at, datetime.datetime):
            janitor_last_run_at = self.janitor_last_run_at.isoformat()
        else:
            janitor_last_run_at = self.janitor_last_run_at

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

        mem_plan_ok: bool | None | Unset
        if isinstance(self.mem_plan_ok, Unset):
            mem_plan_ok = UNSET
        else:
            mem_plan_ok = self.mem_plan_ok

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

        janitor_age_seconds: int | None | Unset
        if isinstance(self.janitor_age_seconds, Unset):
            janitor_age_seconds = UNSET
        else:
            janitor_age_seconds = self.janitor_age_seconds

        reported_at: None | str | Unset
        if isinstance(self.reported_at, Unset):
            reported_at = UNSET
        elif isinstance(self.reported_at, datetime.datetime):
            reported_at = self.reported_at.isoformat()
        else:
            reported_at = self.reported_at

        report_age_seconds: int | None | Unset
        if isinstance(self.report_age_seconds, Unset):
            report_age_seconds = UNSET
        else:
            report_age_seconds = self.report_age_seconds

        runners_total = self.runners_total

        runners_online = self.runners_online

        runners_busy = self.runners_busy

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "hostname": hostname,
                "state": state,
                "reasons": reasons,
            }
        )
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
        if janitor_last_run_at is not UNSET:
            field_dict["janitor_last_run_at"] = janitor_last_run_at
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
        if janitor_age_seconds is not UNSET:
            field_dict["janitor_age_seconds"] = janitor_age_seconds
        if reported_at is not UNSET:
            field_dict["reported_at"] = reported_at
        if report_age_seconds is not UNSET:
            field_dict["report_age_seconds"] = report_age_seconds
        if runners_total is not UNSET:
            field_dict["runners_total"] = runners_total
        if runners_online is not UNSET:
            field_dict["runners_online"] = runners_online
        if runners_busy is not UNSET:
            field_dict["runners_busy"] = runners_busy

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        hostname = d.pop("hostname")

        state = CiHostHealthState(d.pop("state"))

        reasons = cast(list[str], d.pop("reasons"))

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

        def _parse_janitor_last_run_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                janitor_last_run_at_type_0 = datetime.datetime.fromisoformat(data)

                return janitor_last_run_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        janitor_last_run_at = _parse_janitor_last_run_at(d.pop("janitor_last_run_at", UNSET))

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

        def _parse_mem_plan_ok(data: object) -> bool | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(bool | None | Unset, data)

        mem_plan_ok = _parse_mem_plan_ok(d.pop("mem_plan_ok", UNSET))

        mem_plan_problems = d.pop("mem_plan_problems", UNSET)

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

        def _parse_janitor_age_seconds(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        janitor_age_seconds = _parse_janitor_age_seconds(d.pop("janitor_age_seconds", UNSET))

        def _parse_reported_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reported_at_type_0 = datetime.datetime.fromisoformat(data)

                return reported_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        reported_at = _parse_reported_at(d.pop("reported_at", UNSET))

        def _parse_report_age_seconds(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        report_age_seconds = _parse_report_age_seconds(d.pop("report_age_seconds", UNSET))

        runners_total = d.pop("runners_total", UNSET)

        runners_online = d.pop("runners_online", UNSET)

        runners_busy = d.pop("runners_busy", UNSET)

        ci_host_health = cls(
            hostname=hostname,
            state=state,
            reasons=reasons,
            disk_pct=disk_pct,
            inode_pct=inode_pct,
            disk_used_bytes=disk_used_bytes,
            disk_total_bytes=disk_total_bytes,
            inodes_used=inodes_used,
            inodes_total=inodes_total,
            docker_volumes=docker_volumes,
            janitor_state=janitor_state,
            janitor_last_run_at=janitor_last_run_at,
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
            janitor_age_seconds=janitor_age_seconds,
            reported_at=reported_at,
            report_age_seconds=report_age_seconds,
            runners_total=runners_total,
            runners_online=runners_online,
            runners_busy=runners_busy,
        )

        ci_host_health.additional_properties = d
        return ci_host_health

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
