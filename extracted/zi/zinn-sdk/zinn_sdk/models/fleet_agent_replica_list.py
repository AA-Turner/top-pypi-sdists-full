from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.fleet_agent_estate_summary import FleetAgentEstateSummary
    from ..models.fleet_agent_replica import FleetAgentReplica
    from ..models.page_meta import PageMeta


T = TypeVar("T", bound="FleetAgentReplicaList")


@_attrs_define
class FleetAgentReplicaList:
    """**Cursor-paginated as of wave 4** (docs/45 §3.8 — no unbounded list endpoint). `page` and `summary` are additive;
    `data` keeps its name, shape and meaning. `summary` is present on the **first** page only — see `FleetServerPage`.

        Attributes:
            data (list[FleetAgentReplica]):
            page (PageMeta):
            summary (FleetAgentEstateSummary | Unset): Estate-wide counts of **our own** agent processes, alongside one page
                of them. `total` minus `live` is not an error state: the reaper deletes on a timer, so it is the backlog of
                processes that have stopped speaking and are about to be removed.
    """

    data: list[FleetAgentReplica]
    page: PageMeta
    summary: FleetAgentEstateSummary | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        page = self.page.to_dict()

        summary: dict[str, Any] | Unset = UNSET
        if not isinstance(self.summary, Unset):
            summary = self.summary.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "page": page,
            }
        )
        if summary is not UNSET:
            field_dict["summary"] = summary

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.fleet_agent_estate_summary import FleetAgentEstateSummary  # noqa: PLC0415
        from ..models.fleet_agent_replica import FleetAgentReplica  # noqa: PLC0415
        from ..models.page_meta import PageMeta  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = FleetAgentReplica.from_dict(data_item_data)

            data.append(data_item)

        page = PageMeta.from_dict(d.pop("page"))

        _summary = d.pop("summary", UNSET)
        summary: FleetAgentEstateSummary | Unset
        if isinstance(_summary, Unset):
            summary = UNSET
        else:
            summary = FleetAgentEstateSummary.from_dict(_summary)

        fleet_agent_replica_list = cls(
            data=data,
            page=page,
            summary=summary,
        )

        fleet_agent_replica_list.additional_properties = d
        return fleet_agent_replica_list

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
