from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.worker_command_result_request_inventory_type_0_components_item import (
        WorkerCommandResultRequestInventoryType0ComponentsItem,
    )


T = TypeVar("T", bound="WorkerCommandResultRequestInventoryType0")


@_attrs_define
class WorkerCommandResultRequestInventoryType0:
    """The document a read-only command produced: the software inventory for `software_inventory`, the pending updates for
    `update_check`, and the local site liveness results for `site_liveness`. A DOCUMENT rather than a result line,
    because `result` is capped at 255 characters on purpose — routing forty components through it would either truncate
    the estate's only version record or repeal that cap for every action. Ignored for any other action: a document
    attached to a restart is a box volunteering something nobody asked for.

        Attributes:
            available_known (bool | Unset): Whether the box's repositories could be READ this run — a fact about the run,
                not about any component. `false` does NOT mean everything is current: a fully up-to-date box and a box whose
                repos were unreachable both report no available versions, so the ingest leaves previously-known offers alone
                rather than blanking them (docs/266, CLAUDE.md 2.44).
            components (list[WorkerCommandResultRequestInventoryType0ComponentsItem] | Unset): One entry per component READ.
                At most 10000 for any document (a box far behind lists every pending package per architecture); a
                `software_inventory` document holds at most 500 (each becomes a row write) and is refused 422 above that. A
                component the box could not read is OMITTED, never sent with an empty version — so an absent entry is ambiguous
                (uninstalled, or unreadable) and the ingest never deletes on absence; the row visibly goes stale instead.
            hosts_total (int | Unset): `site_liveness` only (D40439): how many host names the box serves in all. With the
                length of `results` it says how much of the box one run reached.
            results (list[list[Any]] | Unset): `site_liveness` only: one row per host the box asked on 127.0.0.1 this run,
                as `[host, status, reason]`. `status` is the HTTP status, or `null` when there was no answer (then `reason` says
                why: `timeout`, `refused`, `tls`). Below 500 counts as answering. The engine keeps only this worker's own ACTIVE
                sites on a line that is not probed from outside; any other host in the list changes nothing.
    """

    available_known: bool | Unset = UNSET
    components: list[WorkerCommandResultRequestInventoryType0ComponentsItem] | Unset = UNSET
    hosts_total: int | Unset = UNSET
    results: list[list[Any]] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        available_known = self.available_known

        components: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.components, Unset):
            components = []
            for components_item_data in self.components:
                components_item = components_item_data.to_dict()
                components.append(components_item)

        hosts_total = self.hosts_total

        results: list[list[Any]] | Unset = UNSET
        if not isinstance(self.results, Unset):
            results = []
            for results_item_data in self.results:
                results_item = results_item_data

                results.append(results_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if available_known is not UNSET:
            field_dict["available_known"] = available_known
        if components is not UNSET:
            field_dict["components"] = components
        if hosts_total is not UNSET:
            field_dict["hosts_total"] = hosts_total
        if results is not UNSET:
            field_dict["results"] = results

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.worker_command_result_request_inventory_type_0_components_item import (
            WorkerCommandResultRequestInventoryType0ComponentsItem,  # noqa: PLC0415
        )

        d = dict(src_dict)
        available_known = d.pop("available_known", UNSET)

        _components = d.pop("components", UNSET)
        components: list[WorkerCommandResultRequestInventoryType0ComponentsItem] | Unset = UNSET
        if _components is not UNSET:
            components = []
            for components_item_data in _components:
                components_item = WorkerCommandResultRequestInventoryType0ComponentsItem.from_dict(components_item_data)

                components.append(components_item)

        hosts_total = d.pop("hosts_total", UNSET)

        _results = d.pop("results", UNSET)
        results: list[list[Any]] | Unset = UNSET
        if _results is not UNSET:
            results = []
            for results_item_data in _results:
                results_item = cast(list[Any], results_item_data)

                results.append(results_item)

        worker_command_result_request_inventory_type_0 = cls(
            available_known=available_known,
            components=components,
            hosts_total=hosts_total,
            results=results,
        )

        worker_command_result_request_inventory_type_0.additional_properties = d
        return worker_command_result_request_inventory_type_0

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
