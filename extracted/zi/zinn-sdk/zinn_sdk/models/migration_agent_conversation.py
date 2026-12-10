from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.migration_agent_conversation_move_state import MigrationAgentConversationMoveState
from ..models.migration_agent_conversation_opened_by import MigrationAgentConversationOpenedBy

T = TypeVar("T", bound="MigrationAgentConversation")


@_attrs_define
class MigrationAgentConversation:
    """
    Attributes:
        id (UUID):
        title (str): Your own opening words, trimmed — never a generated summary.
        opened_by (MigrationAgentConversationOpenedBy):
        site_id (None | UUID):
        move_state (MigrationAgentConversationMoveState): Where the move stands, from the agent's successful actions,
            never its words.
        created_at (datetime.datetime):
        updated_at (datetime.datetime):
    """

    id: UUID
    title: str
    opened_by: MigrationAgentConversationOpenedBy
    site_id: None | UUID
    move_state: MigrationAgentConversationMoveState
    created_at: datetime.datetime
    updated_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        title = self.title

        opened_by = self.opened_by.value

        site_id: None | str
        if isinstance(self.site_id, UUID):
            site_id = str(self.site_id)
        else:
            site_id = self.site_id

        move_state = self.move_state.value

        created_at = self.created_at.isoformat()

        updated_at = self.updated_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "title": title,
                "opened_by": opened_by,
                "site_id": site_id,
                "move_state": move_state,
                "created_at": created_at,
                "updated_at": updated_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        title = d.pop("title")

        opened_by = MigrationAgentConversationOpenedBy(d.pop("opened_by"))

        def _parse_site_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                site_id_type_0 = UUID(data)

                return site_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        site_id = _parse_site_id(d.pop("site_id"))

        move_state = MigrationAgentConversationMoveState(d.pop("move_state"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        migration_agent_conversation = cls(
            id=id,
            title=title,
            opened_by=opened_by,
            site_id=site_id,
            move_state=move_state,
            created_at=created_at,
            updated_at=updated_at,
        )

        migration_agent_conversation.additional_properties = d
        return migration_agent_conversation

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
