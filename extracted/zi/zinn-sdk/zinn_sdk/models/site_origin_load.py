from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.origin_load_state_state import OriginLoadStateState
from ..models.origin_load_state_top_kind import OriginLoadStateTopKind
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.origin_load_cache_bypass import OriginLoadCacheBypass
    from ..models.origin_load_state_slow_by_kind import OriginLoadStateSlowByKind


T = TypeVar("T", bound="SiteOriginLoad")


@_attrs_define
class SiteOriginLoad:
    """
    Attributes:
        state (OriginLoadStateState):
        measured (bool): false = the guard has never found this site over the line.
        slow (int): Requests of 2 s or more in the last 10 minutes.
        requests (int):
        slow_by_kind (OriginLoadStateSlowByKind): Keys: own_jobs, visitor_ajax, admin, translated_paths, pages.
        top_kind (OriginLoadStateTopKind):
        ep_faults (int): PHP entry-process denials (508)
        peak_slow (int):
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        checked_at (datetime.datetime | None):
        blind (bool):
        slow_share (float | None | Unset):
        page_cache_ratio (float | None | Unset):
        edge_hit_ratio (float | None | Unset):
        first_bad_at (datetime.datetime | None | Unset):
        alerted_at (datetime.datetime | None | Unset):
        cleared_at (datetime.datetime | None | Unset):
        last_pass_at (datetime.datetime | None | Unset):
        cache_bypass (None | OriginLoadCacheBypass | Unset): Set while the site is flagged (watching or slow) AND its
            guest pages miss the page cache AND a guest request to its home page was answered with cookies (ORIGINSLOW,
            docs/1110 §4a). null = no such evidence (not measured, or the pages are cached).
    """

    state: OriginLoadStateState
    measured: bool
    slow: int
    requests: int
    slow_by_kind: OriginLoadStateSlowByKind
    top_kind: OriginLoadStateTopKind
    ep_faults: int
    peak_slow: int
    site_id: UUID
    checked_at: datetime.datetime | None
    blind: bool
    slow_share: float | None | Unset = UNSET
    page_cache_ratio: float | None | Unset = UNSET
    edge_hit_ratio: float | None | Unset = UNSET
    first_bad_at: datetime.datetime | None | Unset = UNSET
    alerted_at: datetime.datetime | None | Unset = UNSET
    cleared_at: datetime.datetime | None | Unset = UNSET
    last_pass_at: datetime.datetime | None | Unset = UNSET
    cache_bypass: None | OriginLoadCacheBypass | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.origin_load_cache_bypass import OriginLoadCacheBypass  # noqa: PLC0415

        state = self.state.value

        measured = self.measured

        slow = self.slow

        requests = self.requests

        slow_by_kind = self.slow_by_kind.to_dict()

        top_kind = self.top_kind.value

        ep_faults = self.ep_faults

        peak_slow = self.peak_slow

        site_id = str(self.site_id)

        checked_at: None | str
        if isinstance(self.checked_at, datetime.datetime):
            checked_at = self.checked_at.isoformat()
        else:
            checked_at = self.checked_at

        blind = self.blind

        slow_share: float | None | Unset
        if isinstance(self.slow_share, Unset):
            slow_share = UNSET
        else:
            slow_share = self.slow_share

        page_cache_ratio: float | None | Unset
        if isinstance(self.page_cache_ratio, Unset):
            page_cache_ratio = UNSET
        else:
            page_cache_ratio = self.page_cache_ratio

        edge_hit_ratio: float | None | Unset
        if isinstance(self.edge_hit_ratio, Unset):
            edge_hit_ratio = UNSET
        else:
            edge_hit_ratio = self.edge_hit_ratio

        first_bad_at: None | str | Unset
        if isinstance(self.first_bad_at, Unset):
            first_bad_at = UNSET
        elif isinstance(self.first_bad_at, datetime.datetime):
            first_bad_at = self.first_bad_at.isoformat()
        else:
            first_bad_at = self.first_bad_at

        alerted_at: None | str | Unset
        if isinstance(self.alerted_at, Unset):
            alerted_at = UNSET
        elif isinstance(self.alerted_at, datetime.datetime):
            alerted_at = self.alerted_at.isoformat()
        else:
            alerted_at = self.alerted_at

        cleared_at: None | str | Unset
        if isinstance(self.cleared_at, Unset):
            cleared_at = UNSET
        elif isinstance(self.cleared_at, datetime.datetime):
            cleared_at = self.cleared_at.isoformat()
        else:
            cleared_at = self.cleared_at

        last_pass_at: None | str | Unset
        if isinstance(self.last_pass_at, Unset):
            last_pass_at = UNSET
        elif isinstance(self.last_pass_at, datetime.datetime):
            last_pass_at = self.last_pass_at.isoformat()
        else:
            last_pass_at = self.last_pass_at

        cache_bypass: dict[str, Any] | None | Unset
        if isinstance(self.cache_bypass, Unset):
            cache_bypass = UNSET
        elif isinstance(self.cache_bypass, OriginLoadCacheBypass):
            cache_bypass = self.cache_bypass.to_dict()
        else:
            cache_bypass = self.cache_bypass

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "state": state,
                "measured": measured,
                "slow": slow,
                "requests": requests,
                "slow_by_kind": slow_by_kind,
                "top_kind": top_kind,
                "ep_faults": ep_faults,
                "peak_slow": peak_slow,
                "site_id": site_id,
                "checked_at": checked_at,
                "blind": blind,
            }
        )
        if slow_share is not UNSET:
            field_dict["slow_share"] = slow_share
        if page_cache_ratio is not UNSET:
            field_dict["page_cache_ratio"] = page_cache_ratio
        if edge_hit_ratio is not UNSET:
            field_dict["edge_hit_ratio"] = edge_hit_ratio
        if first_bad_at is not UNSET:
            field_dict["first_bad_at"] = first_bad_at
        if alerted_at is not UNSET:
            field_dict["alerted_at"] = alerted_at
        if cleared_at is not UNSET:
            field_dict["cleared_at"] = cleared_at
        if last_pass_at is not UNSET:
            field_dict["last_pass_at"] = last_pass_at
        if cache_bypass is not UNSET:
            field_dict["cache_bypass"] = cache_bypass

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.origin_load_cache_bypass import OriginLoadCacheBypass  # noqa: PLC0415
        from ..models.origin_load_state_slow_by_kind import OriginLoadStateSlowByKind  # noqa: PLC0415

        d = dict(src_dict)
        state = OriginLoadStateState(d.pop("state"))

        measured = d.pop("measured")

        slow = d.pop("slow")

        requests = d.pop("requests")

        slow_by_kind = OriginLoadStateSlowByKind.from_dict(d.pop("slow_by_kind"))

        top_kind = OriginLoadStateTopKind(d.pop("top_kind"))

        ep_faults = d.pop("ep_faults")

        peak_slow = d.pop("peak_slow")

        site_id = UUID(d.pop("site_id"))

        def _parse_checked_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        checked_at = _parse_checked_at(d.pop("checked_at"))

        blind = d.pop("blind")

        def _parse_slow_share(data: object) -> float | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(float | None | Unset, data)

        slow_share = _parse_slow_share(d.pop("slow_share", UNSET))

        def _parse_page_cache_ratio(data: object) -> float | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(float | None | Unset, data)

        page_cache_ratio = _parse_page_cache_ratio(d.pop("page_cache_ratio", UNSET))

        def _parse_edge_hit_ratio(data: object) -> float | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(float | None | Unset, data)

        edge_hit_ratio = _parse_edge_hit_ratio(d.pop("edge_hit_ratio", UNSET))

        def _parse_first_bad_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                first_bad_at_type_0 = datetime.datetime.fromisoformat(data)

                return first_bad_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        first_bad_at = _parse_first_bad_at(d.pop("first_bad_at", UNSET))

        def _parse_alerted_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                alerted_at_type_0 = datetime.datetime.fromisoformat(data)

                return alerted_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        alerted_at = _parse_alerted_at(d.pop("alerted_at", UNSET))

        def _parse_cleared_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                cleared_at_type_0 = datetime.datetime.fromisoformat(data)

                return cleared_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        cleared_at = _parse_cleared_at(d.pop("cleared_at", UNSET))

        def _parse_last_pass_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_pass_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_pass_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_pass_at = _parse_last_pass_at(d.pop("last_pass_at", UNSET))

        def _parse_cache_bypass(data: object) -> None | OriginLoadCacheBypass | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                cache_bypass_type_0 = OriginLoadCacheBypass.from_dict(data)

                return cache_bypass_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | OriginLoadCacheBypass | Unset, data)

        cache_bypass = _parse_cache_bypass(d.pop("cache_bypass", UNSET))

        site_origin_load = cls(
            state=state,
            measured=measured,
            slow=slow,
            requests=requests,
            slow_by_kind=slow_by_kind,
            top_kind=top_kind,
            ep_faults=ep_faults,
            peak_slow=peak_slow,
            site_id=site_id,
            checked_at=checked_at,
            blind=blind,
            slow_share=slow_share,
            page_cache_ratio=page_cache_ratio,
            edge_hit_ratio=edge_hit_ratio,
            first_bad_at=first_bad_at,
            alerted_at=alerted_at,
            cleared_at=cleared_at,
            last_pass_at=last_pass_at,
            cache_bypass=cache_bypass,
        )

        site_origin_load.additional_properties = d
        return site_origin_load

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
