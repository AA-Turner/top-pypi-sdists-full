from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.agent_memory import AgentMemory


T = TypeVar("T", bound="StopAgentMemoryResponse200")


@_attrs_define
class StopAgentMemoryResponse200:
    """
    Attributes:
        purchase_id (UUID):
        ends_on (datetime.date | None):
        memory (AgentMemory):
    """

    purchase_id: UUID
    ends_on: datetime.date | None
    memory: AgentMemory
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        purchase_id = str(self.purchase_id)

        ends_on: None | str
        if isinstance(self.ends_on, datetime.date):
            ends_on = self.ends_on.isoformat()
        else:
            ends_on = self.ends_on

        memory = self.memory.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "purchase_id": purchase_id,
                "ends_on": ends_on,
                "memory": memory,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.agent_memory import AgentMemory  # noqa: PLC0415

        d = dict(src_dict)
        purchase_id = UUID(d.pop("purchase_id"))

        def _parse_ends_on(data: object) -> datetime.date | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ends_on_type_0 = datetime.date.fromisoformat(data)

                return ends_on_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None, data)

        ends_on = _parse_ends_on(d.pop("ends_on"))

        memory = AgentMemory.from_dict(d.pop("memory"))

        stop_agent_memory_response_200 = cls(
            purchase_id=purchase_id,
            ends_on=ends_on,
            memory=memory,
        )

        stop_agent_memory_response_200.additional_properties = d
        return stop_agent_memory_response_200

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
