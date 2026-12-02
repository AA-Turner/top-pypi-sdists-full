from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.agent_memory import AgentMemory


T = TypeVar("T", bound="AgentMemoryPurchase")


@_attrs_define
class AgentMemoryPurchase:
    """
    Attributes:
        purchase_id (UUID):
        gb (int):
        status (str):
        memory (AgentMemory):
    """

    purchase_id: UUID
    gb: int
    status: str
    memory: AgentMemory
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        purchase_id = str(self.purchase_id)

        gb = self.gb

        status = self.status

        memory = self.memory.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "purchase_id": purchase_id,
                "gb": gb,
                "status": status,
                "memory": memory,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.agent_memory import AgentMemory  # noqa: PLC0415

        d = dict(src_dict)
        purchase_id = UUID(d.pop("purchase_id"))

        gb = d.pop("gb")

        status = d.pop("status")

        memory = AgentMemory.from_dict(d.pop("memory"))

        agent_memory_purchase = cls(
            purchase_id=purchase_id,
            gb=gb,
            status=status,
            memory=memory,
        )

        agent_memory_purchase.additional_properties = d
        return agent_memory_purchase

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
