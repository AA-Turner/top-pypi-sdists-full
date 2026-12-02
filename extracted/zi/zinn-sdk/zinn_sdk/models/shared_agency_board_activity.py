from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.shared_agency_board_activity_payload import SharedAgencyBoardActivityPayload


T = TypeVar("T", bound="SharedAgencyBoardActivity")


@_attrs_define
class SharedAgencyBoardActivity:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        verb (str):
        created_at (datetime.datetime):
        actor_label (str): ⚖️ **Who did it, as the CLIENT is allowed to see it.** Owner ruling 2026-09-01: a client is
            never shown an individual member of the agency's staff, so anything the agency did is attributed to the agency
            ORGANISATION by name. The client's own colleagues ARE named — a client who cannot see which of their own people
            answered a question has been given half a feed. ⛔ A rendered label, deliberately not an `AgencyBoardActor`:
            there is no field here a staff member's name or email could travel in even by accident.
        payload (SharedAgencyBoardActivityPayload | Unset):
        card_id (None | Unset | UUID):
        actor_is_client (bool | Unset): Whether this was done by the client's own side.
        occurrences (int | Unset): How many times this act happened. See `AgencyBoardActivity.occurrences`.
        last_at (datetime.datetime | Unset): When the most recent occurrence happened.
    """

    id: UUID
    verb: str
    created_at: datetime.datetime
    actor_label: str
    payload: SharedAgencyBoardActivityPayload | Unset = UNSET
    card_id: None | Unset | UUID = UNSET
    actor_is_client: bool | Unset = UNSET
    occurrences: int | Unset = UNSET
    last_at: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        verb = self.verb

        created_at = self.created_at.isoformat()

        actor_label = self.actor_label

        payload: dict[str, Any] | Unset = UNSET
        if not isinstance(self.payload, Unset):
            payload = self.payload.to_dict()

        card_id: None | str | Unset
        if isinstance(self.card_id, Unset):
            card_id = UNSET
        elif isinstance(self.card_id, UUID):
            card_id = str(self.card_id)
        else:
            card_id = self.card_id

        actor_is_client = self.actor_is_client

        occurrences = self.occurrences

        last_at: str | Unset = UNSET
        if not isinstance(self.last_at, Unset):
            last_at = self.last_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "verb": verb,
                "created_at": created_at,
                "actor_label": actor_label,
            }
        )
        if payload is not UNSET:
            field_dict["payload"] = payload
        if card_id is not UNSET:
            field_dict["card_id"] = card_id
        if actor_is_client is not UNSET:
            field_dict["actor_is_client"] = actor_is_client
        if occurrences is not UNSET:
            field_dict["occurrences"] = occurrences
        if last_at is not UNSET:
            field_dict["last_at"] = last_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.shared_agency_board_activity_payload import SharedAgencyBoardActivityPayload  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        verb = d.pop("verb")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        actor_label = d.pop("actor_label")

        _payload = d.pop("payload", UNSET)
        payload: SharedAgencyBoardActivityPayload | Unset
        if isinstance(_payload, Unset):
            payload = UNSET
        else:
            payload = SharedAgencyBoardActivityPayload.from_dict(_payload)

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

        actor_is_client = d.pop("actor_is_client", UNSET)

        occurrences = d.pop("occurrences", UNSET)

        _last_at = d.pop("last_at", UNSET)
        last_at: datetime.datetime | Unset
        if isinstance(_last_at, Unset):
            last_at = UNSET
        else:
            last_at = datetime.datetime.fromisoformat(_last_at)

        shared_agency_board_activity = cls(
            id=id,
            verb=verb,
            created_at=created_at,
            actor_label=actor_label,
            payload=payload,
            card_id=card_id,
            actor_is_client=actor_is_client,
            occurrences=occurrences,
            last_at=last_at,
        )

        shared_agency_board_activity.additional_properties = d
        return shared_agency_board_activity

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
