from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.shared_agency_board_question_status import SharedAgencyBoardQuestionStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="SharedAgencyBoardQuestion")


@_attrs_define
class SharedAgencyBoardQuestion:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        card_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (str):
        status (SharedAgencyBoardQuestionStatus):
        created_at (datetime.datetime):
        answer_body (str | Unset):
        answered_at (datetime.datetime | None | Unset):
    """

    id: UUID
    card_id: UUID
    body: str
    status: SharedAgencyBoardQuestionStatus
    created_at: datetime.datetime
    answer_body: str | Unset = UNSET
    answered_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        card_id = str(self.card_id)

        body = self.body

        status = self.status.value

        created_at = self.created_at.isoformat()

        answer_body = self.answer_body

        answered_at: None | str | Unset
        if isinstance(self.answered_at, Unset):
            answered_at = UNSET
        elif isinstance(self.answered_at, datetime.datetime):
            answered_at = self.answered_at.isoformat()
        else:
            answered_at = self.answered_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "card_id": card_id,
                "body": body,
                "status": status,
                "created_at": created_at,
            }
        )
        if answer_body is not UNSET:
            field_dict["answer_body"] = answer_body
        if answered_at is not UNSET:
            field_dict["answered_at"] = answered_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        card_id = UUID(d.pop("card_id"))

        body = d.pop("body")

        status = SharedAgencyBoardQuestionStatus(d.pop("status"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        answer_body = d.pop("answer_body", UNSET)

        def _parse_answered_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                answered_at_type_0 = datetime.datetime.fromisoformat(data)

                return answered_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        answered_at = _parse_answered_at(d.pop("answered_at", UNSET))

        shared_agency_board_question = cls(
            id=id,
            card_id=card_id,
            body=body,
            status=status,
            created_at=created_at,
            answer_body=answer_body,
            answered_at=answered_at,
        )

        shared_agency_board_question.additional_properties = d
        return shared_agency_board_question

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
