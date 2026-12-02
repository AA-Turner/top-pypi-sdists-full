from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.assistant_role import AssistantRole

T = TypeVar("T", bound="AssistantMessage")


@_attrs_define
class AssistantMessage:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        role (AssistantRole):
        text (str):
        cited_slugs (list[str]): Knowledge-base slugs the answer used, for `/kb/<slug>` links. ⭐ Always a subset of what
            the engine supplied — a slug the model invented is dropped, because a fabricated citation is the part of an
            answer a reader trusts most.
        needs_human (bool): The model's own statement that it could not answer from what it was given. Recorded from its
            structured output, never inferred from the prose. This is what the "open a ticket" prompt keys on.
        created_at (datetime.datetime):
    """

    id: UUID
    role: AssistantRole
    text: str
    cited_slugs: list[str]
    needs_human: bool
    created_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        role = self.role.value

        text = self.text

        cited_slugs = self.cited_slugs

        needs_human = self.needs_human

        created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "role": role,
                "text": text,
                "cited_slugs": cited_slugs,
                "needs_human": needs_human,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        role = AssistantRole(d.pop("role"))

        text = d.pop("text")

        cited_slugs = cast(list[str], d.pop("cited_slugs"))

        needs_human = d.pop("needs_human")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        assistant_message = cls(
            id=id,
            role=role,
            text=text,
            cited_slugs=cited_slugs,
            needs_human=needs_human,
            created_at=created_at,
        )

        assistant_message.additional_properties = d
        return assistant_message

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
