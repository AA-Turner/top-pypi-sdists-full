from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.agency_board_actor import AgencyBoardActor
    from ..models.agency_board_card import AgencyBoardCard
    from ..models.agency_board_column import AgencyBoardColumn
    from ..models.agency_board_label import AgencyBoardLabel
    from ..models.agency_board_locked_type_0 import AgencyBoardLockedType0


T = TypeVar("T", bound="AgencyBoardDetail")


@_attrs_define
class AgencyBoardDetail:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        name (str):
        created_at (datetime.datetime):
        client_org_id (None | Unset | UUID): The client organisation this board's work is for, if any. This is what
            authorises a client's read — never the org tree, because "is a descendant of the agency" is a weaker claim than
            "is this board's client".
        client_org_name (None | str | Unset): That client organisation's name, resolved by the engine. `client_org_id`
            set with this `null` is a real state and not an error — the board names a client the caller may not read — and a
            surface must say so rather than render a blank or fall back to the id.
        description (str | Unset):
        archived_at (datetime.datetime | None | Unset):
        deleted_at (datetime.datetime | None | Unset): Set only on a deleted board; restorable until `purge_at`.
        purge_at (datetime.datetime | None | Unset): When a deleted board is permanently removed (deleted_at + 30 days).
        open_question_count (int | Unset):
        card_count (int | Unset): Open (not archived) cards on the board. Sent on the board list only.
        member_count (int | Unset): People on the board. Sent on the board list only.
        locked (AgencyBoardLockedType0 | None | Unset): Why this board cannot be opened right now — the owning
            organisation's plan no longer includes project boards — as the same MACHINE CODE and plan name `create_blocked`
            carries, or `null` when it can be opened. ⛔ The list does not gate (an org invited to somebody else's board must
            still reach this page), so a board created on a plan that has since lapsed is listed and then refused on open;
            without this field the list offered a link to a failure page (W43-101).
        updated_at (datetime.datetime | Unset):
        created_by (AgencyBoardActor | None | Unset): Who created the board. `null` if that account no longer exists.
        updated_by (AgencyBoardActor | None | Unset): Who last changed the board itself — its name, description or
            client organisation. ⛔ NOT "who last touched anything on it": that is the activity feed. It moves exactly when
            `updated_at` does, so the pair is always consistent.
        columns (list[AgencyBoardColumn] | Unset):
        cards (list[AgencyBoardCard] | Unset):
        labels (list[AgencyBoardLabel] | Unset): The board's whole label vocabulary, so the card picker needs no second
            request. A board holds a handful of these.
    """

    id: UUID
    org_id: UUID
    name: str
    created_at: datetime.datetime
    client_org_id: None | Unset | UUID = UNSET
    client_org_name: None | str | Unset = UNSET
    description: str | Unset = UNSET
    archived_at: datetime.datetime | None | Unset = UNSET
    deleted_at: datetime.datetime | None | Unset = UNSET
    purge_at: datetime.datetime | None | Unset = UNSET
    open_question_count: int | Unset = UNSET
    card_count: int | Unset = UNSET
    member_count: int | Unset = UNSET
    locked: AgencyBoardLockedType0 | None | Unset = UNSET
    updated_at: datetime.datetime | Unset = UNSET
    created_by: AgencyBoardActor | None | Unset = UNSET
    updated_by: AgencyBoardActor | None | Unset = UNSET
    columns: list[AgencyBoardColumn] | Unset = UNSET
    cards: list[AgencyBoardCard] | Unset = UNSET
    labels: list[AgencyBoardLabel] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.agency_board_actor import AgencyBoardActor  # noqa: PLC0415
        from ..models.agency_board_locked_type_0 import AgencyBoardLockedType0  # noqa: PLC0415

        id = str(self.id)

        org_id = str(self.org_id)

        name = self.name

        created_at = self.created_at.isoformat()

        client_org_id: None | str | Unset
        if isinstance(self.client_org_id, Unset):
            client_org_id = UNSET
        elif isinstance(self.client_org_id, UUID):
            client_org_id = str(self.client_org_id)
        else:
            client_org_id = self.client_org_id

        client_org_name: None | str | Unset
        if isinstance(self.client_org_name, Unset):
            client_org_name = UNSET
        else:
            client_org_name = self.client_org_name

        description = self.description

        archived_at: None | str | Unset
        if isinstance(self.archived_at, Unset):
            archived_at = UNSET
        elif isinstance(self.archived_at, datetime.datetime):
            archived_at = self.archived_at.isoformat()
        else:
            archived_at = self.archived_at

        deleted_at: None | str | Unset
        if isinstance(self.deleted_at, Unset):
            deleted_at = UNSET
        elif isinstance(self.deleted_at, datetime.datetime):
            deleted_at = self.deleted_at.isoformat()
        else:
            deleted_at = self.deleted_at

        purge_at: None | str | Unset
        if isinstance(self.purge_at, Unset):
            purge_at = UNSET
        elif isinstance(self.purge_at, datetime.datetime):
            purge_at = self.purge_at.isoformat()
        else:
            purge_at = self.purge_at

        open_question_count = self.open_question_count

        card_count = self.card_count

        member_count = self.member_count

        locked: dict[str, Any] | None | Unset
        if isinstance(self.locked, Unset):
            locked = UNSET
        elif isinstance(self.locked, AgencyBoardLockedType0):
            locked = self.locked.to_dict()
        else:
            locked = self.locked

        updated_at: str | Unset = UNSET
        if not isinstance(self.updated_at, Unset):
            updated_at = self.updated_at.isoformat()

        created_by: dict[str, Any] | None | Unset
        if isinstance(self.created_by, Unset):
            created_by = UNSET
        elif isinstance(self.created_by, AgencyBoardActor):
            created_by = self.created_by.to_dict()
        else:
            created_by = self.created_by

        updated_by: dict[str, Any] | None | Unset
        if isinstance(self.updated_by, Unset):
            updated_by = UNSET
        elif isinstance(self.updated_by, AgencyBoardActor):
            updated_by = self.updated_by.to_dict()
        else:
            updated_by = self.updated_by

        columns: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.columns, Unset):
            columns = []
            for columns_item_data in self.columns:
                columns_item = columns_item_data.to_dict()
                columns.append(columns_item)

        cards: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.cards, Unset):
            cards = []
            for cards_item_data in self.cards:
                cards_item = cards_item_data.to_dict()
                cards.append(cards_item)

        labels: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.labels, Unset):
            labels = []
            for labels_item_data in self.labels:
                labels_item = labels_item_data.to_dict()
                labels.append(labels_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "name": name,
                "created_at": created_at,
            }
        )
        if client_org_id is not UNSET:
            field_dict["client_org_id"] = client_org_id
        if client_org_name is not UNSET:
            field_dict["client_org_name"] = client_org_name
        if description is not UNSET:
            field_dict["description"] = description
        if archived_at is not UNSET:
            field_dict["archived_at"] = archived_at
        if deleted_at is not UNSET:
            field_dict["deleted_at"] = deleted_at
        if purge_at is not UNSET:
            field_dict["purge_at"] = purge_at
        if open_question_count is not UNSET:
            field_dict["open_question_count"] = open_question_count
        if card_count is not UNSET:
            field_dict["card_count"] = card_count
        if member_count is not UNSET:
            field_dict["member_count"] = member_count
        if locked is not UNSET:
            field_dict["locked"] = locked
        if updated_at is not UNSET:
            field_dict["updated_at"] = updated_at
        if created_by is not UNSET:
            field_dict["created_by"] = created_by
        if updated_by is not UNSET:
            field_dict["updated_by"] = updated_by
        if columns is not UNSET:
            field_dict["columns"] = columns
        if cards is not UNSET:
            field_dict["cards"] = cards
        if labels is not UNSET:
            field_dict["labels"] = labels

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.agency_board_actor import AgencyBoardActor  # noqa: PLC0415
        from ..models.agency_board_card import AgencyBoardCard  # noqa: PLC0415
        from ..models.agency_board_column import AgencyBoardColumn  # noqa: PLC0415
        from ..models.agency_board_label import AgencyBoardLabel  # noqa: PLC0415
        from ..models.agency_board_locked_type_0 import AgencyBoardLockedType0  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        name = d.pop("name")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_client_org_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                client_org_id_type_0 = UUID(data)

                return client_org_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        client_org_id = _parse_client_org_id(d.pop("client_org_id", UNSET))

        def _parse_client_org_name(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        client_org_name = _parse_client_org_name(d.pop("client_org_name", UNSET))

        description = d.pop("description", UNSET)

        def _parse_archived_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                archived_at_type_0 = datetime.datetime.fromisoformat(data)

                return archived_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        archived_at = _parse_archived_at(d.pop("archived_at", UNSET))

        def _parse_deleted_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                deleted_at_type_0 = datetime.datetime.fromisoformat(data)

                return deleted_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        deleted_at = _parse_deleted_at(d.pop("deleted_at", UNSET))

        def _parse_purge_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                purge_at_type_0 = datetime.datetime.fromisoformat(data)

                return purge_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        purge_at = _parse_purge_at(d.pop("purge_at", UNSET))

        open_question_count = d.pop("open_question_count", UNSET)

        card_count = d.pop("card_count", UNSET)

        member_count = d.pop("member_count", UNSET)

        def _parse_locked(data: object) -> AgencyBoardLockedType0 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                locked_type_0 = AgencyBoardLockedType0.from_dict(data)

                return locked_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AgencyBoardLockedType0 | None | Unset, data)

        locked = _parse_locked(d.pop("locked", UNSET))

        _updated_at = d.pop("updated_at", UNSET)
        updated_at: datetime.datetime | Unset
        if isinstance(_updated_at, Unset):
            updated_at = UNSET
        else:
            updated_at = datetime.datetime.fromisoformat(_updated_at)

        def _parse_created_by(data: object) -> AgencyBoardActor | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                created_by_type_1 = AgencyBoardActor.from_dict(data)

                return created_by_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AgencyBoardActor | None | Unset, data)

        created_by = _parse_created_by(d.pop("created_by", UNSET))

        def _parse_updated_by(data: object) -> AgencyBoardActor | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                updated_by_type_1 = AgencyBoardActor.from_dict(data)

                return updated_by_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AgencyBoardActor | None | Unset, data)

        updated_by = _parse_updated_by(d.pop("updated_by", UNSET))

        _columns = d.pop("columns", UNSET)
        columns: list[AgencyBoardColumn] | Unset = UNSET
        if _columns is not UNSET:
            columns = []
            for columns_item_data in _columns:
                columns_item = AgencyBoardColumn.from_dict(columns_item_data)

                columns.append(columns_item)

        _cards = d.pop("cards", UNSET)
        cards: list[AgencyBoardCard] | Unset = UNSET
        if _cards is not UNSET:
            cards = []
            for cards_item_data in _cards:
                cards_item = AgencyBoardCard.from_dict(cards_item_data)

                cards.append(cards_item)

        _labels = d.pop("labels", UNSET)
        labels: list[AgencyBoardLabel] | Unset = UNSET
        if _labels is not UNSET:
            labels = []
            for labels_item_data in _labels:
                labels_item = AgencyBoardLabel.from_dict(labels_item_data)

                labels.append(labels_item)

        agency_board_detail = cls(
            id=id,
            org_id=org_id,
            name=name,
            created_at=created_at,
            client_org_id=client_org_id,
            client_org_name=client_org_name,
            description=description,
            archived_at=archived_at,
            deleted_at=deleted_at,
            purge_at=purge_at,
            open_question_count=open_question_count,
            card_count=card_count,
            member_count=member_count,
            locked=locked,
            updated_at=updated_at,
            created_by=created_by,
            updated_by=updated_by,
            columns=columns,
            cards=cards,
            labels=labels,
        )

        agency_board_detail.additional_properties = d
        return agency_board_detail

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
