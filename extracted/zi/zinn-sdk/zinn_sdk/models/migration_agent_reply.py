from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.migration_agent_conversation import MigrationAgentConversation
    from ..models.migration_agent_reply_failure_type_0 import MigrationAgentReplyFailureType0
    from ..models.migration_agent_turn import MigrationAgentTurn


T = TypeVar("T", bound="MigrationAgentReply")


@_attrs_define
class MigrationAgentReply:
    """
    Attributes:
        conversation (MigrationAgentConversation):
        turns (list[MigrationAgentTurn]): Both turns of this exchange — what you asked and what it answered.
        failure (MigrationAgentReplyFailureType0 | None | Unset): Present only when the assistant itself could not be
            reached. It says which kind of failure it was, so you are told whether an AI provider is having an outage,
            whether your own API key needs attention, or whether the fault is ours. Your migration is unaffected by it
            either way.
    """

    conversation: MigrationAgentConversation
    turns: list[MigrationAgentTurn]
    failure: MigrationAgentReplyFailureType0 | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.migration_agent_reply_failure_type_0 import MigrationAgentReplyFailureType0  # noqa: PLC0415

        conversation = self.conversation.to_dict()

        turns = []
        for turns_item_data in self.turns:
            turns_item = turns_item_data.to_dict()
            turns.append(turns_item)

        failure: dict[str, Any] | None | Unset
        if isinstance(self.failure, Unset):
            failure = UNSET
        elif isinstance(self.failure, MigrationAgentReplyFailureType0):
            failure = self.failure.to_dict()
        else:
            failure = self.failure

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "conversation": conversation,
                "turns": turns,
            }
        )
        if failure is not UNSET:
            field_dict["failure"] = failure

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.migration_agent_conversation import MigrationAgentConversation  # noqa: PLC0415
        from ..models.migration_agent_reply_failure_type_0 import MigrationAgentReplyFailureType0  # noqa: PLC0415
        from ..models.migration_agent_turn import MigrationAgentTurn  # noqa: PLC0415

        d = dict(src_dict)
        conversation = MigrationAgentConversation.from_dict(d.pop("conversation"))

        turns = []
        _turns = d.pop("turns")
        for turns_item_data in _turns:
            turns_item = MigrationAgentTurn.from_dict(turns_item_data)

            turns.append(turns_item)

        def _parse_failure(data: object) -> MigrationAgentReplyFailureType0 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                failure_type_0 = MigrationAgentReplyFailureType0.from_dict(data)

                return failure_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(MigrationAgentReplyFailureType0 | None | Unset, data)

        failure = _parse_failure(d.pop("failure", UNSET))

        migration_agent_reply = cls(
            conversation=conversation,
            turns=turns,
            failure=failure,
        )

        migration_agent_reply.additional_properties = d
        return migration_agent_reply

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
