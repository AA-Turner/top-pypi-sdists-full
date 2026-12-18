from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.assistant_message_handoff_reason import AssistantMessageHandoffReason
from ..models.assistant_message_rating_type_1 import AssistantMessageRatingType1
from ..models.assistant_message_rating_type_2_type_1 import AssistantMessageRatingType2Type1
from ..models.assistant_message_rating_type_3_type_1 import AssistantMessageRatingType3Type1
from ..models.assistant_role import AssistantRole
from ..types import UNSET, Unset

T = TypeVar("T", bound="AssistantMessage")


@_attrs_define
class AssistantMessage:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        role (AssistantRole):
        text (str):
        cited_slugs (list[str]): Knowledge-base slugs the answer used, for `/kb/<slug>` links. ⭐ Always a subset of what
            the engine supplied — a slug the model invented is dropped, because a fabricated citation is the part of an
            answer a reader trusts most.
        needs_human (bool): The model's own statement that it could not answer from what it was given. Recorded from its
            structured output, never inferred from the prose. This is what the "open a ticket" prompt keys on.
        handoff_reason (AssistantMessageHandoffReason): Why a person is offered. `cannot_answer`: the model could not
            answer. `unverified_screen`: the answer is complete but names a screen we could not confirm exists, so a person
            should check it. `unsourced`: the answer is complete but came back without its structured form, so it carries no
            sources to check it against; the banner says "check this answer", never "needs a person". Empty when
            `needs_human` is false and on rows written before this field. The banner wording keys on it.
        created_at (datetime.datetime):
        rating (AssistantMessageRatingType1 | AssistantMessageRatingType2Type1 | AssistantMessageRatingType3Type1 | None
            | Unset): The customer's thumbs on this answer.
    """

    id: UUID
    role: AssistantRole
    text: str
    cited_slugs: list[str]
    needs_human: bool
    handoff_reason: AssistantMessageHandoffReason
    created_at: datetime.datetime
    rating: (
        AssistantMessageRatingType1 | AssistantMessageRatingType2Type1 | AssistantMessageRatingType3Type1 | None | Unset
    ) = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        role = self.role.value

        text = self.text

        cited_slugs = self.cited_slugs

        needs_human = self.needs_human

        handoff_reason = self.handoff_reason.value

        created_at = self.created_at.isoformat()

        rating: None | str | Unset
        if isinstance(self.rating, Unset):
            rating = UNSET
        elif isinstance(self.rating, AssistantMessageRatingType1):
            rating = self.rating.value
        elif isinstance(self.rating, AssistantMessageRatingType2Type1):
            rating = self.rating.value
        elif isinstance(self.rating, AssistantMessageRatingType3Type1):
            rating = self.rating.value
        else:
            rating = self.rating

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "role": role,
                "text": text,
                "cited_slugs": cited_slugs,
                "needs_human": needs_human,
                "handoff_reason": handoff_reason,
                "created_at": created_at,
            }
        )
        if rating is not UNSET:
            field_dict["rating"] = rating

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        role = AssistantRole(d.pop("role"))

        text = d.pop("text")

        cited_slugs = cast(list[str], d.pop("cited_slugs"))

        needs_human = d.pop("needs_human")

        handoff_reason = AssistantMessageHandoffReason(d.pop("handoff_reason"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_rating(
            data: object,
        ) -> (
            AssistantMessageRatingType1
            | AssistantMessageRatingType2Type1
            | AssistantMessageRatingType3Type1
            | None
            | Unset
        ):
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                rating_type_1 = AssistantMessageRatingType1(data)

                return rating_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                rating_type_2_type_1 = AssistantMessageRatingType2Type1(data)

                return rating_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                rating_type_3_type_1 = AssistantMessageRatingType3Type1(data)

                return rating_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                AssistantMessageRatingType1
                | AssistantMessageRatingType2Type1
                | AssistantMessageRatingType3Type1
                | None
                | Unset,
                data,
            )

        rating = _parse_rating(d.pop("rating", UNSET))

        assistant_message = cls(
            id=id,
            role=role,
            text=text,
            cited_slugs=cited_slugs,
            needs_human=needs_human,
            handoff_reason=handoff_reason,
            created_at=created_at,
            rating=rating,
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
