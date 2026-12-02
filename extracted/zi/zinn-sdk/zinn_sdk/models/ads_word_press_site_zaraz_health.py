from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_word_press_site_zaraz_health_short_path_type_1 import AdsWordPressSiteZarazHealthShortPathType1
from ..models.ads_word_press_site_zaraz_health_short_path_type_2_type_1 import (
    AdsWordPressSiteZarazHealthShortPathType2Type1,
)
from ..models.ads_word_press_site_zaraz_health_short_path_type_3_type_1 import (
    AdsWordPressSiteZarazHealthShortPathType3Type1,
)
from ..models.ads_word_press_site_zaraz_health_status import AdsWordPressSiteZarazHealthStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_word_press_site_zaraz_health_paths_type_0 import AdsWordPressSiteZarazHealthPathsType0


T = TypeVar("T", bound="AdsWordPressSiteZarazHealth")


@_attrs_define
class AdsWordPressSiteZarazHealth:
    """Zaraz-sent purchases vs network-credited, per SITE: compared only when the organisation's credit can be attributed
    to this site (it is the only connected WordPress site, enabled site tag and recorded sale host in the window);
    otherwise `cannotAttribute` with `credited` null — never a gap alarm, never a hidden loss. WPPAID: first, each path
    on its own over the last 7 complete UTC days (`paths`; null for a plugin build that reports no per-path counts) —
    the browser path (purchases handed to Zaraz vs Zaraz purchases on order pages, less those withheld for want of
    consent) and the server upload (orders it delivered vs paid orders queued). The ad network de-duplicates the two, so
    its credit alone hides a Zaraz loss; a short path makes the status `pathShort` and `short_path` names it.

        Attributes:
            status (AdsWordPressSiteZarazHealthStatus):
            sent (int | None | Unset):
            credited (int | None | Unset):
            gap_pct (int | None | Unset):
            window_start (datetime.date | Unset):
            window_end (datetime.date | Unset):
            short_path (AdsWordPressSiteZarazHealthShortPathType1 | AdsWordPressSiteZarazHealthShortPathType2Type1 |
                AdsWordPressSiteZarazHealthShortPathType3Type1 | None | Unset):
            paths (AdsWordPressSiteZarazHealthPathsType0 | None | Unset):
    """

    status: AdsWordPressSiteZarazHealthStatus
    sent: int | None | Unset = UNSET
    credited: int | None | Unset = UNSET
    gap_pct: int | None | Unset = UNSET
    window_start: datetime.date | Unset = UNSET
    window_end: datetime.date | Unset = UNSET
    short_path: (
        AdsWordPressSiteZarazHealthShortPathType1
        | AdsWordPressSiteZarazHealthShortPathType2Type1
        | AdsWordPressSiteZarazHealthShortPathType3Type1
        | None
        | Unset
    ) = UNSET
    paths: AdsWordPressSiteZarazHealthPathsType0 | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.ads_word_press_site_zaraz_health_paths_type_0 import AdsWordPressSiteZarazHealthPathsType0  # noqa: PLC0415

        status = self.status.value

        sent: int | None | Unset
        if isinstance(self.sent, Unset):
            sent = UNSET
        else:
            sent = self.sent

        credited: int | None | Unset
        if isinstance(self.credited, Unset):
            credited = UNSET
        else:
            credited = self.credited

        gap_pct: int | None | Unset
        if isinstance(self.gap_pct, Unset):
            gap_pct = UNSET
        else:
            gap_pct = self.gap_pct

        window_start: str | Unset = UNSET
        if not isinstance(self.window_start, Unset):
            window_start = self.window_start.isoformat()

        window_end: str | Unset = UNSET
        if not isinstance(self.window_end, Unset):
            window_end = self.window_end.isoformat()

        short_path: None | str | Unset
        if isinstance(self.short_path, Unset):
            short_path = UNSET
        elif isinstance(self.short_path, AdsWordPressSiteZarazHealthShortPathType1):
            short_path = self.short_path.value
        elif isinstance(self.short_path, AdsWordPressSiteZarazHealthShortPathType2Type1):
            short_path = self.short_path.value
        elif isinstance(self.short_path, AdsWordPressSiteZarazHealthShortPathType3Type1):
            short_path = self.short_path.value
        else:
            short_path = self.short_path

        paths: dict[str, Any] | None | Unset
        if isinstance(self.paths, Unset):
            paths = UNSET
        elif isinstance(self.paths, AdsWordPressSiteZarazHealthPathsType0):
            paths = self.paths.to_dict()
        else:
            paths = self.paths

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "status": status,
            }
        )
        if sent is not UNSET:
            field_dict["sent"] = sent
        if credited is not UNSET:
            field_dict["credited"] = credited
        if gap_pct is not UNSET:
            field_dict["gap_pct"] = gap_pct
        if window_start is not UNSET:
            field_dict["window_start"] = window_start
        if window_end is not UNSET:
            field_dict["window_end"] = window_end
        if short_path is not UNSET:
            field_dict["short_path"] = short_path
        if paths is not UNSET:
            field_dict["paths"] = paths

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_word_press_site_zaraz_health_paths_type_0 import AdsWordPressSiteZarazHealthPathsType0  # noqa: PLC0415

        d = dict(src_dict)
        status = AdsWordPressSiteZarazHealthStatus(d.pop("status"))

        def _parse_sent(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        sent = _parse_sent(d.pop("sent", UNSET))

        def _parse_credited(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        credited = _parse_credited(d.pop("credited", UNSET))

        def _parse_gap_pct(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        gap_pct = _parse_gap_pct(d.pop("gap_pct", UNSET))

        _window_start = d.pop("window_start", UNSET)
        window_start: datetime.date | Unset
        if isinstance(_window_start, Unset):
            window_start = UNSET
        else:
            window_start = datetime.date.fromisoformat(_window_start)

        _window_end = d.pop("window_end", UNSET)
        window_end: datetime.date | Unset
        if isinstance(_window_end, Unset):
            window_end = UNSET
        else:
            window_end = datetime.date.fromisoformat(_window_end)

        def _parse_short_path(
            data: object,
        ) -> (
            AdsWordPressSiteZarazHealthShortPathType1
            | AdsWordPressSiteZarazHealthShortPathType2Type1
            | AdsWordPressSiteZarazHealthShortPathType3Type1
            | None
            | Unset
        ):
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                short_path_type_1 = AdsWordPressSiteZarazHealthShortPathType1(data)

                return short_path_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                short_path_type_2_type_1 = AdsWordPressSiteZarazHealthShortPathType2Type1(data)

                return short_path_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                short_path_type_3_type_1 = AdsWordPressSiteZarazHealthShortPathType3Type1(data)

                return short_path_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                AdsWordPressSiteZarazHealthShortPathType1
                | AdsWordPressSiteZarazHealthShortPathType2Type1
                | AdsWordPressSiteZarazHealthShortPathType3Type1
                | None
                | Unset,
                data,
            )

        short_path = _parse_short_path(d.pop("short_path", UNSET))

        def _parse_paths(data: object) -> AdsWordPressSiteZarazHealthPathsType0 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                paths_type_0 = AdsWordPressSiteZarazHealthPathsType0.from_dict(data)

                return paths_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsWordPressSiteZarazHealthPathsType0 | None | Unset, data)

        paths = _parse_paths(d.pop("paths", UNSET))

        ads_word_press_site_zaraz_health = cls(
            status=status,
            sent=sent,
            credited=credited,
            gap_pct=gap_pct,
            window_start=window_start,
            window_end=window_end,
            short_path=short_path,
            paths=paths,
        )

        ads_word_press_site_zaraz_health.additional_properties = d
        return ads_word_press_site_zaraz_health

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
