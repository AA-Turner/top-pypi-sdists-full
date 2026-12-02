from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ProposalEvent")


@_attrs_define
class ProposalEvent:
    """
    Attributes:
        kind (str):
        created_at (datetime.datetime):
        actor (str | Unset):
        revision (int | Unset):
        body (str | Unset):
    """

    kind: str
    created_at: datetime.datetime
    actor: str | Unset = UNSET
    revision: int | Unset = UNSET
    body: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind

        created_at = self.created_at.isoformat()

        actor = self.actor

        revision = self.revision

        body = self.body

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "created_at": created_at,
            }
        )
        if actor is not UNSET:
            field_dict["actor"] = actor
        if revision is not UNSET:
            field_dict["revision"] = revision
        if body is not UNSET:
            field_dict["body"] = body

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = d.pop("kind")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        actor = d.pop("actor", UNSET)

        revision = d.pop("revision", UNSET)

        body = d.pop("body", UNSET)

        proposal_event = cls(
            kind=kind,
            created_at=created_at,
            actor=actor,
            revision=revision,
            body=body,
        )

        proposal_event.additional_properties = d
        return proposal_event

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
