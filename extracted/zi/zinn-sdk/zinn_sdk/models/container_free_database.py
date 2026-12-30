from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.container_free_database_status import ContainerFreeDatabaseStatus

if TYPE_CHECKING:
    from ..models.container_free_database_copies_item import ContainerFreeDatabaseCopiesItem
    from ..models.container_free_database_limits import ContainerFreeDatabaseLimits


T = TypeVar("T", bound="ContainerFreeDatabase")


@_attrs_define
class ContainerFreeDatabase:
    """
    Attributes:
        available (bool): Whether this organisation can create a free database now.
        status (ContainerFreeDatabaseStatus):
        limits (ContainerFreeDatabaseLimits): What a free database gives, the same for everybody.
        used_bytes (int | None): How much of `limits.size_bytes` is used, measured on its disk every few minutes while
            it runs. Null until the first measurement.
        used_at (datetime.datetime | None):
        no_room (bool): True while no server has room for the database, so it waits to start: a new one (`status` is
            `preparing`) or one whose app woke up (`status` is `ready`). It starts by itself as soon as there is room, and
            its data is kept.
        waiting_position (int | None): Place in the waiting list; 1 is next. Null unless `status` is `waiting`.
        env_name (str): The app secret that holds the connection string.
        created_at (datetime.datetime | None):
        copies (list[ContainerFreeDatabaseCopiesItem]): The daily copies that can be restored, newest first. Kept for 7
            days.
        last_restore (None | str): How the last restore or undo ended. Null when there was none.
        undo_until (datetime.datetime | None): Until then the last restore can be undone. Null when there is nothing to
            undo.
        last_move (None | str): How the last move to a paid database ended: `moved`; `failed`; `not_empty` (the paid
            database already holds tables); `in_use` (something else is connected to it); `no_room` (no place for the
            restart of the app, try later); `not_live` (the app did not answer with the paid database, which still holds the
            copy). After anything but `moved` the free database serves as before. Null when there was none.
        moved_to (None | UUID): The paid database the app is moving to, or moved to.
        kept_until (datetime.datetime | None): Set after a move. The free database is kept until then, closed and
            asleep, and is then deleted. Until then this organisation cannot create another one.
    """

    available: bool
    status: ContainerFreeDatabaseStatus
    limits: ContainerFreeDatabaseLimits
    used_bytes: int | None
    used_at: datetime.datetime | None
    no_room: bool
    waiting_position: int | None
    env_name: str
    created_at: datetime.datetime | None
    copies: list[ContainerFreeDatabaseCopiesItem]
    last_restore: None | str
    undo_until: datetime.datetime | None
    last_move: None | str
    moved_to: None | UUID
    kept_until: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        available = self.available

        status = self.status.value

        limits = self.limits.to_dict()

        used_bytes: int | None
        used_bytes = self.used_bytes

        used_at: None | str
        if isinstance(self.used_at, datetime.datetime):
            used_at = self.used_at.isoformat()
        else:
            used_at = self.used_at

        no_room = self.no_room

        waiting_position: int | None
        waiting_position = self.waiting_position

        env_name = self.env_name

        created_at: None | str
        if isinstance(self.created_at, datetime.datetime):
            created_at = self.created_at.isoformat()
        else:
            created_at = self.created_at

        copies = []
        for copies_item_data in self.copies:
            copies_item = copies_item_data.to_dict()
            copies.append(copies_item)

        last_restore: None | str
        last_restore = self.last_restore

        undo_until: None | str
        if isinstance(self.undo_until, datetime.datetime):
            undo_until = self.undo_until.isoformat()
        else:
            undo_until = self.undo_until

        last_move: None | str
        last_move = self.last_move

        moved_to: None | str
        if isinstance(self.moved_to, UUID):
            moved_to = str(self.moved_to)
        else:
            moved_to = self.moved_to

        kept_until: None | str
        if isinstance(self.kept_until, datetime.datetime):
            kept_until = self.kept_until.isoformat()
        else:
            kept_until = self.kept_until

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "available": available,
                "status": status,
                "limits": limits,
                "used_bytes": used_bytes,
                "used_at": used_at,
                "no_room": no_room,
                "waiting_position": waiting_position,
                "env_name": env_name,
                "created_at": created_at,
                "copies": copies,
                "last_restore": last_restore,
                "undo_until": undo_until,
                "last_move": last_move,
                "moved_to": moved_to,
                "kept_until": kept_until,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.container_free_database_copies_item import ContainerFreeDatabaseCopiesItem  # noqa: PLC0415
        from ..models.container_free_database_limits import ContainerFreeDatabaseLimits  # noqa: PLC0415

        d = dict(src_dict)
        available = d.pop("available")

        status = ContainerFreeDatabaseStatus(d.pop("status"))

        limits = ContainerFreeDatabaseLimits.from_dict(d.pop("limits"))

        def _parse_used_bytes(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        used_bytes = _parse_used_bytes(d.pop("used_bytes"))

        def _parse_used_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                used_at_type_0 = datetime.datetime.fromisoformat(data)

                return used_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        used_at = _parse_used_at(d.pop("used_at"))

        no_room = d.pop("no_room")

        def _parse_waiting_position(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        waiting_position = _parse_waiting_position(d.pop("waiting_position"))

        env_name = d.pop("env_name")

        def _parse_created_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                created_at_type_0 = datetime.datetime.fromisoformat(data)

                return created_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        created_at = _parse_created_at(d.pop("created_at"))

        copies = []
        _copies = d.pop("copies")
        for copies_item_data in _copies:
            copies_item = ContainerFreeDatabaseCopiesItem.from_dict(copies_item_data)

            copies.append(copies_item)

        def _parse_last_restore(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        last_restore = _parse_last_restore(d.pop("last_restore"))

        def _parse_undo_until(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                undo_until_type_0 = datetime.datetime.fromisoformat(data)

                return undo_until_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        undo_until = _parse_undo_until(d.pop("undo_until"))

        def _parse_last_move(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        last_move = _parse_last_move(d.pop("last_move"))

        def _parse_moved_to(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                moved_to_type_0 = UUID(data)

                return moved_to_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        moved_to = _parse_moved_to(d.pop("moved_to"))

        def _parse_kept_until(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                kept_until_type_0 = datetime.datetime.fromisoformat(data)

                return kept_until_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        kept_until = _parse_kept_until(d.pop("kept_until"))

        container_free_database = cls(
            available=available,
            status=status,
            limits=limits,
            used_bytes=used_bytes,
            used_at=used_at,
            no_room=no_room,
            waiting_position=waiting_position,
            env_name=env_name,
            created_at=created_at,
            copies=copies,
            last_restore=last_restore,
            undo_until=undo_until,
            last_move=last_move,
            moved_to=moved_to,
            kept_until=kept_until,
        )

        container_free_database.additional_properties = d
        return container_free_database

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
