from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from typing import cast
import datetime






T = TypeVar("T", bound="MemoryRuntime")



@_attrs_define
class MemoryRuntime:
    """ The Go runtime's memory figures, read from `runtime/metrics`.

        Attributes:
            heap_live_bytes (int): The heap the last collection found reachable. Compare the owners against this.
            heap_objects (int): Objects on the heap, live or not yet swept.
            heap_in_use_bytes (int): Heap spans in use: objects plus the space left in those spans.
            heap_free_bytes (int): Heap memory the runtime holds and has not returned to the system.
            heap_released_bytes (int): Heap memory handed back to the system.
            heap_goal_bytes (int): The heap size at which the next collection starts.
            headroom_bytes (int): `heapInUseBytes` less `heapLiveBytes`: garbage waiting for a collection plus span slack.
                The heap holds this much beyond live data.
            stack_bytes (int): Memory used by goroutine and thread stacks.
            other_sys_bytes (int): The rest of what the runtime mapped: its own metadata, profiling and bookkeeping.
            total_sys_bytes (int): Everything the runtime has mapped, released memory included.
            resident_bytes (int): `totalSysBytes` less `heapReleasedBytes`: an upper bound on what the runtime keeps in
                physical memory, to set beside the container's own reading.
            gc_cycles (int): Collections finished since the process started.
            soft_limit_bytes (int): The Go soft memory limit, 0 when there is none.
            last_gc_pause_seconds (float): The stop-the-world time of the latest collection, in seconds.
            last_gc_at (datetime.datetime): When the latest collection finished. The zero time before the first.
            gogc_percent (int): The GC target percentage. Negative when collection by growth is off.
     """

    heap_live_bytes: int
    heap_objects: int
    heap_in_use_bytes: int
    heap_free_bytes: int
    heap_released_bytes: int
    heap_goal_bytes: int
    headroom_bytes: int
    stack_bytes: int
    other_sys_bytes: int
    total_sys_bytes: int
    resident_bytes: int
    gc_cycles: int
    soft_limit_bytes: int
    last_gc_pause_seconds: float
    last_gc_at: datetime.datetime
    gogc_percent: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        heap_live_bytes = self.heap_live_bytes

        heap_objects = self.heap_objects

        heap_in_use_bytes = self.heap_in_use_bytes

        heap_free_bytes = self.heap_free_bytes

        heap_released_bytes = self.heap_released_bytes

        heap_goal_bytes = self.heap_goal_bytes

        headroom_bytes = self.headroom_bytes

        stack_bytes = self.stack_bytes

        other_sys_bytes = self.other_sys_bytes

        total_sys_bytes = self.total_sys_bytes

        resident_bytes = self.resident_bytes

        gc_cycles = self.gc_cycles

        soft_limit_bytes = self.soft_limit_bytes

        last_gc_pause_seconds = self.last_gc_pause_seconds

        last_gc_at = self.last_gc_at.isoformat()

        gogc_percent = self.gogc_percent


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "heapLiveBytes": heap_live_bytes,
            "heapObjects": heap_objects,
            "heapInUseBytes": heap_in_use_bytes,
            "heapFreeBytes": heap_free_bytes,
            "heapReleasedBytes": heap_released_bytes,
            "heapGoalBytes": heap_goal_bytes,
            "headroomBytes": headroom_bytes,
            "stackBytes": stack_bytes,
            "otherSysBytes": other_sys_bytes,
            "totalSysBytes": total_sys_bytes,
            "residentBytes": resident_bytes,
            "gcCycles": gc_cycles,
            "softLimitBytes": soft_limit_bytes,
            "lastGcPauseSeconds": last_gc_pause_seconds,
            "lastGcAt": last_gc_at,
            "gogcPercent": gogc_percent,
        })

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        heap_live_bytes = d.pop("heapLiveBytes")

        heap_objects = d.pop("heapObjects")

        heap_in_use_bytes = d.pop("heapInUseBytes")

        heap_free_bytes = d.pop("heapFreeBytes")

        heap_released_bytes = d.pop("heapReleasedBytes")

        heap_goal_bytes = d.pop("heapGoalBytes")

        headroom_bytes = d.pop("headroomBytes")

        stack_bytes = d.pop("stackBytes")

        other_sys_bytes = d.pop("otherSysBytes")

        total_sys_bytes = d.pop("totalSysBytes")

        resident_bytes = d.pop("residentBytes")

        gc_cycles = d.pop("gcCycles")

        soft_limit_bytes = d.pop("softLimitBytes")

        last_gc_pause_seconds = d.pop("lastGcPauseSeconds")

        last_gc_at = datetime.datetime.fromisoformat(d.pop("lastGcAt"))




        gogc_percent = d.pop("gogcPercent")

        memory_runtime = cls(
            heap_live_bytes=heap_live_bytes,
            heap_objects=heap_objects,
            heap_in_use_bytes=heap_in_use_bytes,
            heap_free_bytes=heap_free_bytes,
            heap_released_bytes=heap_released_bytes,
            heap_goal_bytes=heap_goal_bytes,
            headroom_bytes=headroom_bytes,
            stack_bytes=stack_bytes,
            other_sys_bytes=other_sys_bytes,
            total_sys_bytes=total_sys_bytes,
            resident_bytes=resident_bytes,
            gc_cycles=gc_cycles,
            soft_limit_bytes=soft_limit_bytes,
            last_gc_pause_seconds=last_gc_pause_seconds,
            last_gc_at=last_gc_at,
            gogc_percent=gogc_percent,
        )


        memory_runtime.additional_properties = d
        return memory_runtime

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
