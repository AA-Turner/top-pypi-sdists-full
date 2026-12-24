from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ConnectedServerWholeMoveCounts")


@_attrs_define
class ConnectedServerWholeMoveCounts:
    """
    Attributes:
        pending (int):
        moving (int):
        done (int):
        held (int):
        total (int):
    """

    pending: int
    moving: int
    done: int
    held: int
    total: int

    def to_dict(self) -> dict[str, Any]:
        pending = self.pending

        moving = self.moving

        done = self.done

        held = self.held

        total = self.total

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "pending": pending,
                "moving": moving,
                "done": done,
                "held": held,
                "total": total,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        pending = d.pop("pending")

        moving = d.pop("moving")

        done = d.pop("done")

        held = d.pop("held")

        total = d.pop("total")

        connected_server_whole_move_counts = cls(
            pending=pending,
            moving=moving,
            done=done,
            held=held,
            total=total,
        )

        return connected_server_whole_move_counts
