from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SharedAgencyBoardComment")


@_attrs_define
class SharedAgencyBoardComment:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        card_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (str):
        created_at (datetime.datetime):
        from_client (bool | Unset):
        author_label (str | Unset): Who wrote it, as the client may see it — the agency's organisation name for anything
            the agency wrote, the person's name for the client's own colleagues. Same ruling as
            `SharedAgencyBoardActivity.actor_label`.
    """

    id: UUID
    card_id: UUID
    body: str
    created_at: datetime.datetime
    from_client: bool | Unset = UNSET
    author_label: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        card_id = str(self.card_id)

        body = self.body

        created_at = self.created_at.isoformat()

        from_client = self.from_client

        author_label = self.author_label

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "card_id": card_id,
                "body": body,
                "created_at": created_at,
            }
        )
        if from_client is not UNSET:
            field_dict["from_client"] = from_client
        if author_label is not UNSET:
            field_dict["author_label"] = author_label

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        card_id = UUID(d.pop("card_id"))

        body = d.pop("body")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        from_client = d.pop("from_client", UNSET)

        author_label = d.pop("author_label", UNSET)

        shared_agency_board_comment = cls(
            id=id,
            card_id=card_id,
            body=body,
            created_at=created_at,
            from_client=from_client,
            author_label=author_label,
        )

        shared_agency_board_comment.additional_properties = d
        return shared_agency_board_comment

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
