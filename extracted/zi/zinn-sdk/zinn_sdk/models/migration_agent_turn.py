from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.migration_agent_turn_actor import MigrationAgentTurnActor

if TYPE_CHECKING:
    from ..models.migration_agent_tool_call import MigrationAgentToolCall


T = TypeVar("T", bound="MigrationAgentTurn")


@_attrs_define
class MigrationAgentTurn:
    """
    Attributes:
        id (UUID):
        actor (MigrationAgentTurnActor): Who spoke. `staff` is a Zinn® operator acting on your behalf.
        body (str):
        tool_calls (list[MigrationAgentToolCall]):
        failure_code (str): Set when the assistant could not answer at all — a machine code, so the screen can say it in
            your own language and link a provider's own status page for an outage. Empty when nothing failed.
        created_at (datetime.datetime):
    """

    id: UUID
    actor: MigrationAgentTurnActor
    body: str
    tool_calls: list[MigrationAgentToolCall]
    failure_code: str
    created_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        actor = self.actor.value

        body = self.body

        tool_calls = []
        for tool_calls_item_data in self.tool_calls:
            tool_calls_item = tool_calls_item_data.to_dict()
            tool_calls.append(tool_calls_item)

        failure_code = self.failure_code

        created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "actor": actor,
                "body": body,
                "tool_calls": tool_calls,
                "failure_code": failure_code,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.migration_agent_tool_call import MigrationAgentToolCall  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        actor = MigrationAgentTurnActor(d.pop("actor"))

        body = d.pop("body")

        tool_calls = []
        _tool_calls = d.pop("tool_calls")
        for tool_calls_item_data in _tool_calls:
            tool_calls_item = MigrationAgentToolCall.from_dict(tool_calls_item_data)

            tool_calls.append(tool_calls_item)

        failure_code = d.pop("failure_code")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        migration_agent_turn = cls(
            id=id,
            actor=actor,
            body=body,
            tool_calls=tool_calls,
            failure_code=failure_code,
            created_at=created_at,
        )

        migration_agent_turn.additional_properties = d
        return migration_agent_turn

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
