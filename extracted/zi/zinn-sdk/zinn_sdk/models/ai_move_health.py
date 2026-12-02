from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ai_move_health_state import AiMoveHealthState

T = TypeVar("T", bound="AiMoveHealth")


@_attrs_define
class AiMoveHealth:
    """The honest state beside the stage (owner row 1107#24). `on_track`: inside the time the stage normally takes. `slow`:
    past it, still working. `self_healing`: our AI hit a problem of ours and is retrying it on its own (`attempts` so
    far). `with_team`: the AI could not fix it and a person from our migration team has it. `since`: when the move
    entered its current stage.

        Attributes:
            state (AiMoveHealthState):
            since (datetime.datetime):
            attempts (int):
    """

    state: AiMoveHealthState
    since: datetime.datetime
    attempts: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        state = self.state.value

        since = self.since.isoformat()

        attempts = self.attempts

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "state": state,
                "since": since,
                "attempts": attempts,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        state = AiMoveHealthState(d.pop("state"))

        since = datetime.datetime.fromisoformat(d.pop("since"))

        attempts = d.pop("attempts")

        ai_move_health = cls(
            state=state,
            since=since,
            attempts=attempts,
        )

        ai_move_health.additional_properties = d
        return ai_move_health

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
