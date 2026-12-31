from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.worker_host_component import WorkerHostComponent
    from ..models.worker_host_panel import WorkerHostPanel


T = TypeVar("T", bound="WorkerHostReport")


@_attrs_define
class WorkerHostReport:
    """One heartbeat's observed host state.

    Attributes:
        cpu_pct (int | None | Unset): Null means "could not measure", which is a real answer and deliberately not
            reported as zero — a box whose /proc read failed is not a box with no load.
        mem_pct (int | None | Unset):
        disk_pct (int | None | Unset):
        disk_total_mb (int | None | Unset): Size of the root disk in MiB, as the machine states it.
        disk_used_mb (int | None | Unset): Used on the root disk in MiB, system included.
        components (list[WorkerHostComponent] | Unset):
        panels (list[WorkerHostPanel] | Unset):
    """

    cpu_pct: int | None | Unset = UNSET
    mem_pct: int | None | Unset = UNSET
    disk_pct: int | None | Unset = UNSET
    disk_total_mb: int | None | Unset = UNSET
    disk_used_mb: int | None | Unset = UNSET
    components: list[WorkerHostComponent] | Unset = UNSET
    panels: list[WorkerHostPanel] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        cpu_pct: int | None | Unset
        if isinstance(self.cpu_pct, Unset):
            cpu_pct = UNSET
        else:
            cpu_pct = self.cpu_pct

        mem_pct: int | None | Unset
        if isinstance(self.mem_pct, Unset):
            mem_pct = UNSET
        else:
            mem_pct = self.mem_pct

        disk_pct: int | None | Unset
        if isinstance(self.disk_pct, Unset):
            disk_pct = UNSET
        else:
            disk_pct = self.disk_pct

        disk_total_mb: int | None | Unset
        if isinstance(self.disk_total_mb, Unset):
            disk_total_mb = UNSET
        else:
            disk_total_mb = self.disk_total_mb

        disk_used_mb: int | None | Unset
        if isinstance(self.disk_used_mb, Unset):
            disk_used_mb = UNSET
        else:
            disk_used_mb = self.disk_used_mb

        components: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.components, Unset):
            components = []
            for components_item_data in self.components:
                components_item = components_item_data.to_dict()
                components.append(components_item)

        panels: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.panels, Unset):
            panels = []
            for panels_item_data in self.panels:
                panels_item = panels_item_data.to_dict()
                panels.append(panels_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if cpu_pct is not UNSET:
            field_dict["cpu_pct"] = cpu_pct
        if mem_pct is not UNSET:
            field_dict["mem_pct"] = mem_pct
        if disk_pct is not UNSET:
            field_dict["disk_pct"] = disk_pct
        if disk_total_mb is not UNSET:
            field_dict["disk_total_mb"] = disk_total_mb
        if disk_used_mb is not UNSET:
            field_dict["disk_used_mb"] = disk_used_mb
        if components is not UNSET:
            field_dict["components"] = components
        if panels is not UNSET:
            field_dict["panels"] = panels

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.worker_host_component import WorkerHostComponent  # noqa: PLC0415
        from ..models.worker_host_panel import WorkerHostPanel  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_cpu_pct(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        cpu_pct = _parse_cpu_pct(d.pop("cpu_pct", UNSET))

        def _parse_mem_pct(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        mem_pct = _parse_mem_pct(d.pop("mem_pct", UNSET))

        def _parse_disk_pct(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        disk_pct = _parse_disk_pct(d.pop("disk_pct", UNSET))

        def _parse_disk_total_mb(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        disk_total_mb = _parse_disk_total_mb(d.pop("disk_total_mb", UNSET))

        def _parse_disk_used_mb(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        disk_used_mb = _parse_disk_used_mb(d.pop("disk_used_mb", UNSET))

        _components = d.pop("components", UNSET)
        components: list[WorkerHostComponent] | Unset = UNSET
        if _components is not UNSET:
            components = []
            for components_item_data in _components:
                components_item = WorkerHostComponent.from_dict(components_item_data)

                components.append(components_item)

        _panels = d.pop("panels", UNSET)
        panels: list[WorkerHostPanel] | Unset = UNSET
        if _panels is not UNSET:
            panels = []
            for panels_item_data in _panels:
                panels_item = WorkerHostPanel.from_dict(panels_item_data)

                panels.append(panels_item)

        worker_host_report = cls(
            cpu_pct=cpu_pct,
            mem_pct=mem_pct,
            disk_pct=disk_pct,
            disk_total_mb=disk_total_mb,
            disk_used_mb=disk_used_mb,
            components=components,
            panels=panels,
        )

        worker_host_report.additional_properties = d
        return worker_host_report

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
