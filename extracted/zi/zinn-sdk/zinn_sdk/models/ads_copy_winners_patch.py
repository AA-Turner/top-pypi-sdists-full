from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.ads_copy_winners_patch_mode import AdsCopyWinnersPatchMode
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsCopyWinnersPatch")


@_attrs_define
class AdsCopyWinnersPatch:
    """
    Attributes:
        on (bool | Unset):
        mode (AdsCopyWinnersPatchMode | Unset):
        min_clicks (int | None | Unset):
        min_conversions (int | None | Unset):
        confidence_pct (int | None | Unset):
        lookback_days (int | None | Unset):
    """

    on: bool | Unset = UNSET
    mode: AdsCopyWinnersPatchMode | Unset = UNSET
    min_clicks: int | None | Unset = UNSET
    min_conversions: int | None | Unset = UNSET
    confidence_pct: int | None | Unset = UNSET
    lookback_days: int | None | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        on = self.on

        mode: str | Unset = UNSET
        if not isinstance(self.mode, Unset):
            mode = self.mode.value

        min_clicks: int | None | Unset
        if isinstance(self.min_clicks, Unset):
            min_clicks = UNSET
        else:
            min_clicks = self.min_clicks

        min_conversions: int | None | Unset
        if isinstance(self.min_conversions, Unset):
            min_conversions = UNSET
        else:
            min_conversions = self.min_conversions

        confidence_pct: int | None | Unset
        if isinstance(self.confidence_pct, Unset):
            confidence_pct = UNSET
        else:
            confidence_pct = self.confidence_pct

        lookback_days: int | None | Unset
        if isinstance(self.lookback_days, Unset):
            lookback_days = UNSET
        else:
            lookback_days = self.lookback_days

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if on is not UNSET:
            field_dict["on"] = on
        if mode is not UNSET:
            field_dict["mode"] = mode
        if min_clicks is not UNSET:
            field_dict["min_clicks"] = min_clicks
        if min_conversions is not UNSET:
            field_dict["min_conversions"] = min_conversions
        if confidence_pct is not UNSET:
            field_dict["confidence_pct"] = confidence_pct
        if lookback_days is not UNSET:
            field_dict["lookback_days"] = lookback_days

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        on = d.pop("on", UNSET)

        _mode = d.pop("mode", UNSET)
        mode: AdsCopyWinnersPatchMode | Unset
        if isinstance(_mode, Unset):
            mode = UNSET
        else:
            mode = AdsCopyWinnersPatchMode(_mode)

        def _parse_min_clicks(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        min_clicks = _parse_min_clicks(d.pop("min_clicks", UNSET))

        def _parse_min_conversions(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        min_conversions = _parse_min_conversions(d.pop("min_conversions", UNSET))

        def _parse_confidence_pct(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        confidence_pct = _parse_confidence_pct(d.pop("confidence_pct", UNSET))

        def _parse_lookback_days(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        lookback_days = _parse_lookback_days(d.pop("lookback_days", UNSET))

        ads_copy_winners_patch = cls(
            on=on,
            mode=mode,
            min_clicks=min_clicks,
            min_conversions=min_conversions,
            confidence_pct=confidence_pct,
            lookback_days=lookback_days,
        )

        return ads_copy_winners_patch
