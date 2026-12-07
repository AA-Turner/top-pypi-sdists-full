from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.running_timer import RunningTimer


T = TypeVar("T", bound="RunningTimerEnvelope")


@_attrs_define
class RunningTimerEnvelope:
    """
    Attributes:
        timer (None | RunningTimer):
    """

    timer: None | RunningTimer

    def to_dict(self) -> dict[str, Any]:
        from ..models.running_timer import RunningTimer  # noqa: PLC0415

        timer: dict[str, Any] | None
        if isinstance(self.timer, RunningTimer):
            timer = self.timer.to_dict()
        else:
            timer = self.timer

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "timer": timer,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.running_timer import RunningTimer  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_timer(data: object) -> None | RunningTimer:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                timer_type_1 = RunningTimer.from_dict(data)

                return timer_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | RunningTimer, data)

        timer = _parse_timer(d.pop("timer"))

        running_timer_envelope = cls(
            timer=timer,
        )

        return running_timer_envelope
