from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.agency_board_question_status import AgencyBoardQuestionStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.agency_board_actor import AgencyBoardActor


T = TypeVar("T", bound="AgencyBoardQuestion")


@_attrs_define
class AgencyBoardQuestion:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        card_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (str):
        status (AgencyBoardQuestionStatus):
        created_at (datetime.datetime):
        answer_body (str | Unset):
        answered_at (datetime.datetime | None | Unset):
        asked_by (AgencyBoardActor | None | Unset):
        answered_by (AgencyBoardActor | None | Unset):
    """

    id: UUID
    card_id: UUID
    body: str
    status: AgencyBoardQuestionStatus
    created_at: datetime.datetime
    answer_body: str | Unset = UNSET
    answered_at: datetime.datetime | None | Unset = UNSET
    asked_by: AgencyBoardActor | None | Unset = UNSET
    answered_by: AgencyBoardActor | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.agency_board_actor import AgencyBoardActor  # noqa: PLC0415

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

        asked_by: dict[str, Any] | None | Unset
        if isinstance(self.asked_by, Unset):
            asked_by = UNSET
        elif isinstance(self.asked_by, AgencyBoardActor):
            asked_by = self.asked_by.to_dict()
        else:
            asked_by = self.asked_by

        answered_by: dict[str, Any] | None | Unset
        if isinstance(self.answered_by, Unset):
            answered_by = UNSET
        elif isinstance(self.answered_by, AgencyBoardActor):
            answered_by = self.answered_by.to_dict()
        else:
            answered_by = self.answered_by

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
        if asked_by is not UNSET:
            field_dict["asked_by"] = asked_by
        if answered_by is not UNSET:
            field_dict["answered_by"] = answered_by

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.agency_board_actor import AgencyBoardActor  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        card_id = UUID(d.pop("card_id"))

        body = d.pop("body")

        status = AgencyBoardQuestionStatus(d.pop("status"))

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

        def _parse_asked_by(data: object) -> AgencyBoardActor | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                asked_by_type_1 = AgencyBoardActor.from_dict(data)

                return asked_by_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AgencyBoardActor | None | Unset, data)

        asked_by = _parse_asked_by(d.pop("asked_by", UNSET))

        def _parse_answered_by(data: object) -> AgencyBoardActor | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                answered_by_type_1 = AgencyBoardActor.from_dict(data)

                return answered_by_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AgencyBoardActor | None | Unset, data)

        answered_by = _parse_answered_by(d.pop("answered_by", UNSET))

        agency_board_question = cls(
            id=id,
            card_id=card_id,
            body=body,
            status=status,
            created_at=created_at,
            answer_body=answer_body,
            answered_at=answered_at,
            asked_by=asked_by,
            answered_by=answered_by,
        )

        agency_board_question.additional_properties = d
        return agency_board_question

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
