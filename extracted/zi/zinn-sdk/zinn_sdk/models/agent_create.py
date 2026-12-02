from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AgentCreate")


@_attrs_define
class AgentCreate:
    """
    Attributes:
        app (str):
        name (str | Unset):
        slot_id (UUID | Unset):
    """

    app: str
    name: str | Unset = UNSET
    slot_id: UUID | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        app = self.app

        name = self.name

        slot_id: str | Unset = UNSET
        if not isinstance(self.slot_id, Unset):
            slot_id = str(self.slot_id)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "app": app,
            }
        )
        if name is not UNSET:
            field_dict["name"] = name
        if slot_id is not UNSET:
            field_dict["slot_id"] = slot_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        app = d.pop("app")

        name = d.pop("name", UNSET)

        _slot_id = d.pop("slot_id", UNSET)
        slot_id: UUID | Unset
        if isinstance(_slot_id, Unset):
            slot_id = UNSET
        else:
            slot_id = UUID(_slot_id)

        agent_create = cls(
            app=app,
            name=name,
            slot_id=slot_id,
        )

        agent_create.additional_properties = d
        return agent_create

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
