from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.agency_board_actor_kind import AgencyBoardActorKind
from ..models.agency_board_visibility import AgencyBoardVisibility
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.agency_board_activity_payload import AgencyBoardActivityPayload
    from ..models.agency_board_actor import AgencyBoardActor


T = TypeVar("T", bound="AgencyBoardActivity")


@_attrs_define
class AgencyBoardActivity:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        verb (str): A stable machine key (`card.created`, `question.answered`). The engine never stores a rendered
            English sentence — the console translates this (§2.7).
        created_at (datetime.datetime): When the FIRST occurrence happened. Never rewritten by a fold.
        card_id (None | Unset | UUID):
        actor_id (None | Unset | UUID):
        actor (AgencyBoardActor | None | Unset): Who did it. `null` when an API key acted, or when the account has since
            been deleted — the console shows a neutral label rather than the id.
        actor_is_client (bool | Unset): Whether the actor acted from the client's side of the board.
        actor_kind (AgencyBoardActorKind | Unset): *What sort of thing* performed an act on a board. ⛔ Not derivable
            from `actor_id`: an automation rule, an AI function, a connected system and the platform itself all act with no
            user behind them, and a reader shown three anonymous rows cannot tell "a rule you wrote moved this" from "GitHub
            moved this" — three different answers to the only question a timeline reader asks, which is *whose behaviour do
            I change?*

            ⭐ Always present, `person` on every row written before automations could act. A caller that has to branch on the
            field's absence is one that will read a missing value as "a person did it", which is wrong on exactly the rows
            this field exists for.
        subject (AgencyBoardActor | None | Unset): The person the act was *about*, where that differs from the actor —
            `member.added` and `member.removed`. `null` for every other verb.
        payload (AgencyBoardActivityPayload | Unset): Bounded interpolation values for the translated sentence.
            `card.updated` and `column.updated` carry a `fields` array naming what actually changed;
            `member.added`/`member.removed` carry the `member_id` of the person the act was about, who is not the actor.
        visibility (AgencyBoardVisibility | Unset): Who may see this object. `internal` is always the default. A
            **card** reaches the client only when it is `client` **and its column is too** — an AND, not inheritance,
            because that is the only rule under which both of the obvious slips (dragging a shared card into an internal
            column; marking a column shared while it already holds internal cards) fail towards hiding.
        occurrences (int | Unset): How many times this act happened. Repeats of the same act, by the same person, on the
            same card inside ten minutes are folded into one row and counted here rather than appended. ⛔ The count is shown
            to the reader: a truncation nobody counts reads as a complete list (§2.50).
        last_at (datetime.datetime | Unset): When the most recent occurrence happened. Equal to `created_at` on an
            unfolded row.
    """

    id: UUID
    board_id: UUID
    verb: str
    created_at: datetime.datetime
    card_id: None | Unset | UUID = UNSET
    actor_id: None | Unset | UUID = UNSET
    actor: AgencyBoardActor | None | Unset = UNSET
    actor_is_client: bool | Unset = UNSET
    actor_kind: AgencyBoardActorKind | Unset = UNSET
    subject: AgencyBoardActor | None | Unset = UNSET
    payload: AgencyBoardActivityPayload | Unset = UNSET
    visibility: AgencyBoardVisibility | Unset = UNSET
    occurrences: int | Unset = UNSET
    last_at: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.agency_board_actor import AgencyBoardActor  # noqa: PLC0415

        id = str(self.id)

        board_id = str(self.board_id)

        verb = self.verb

        created_at = self.created_at.isoformat()

        card_id: None | str | Unset
        if isinstance(self.card_id, Unset):
            card_id = UNSET
        elif isinstance(self.card_id, UUID):
            card_id = str(self.card_id)
        else:
            card_id = self.card_id

        actor_id: None | str | Unset
        if isinstance(self.actor_id, Unset):
            actor_id = UNSET
        elif isinstance(self.actor_id, UUID):
            actor_id = str(self.actor_id)
        else:
            actor_id = self.actor_id

        actor: dict[str, Any] | None | Unset
        if isinstance(self.actor, Unset):
            actor = UNSET
        elif isinstance(self.actor, AgencyBoardActor):
            actor = self.actor.to_dict()
        else:
            actor = self.actor

        actor_is_client = self.actor_is_client

        actor_kind: str | Unset = UNSET
        if not isinstance(self.actor_kind, Unset):
            actor_kind = self.actor_kind.value

        subject: dict[str, Any] | None | Unset
        if isinstance(self.subject, Unset):
            subject = UNSET
        elif isinstance(self.subject, AgencyBoardActor):
            subject = self.subject.to_dict()
        else:
            subject = self.subject

        payload: dict[str, Any] | Unset = UNSET
        if not isinstance(self.payload, Unset):
            payload = self.payload.to_dict()

        visibility: str | Unset = UNSET
        if not isinstance(self.visibility, Unset):
            visibility = self.visibility.value

        occurrences = self.occurrences

        last_at: str | Unset = UNSET
        if not isinstance(self.last_at, Unset):
            last_at = self.last_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "board_id": board_id,
                "verb": verb,
                "created_at": created_at,
            }
        )
        if card_id is not UNSET:
            field_dict["card_id"] = card_id
        if actor_id is not UNSET:
            field_dict["actor_id"] = actor_id
        if actor is not UNSET:
            field_dict["actor"] = actor
        if actor_is_client is not UNSET:
            field_dict["actor_is_client"] = actor_is_client
        if actor_kind is not UNSET:
            field_dict["actor_kind"] = actor_kind
        if subject is not UNSET:
            field_dict["subject"] = subject
        if payload is not UNSET:
            field_dict["payload"] = payload
        if visibility is not UNSET:
            field_dict["visibility"] = visibility
        if occurrences is not UNSET:
            field_dict["occurrences"] = occurrences
        if last_at is not UNSET:
            field_dict["last_at"] = last_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.agency_board_activity_payload import AgencyBoardActivityPayload  # noqa: PLC0415
        from ..models.agency_board_actor import AgencyBoardActor  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        board_id = UUID(d.pop("board_id"))

        verb = d.pop("verb")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_card_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                card_id_type_0 = UUID(data)

                return card_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        card_id = _parse_card_id(d.pop("card_id", UNSET))

        def _parse_actor_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                actor_id_type_0 = UUID(data)

                return actor_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        actor_id = _parse_actor_id(d.pop("actor_id", UNSET))

        def _parse_actor(data: object) -> AgencyBoardActor | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                actor_type_1 = AgencyBoardActor.from_dict(data)

                return actor_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AgencyBoardActor | None | Unset, data)

        actor = _parse_actor(d.pop("actor", UNSET))

        actor_is_client = d.pop("actor_is_client", UNSET)

        _actor_kind = d.pop("actor_kind", UNSET)
        actor_kind: AgencyBoardActorKind | Unset
        if isinstance(_actor_kind, Unset):
            actor_kind = UNSET
        else:
            actor_kind = AgencyBoardActorKind(_actor_kind)

        def _parse_subject(data: object) -> AgencyBoardActor | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                subject_type_1 = AgencyBoardActor.from_dict(data)

                return subject_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AgencyBoardActor | None | Unset, data)

        subject = _parse_subject(d.pop("subject", UNSET))

        _payload = d.pop("payload", UNSET)
        payload: AgencyBoardActivityPayload | Unset
        if isinstance(_payload, Unset):
            payload = UNSET
        else:
            payload = AgencyBoardActivityPayload.from_dict(_payload)

        _visibility = d.pop("visibility", UNSET)
        visibility: AgencyBoardVisibility | Unset
        if isinstance(_visibility, Unset):
            visibility = UNSET
        else:
            visibility = AgencyBoardVisibility(_visibility)

        occurrences = d.pop("occurrences", UNSET)

        _last_at = d.pop("last_at", UNSET)
        last_at: datetime.datetime | Unset
        if isinstance(_last_at, Unset):
            last_at = UNSET
        else:
            last_at = datetime.datetime.fromisoformat(_last_at)

        agency_board_activity = cls(
            id=id,
            board_id=board_id,
            verb=verb,
            created_at=created_at,
            card_id=card_id,
            actor_id=actor_id,
            actor=actor,
            actor_is_client=actor_is_client,
            actor_kind=actor_kind,
            subject=subject,
            payload=payload,
            visibility=visibility,
            occurrences=occurrences,
            last_at=last_at,
        )

        agency_board_activity.additional_properties = d
        return agency_board_activity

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
