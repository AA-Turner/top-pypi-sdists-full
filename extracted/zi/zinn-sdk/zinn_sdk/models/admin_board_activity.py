from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_board_activity_actor_kind import AdminBoardActivityActorKind
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.admin_board_activity_payload import AdminBoardActivityPayload


T = TypeVar("T", bound="AdminBoardActivity")


@_attrs_define
class AdminBoardActivity:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        verb (str):
        actor_kind (AdminBoardActivityActorKind): Who performed the act. Part of the activity fold key, so an
            automation's repeats are never folded into a person's row.
        actor_id (None | UUID):
        actor_is_client (bool):
        card_id (None | UUID):
        payload (AdminBoardActivityPayload):
        occurrences (int): How many times this act repeated inside the coalescing window. Kept and shown rather than
            dropped: a stream that silently discarded repeats would read as a complete list.
        created_at (datetime.datetime):
        acting_ref (None | str | Unset): The member of staff behind an act done from an impersonated session
            (`user:<staff id>`, the audit log's ref); null for an ordinary act. Staff-only: customer payloads read `support`
            instead (VERIFY-ACTORS6).
    """

    id: UUID
    verb: str
    actor_kind: AdminBoardActivityActorKind
    actor_id: None | UUID
    actor_is_client: bool
    card_id: None | UUID
    payload: AdminBoardActivityPayload
    occurrences: int
    created_at: datetime.datetime
    acting_ref: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        verb = self.verb

        actor_kind = self.actor_kind.value

        actor_id: None | str
        if isinstance(self.actor_id, UUID):
            actor_id = str(self.actor_id)
        else:
            actor_id = self.actor_id

        actor_is_client = self.actor_is_client

        card_id: None | str
        if isinstance(self.card_id, UUID):
            card_id = str(self.card_id)
        else:
            card_id = self.card_id

        payload = self.payload.to_dict()

        occurrences = self.occurrences

        created_at = self.created_at.isoformat()

        acting_ref: None | str | Unset
        if isinstance(self.acting_ref, Unset):
            acting_ref = UNSET
        else:
            acting_ref = self.acting_ref

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "verb": verb,
                "actor_kind": actor_kind,
                "actor_id": actor_id,
                "actor_is_client": actor_is_client,
                "card_id": card_id,
                "payload": payload,
                "occurrences": occurrences,
                "created_at": created_at,
            }
        )
        if acting_ref is not UNSET:
            field_dict["acting_ref"] = acting_ref

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_board_activity_payload import AdminBoardActivityPayload  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        verb = d.pop("verb")

        actor_kind = AdminBoardActivityActorKind(d.pop("actor_kind"))

        def _parse_actor_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                actor_id_type_1 = UUID(data)

                return actor_id_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        actor_id = _parse_actor_id(d.pop("actor_id"))

        actor_is_client = d.pop("actor_is_client")

        def _parse_card_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                card_id_type_1 = UUID(data)

                return card_id_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        card_id = _parse_card_id(d.pop("card_id"))

        payload = AdminBoardActivityPayload.from_dict(d.pop("payload"))

        occurrences = d.pop("occurrences")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_acting_ref(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        acting_ref = _parse_acting_ref(d.pop("acting_ref", UNSET))

        admin_board_activity = cls(
            id=id,
            verb=verb,
            actor_kind=actor_kind,
            actor_id=actor_id,
            actor_is_client=actor_is_client,
            card_id=card_id,
            payload=payload,
            occurrences=occurrences,
            created_at=created_at,
            acting_ref=acting_ref,
        )

        admin_board_activity.additional_properties = d
        return admin_board_activity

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
