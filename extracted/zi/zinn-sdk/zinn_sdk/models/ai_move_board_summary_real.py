from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AiMoveBoardSummaryReal")


@_attrs_define
class AiMoveBoardSummaryReal:
    """
    Attributes:
        total (int):
        done (int):
        cancelled (int):
        open_ (int):
        done_rate_pct (float | None): done / (done + cancelled) x 100, one decimal; null when no real move has finished
            yet.
    """

    total: int
    done: int
    cancelled: int
    open_: int
    done_rate_pct: float | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        total = self.total

        done = self.done

        cancelled = self.cancelled

        open_ = self.open_

        done_rate_pct: float | None
        done_rate_pct = self.done_rate_pct

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "total": total,
                "done": done,
                "cancelled": cancelled,
                "open": open_,
                "done_rate_pct": done_rate_pct,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        total = d.pop("total")

        done = d.pop("done")

        cancelled = d.pop("cancelled")

        open_ = d.pop("open")

        def _parse_done_rate_pct(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        done_rate_pct = _parse_done_rate_pct(d.pop("done_rate_pct"))

        ai_move_board_summary_real = cls(
            total=total,
            done=done,
            cancelled=cancelled,
            open_=open_,
            done_rate_pct=done_rate_pct,
        )

        ai_move_board_summary_real.additional_properties = d
        return ai_move_board_summary_real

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
