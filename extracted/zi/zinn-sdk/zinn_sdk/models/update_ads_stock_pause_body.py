from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="UpdateAdsStockPauseBody")


@_attrs_define
class UpdateAdsStockPauseBody:
    """
    Attributes:
        stock_pause_auto (bool | Unset):
        stock_pause_hold_minutes (int | Unset):
        stock_resume_hold_minutes (int | Unset):
        reset (bool | Unset):
    """

    stock_pause_auto: bool | Unset = UNSET
    stock_pause_hold_minutes: int | Unset = UNSET
    stock_resume_hold_minutes: int | Unset = UNSET
    reset: bool | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        stock_pause_auto = self.stock_pause_auto

        stock_pause_hold_minutes = self.stock_pause_hold_minutes

        stock_resume_hold_minutes = self.stock_resume_hold_minutes

        reset = self.reset

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if stock_pause_auto is not UNSET:
            field_dict["stock_pause_auto"] = stock_pause_auto
        if stock_pause_hold_minutes is not UNSET:
            field_dict["stock_pause_hold_minutes"] = stock_pause_hold_minutes
        if stock_resume_hold_minutes is not UNSET:
            field_dict["stock_resume_hold_minutes"] = stock_resume_hold_minutes
        if reset is not UNSET:
            field_dict["reset"] = reset

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        stock_pause_auto = d.pop("stock_pause_auto", UNSET)

        stock_pause_hold_minutes = d.pop("stock_pause_hold_minutes", UNSET)

        stock_resume_hold_minutes = d.pop("stock_resume_hold_minutes", UNSET)

        reset = d.pop("reset", UNSET)

        update_ads_stock_pause_body = cls(
            stock_pause_auto=stock_pause_auto,
            stock_pause_hold_minutes=stock_pause_hold_minutes,
            stock_resume_hold_minutes=stock_resume_hold_minutes,
            reset=reset,
        )

        return update_ads_stock_pause_body
