from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.cache_fleet_row_state import CacheFleetRowState
from ..models.site_cache_health_problem import SiteCacheHealthProblem
from ..types import UNSET, Unset

T = TypeVar("T", bound="CacheFleetRow")


@_attrs_define
class CacheFleetRow:
    """
    Attributes:
        site_id (UUID):
        fqdn (str):
        state (CacheFleetRowState): `not_reported` = the site has no active Zinn® Cache Pro report (usually: it does not
            run Pro), `problem` = the last report carries problems, `ok` otherwise.
        problems (list[SiteCacheHealthProblem]):
        requests_1h (int):
        hit_ratio_1h (float | None | Unset):
        hit_ratio_24h (float | None | Unset):
        server_hit_ratio (float | None | Unset):
        edge_hit_ratio (float | None | Unset): The site's own Cloudflare zone's cache hit rate over a day; null = not
            measured.
        received_at (datetime.datetime | None | Unset):
    """

    site_id: UUID
    fqdn: str
    state: CacheFleetRowState
    problems: list[SiteCacheHealthProblem]
    requests_1h: int
    hit_ratio_1h: float | None | Unset = UNSET
    hit_ratio_24h: float | None | Unset = UNSET
    server_hit_ratio: float | None | Unset = UNSET
    edge_hit_ratio: float | None | Unset = UNSET
    received_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        fqdn = self.fqdn

        state = self.state.value

        problems = []
        for problems_item_data in self.problems:
            problems_item = problems_item_data.value
            problems.append(problems_item)

        requests_1h = self.requests_1h

        hit_ratio_1h: float | None | Unset
        if isinstance(self.hit_ratio_1h, Unset):
            hit_ratio_1h = UNSET
        else:
            hit_ratio_1h = self.hit_ratio_1h

        hit_ratio_24h: float | None | Unset
        if isinstance(self.hit_ratio_24h, Unset):
            hit_ratio_24h = UNSET
        else:
            hit_ratio_24h = self.hit_ratio_24h

        server_hit_ratio: float | None | Unset
        if isinstance(self.server_hit_ratio, Unset):
            server_hit_ratio = UNSET
        else:
            server_hit_ratio = self.server_hit_ratio

        edge_hit_ratio: float | None | Unset
        if isinstance(self.edge_hit_ratio, Unset):
            edge_hit_ratio = UNSET
        else:
            edge_hit_ratio = self.edge_hit_ratio

        received_at: None | str | Unset
        if isinstance(self.received_at, Unset):
            received_at = UNSET
        elif isinstance(self.received_at, datetime.datetime):
            received_at = self.received_at.isoformat()
        else:
            received_at = self.received_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "fqdn": fqdn,
                "state": state,
                "problems": problems,
                "requests_1h": requests_1h,
            }
        )
        if hit_ratio_1h is not UNSET:
            field_dict["hit_ratio_1h"] = hit_ratio_1h
        if hit_ratio_24h is not UNSET:
            field_dict["hit_ratio_24h"] = hit_ratio_24h
        if server_hit_ratio is not UNSET:
            field_dict["server_hit_ratio"] = server_hit_ratio
        if edge_hit_ratio is not UNSET:
            field_dict["edge_hit_ratio"] = edge_hit_ratio
        if received_at is not UNSET:
            field_dict["received_at"] = received_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        fqdn = d.pop("fqdn")

        state = CacheFleetRowState(d.pop("state"))

        problems = []
        _problems = d.pop("problems")
        for problems_item_data in _problems:
            problems_item = SiteCacheHealthProblem(problems_item_data)

            problems.append(problems_item)

        requests_1h = d.pop("requests_1h")

        def _parse_hit_ratio_1h(data: object) -> float | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(float | None | Unset, data)

        hit_ratio_1h = _parse_hit_ratio_1h(d.pop("hit_ratio_1h", UNSET))

        def _parse_hit_ratio_24h(data: object) -> float | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(float | None | Unset, data)

        hit_ratio_24h = _parse_hit_ratio_24h(d.pop("hit_ratio_24h", UNSET))

        def _parse_server_hit_ratio(data: object) -> float | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(float | None | Unset, data)

        server_hit_ratio = _parse_server_hit_ratio(d.pop("server_hit_ratio", UNSET))

        def _parse_edge_hit_ratio(data: object) -> float | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(float | None | Unset, data)

        edge_hit_ratio = _parse_edge_hit_ratio(d.pop("edge_hit_ratio", UNSET))

        def _parse_received_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                received_at_type_0 = datetime.datetime.fromisoformat(data)

                return received_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        received_at = _parse_received_at(d.pop("received_at", UNSET))

        cache_fleet_row = cls(
            site_id=site_id,
            fqdn=fqdn,
            state=state,
            problems=problems,
            requests_1h=requests_1h,
            hit_ratio_1h=hit_ratio_1h,
            hit_ratio_24h=hit_ratio_24h,
            server_hit_ratio=server_hit_ratio,
            edge_hit_ratio=edge_hit_ratio,
            received_at=received_at,
        )

        cache_fleet_row.additional_properties = d
        return cache_fleet_row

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
