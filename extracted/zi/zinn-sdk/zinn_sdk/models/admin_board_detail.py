from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.admin_board_activity import AdminBoardActivity
    from ..models.admin_board_column import AdminBoardColumn


T = TypeVar("T", bound="AdminBoardDetail")


@_attrs_define
class AdminBoardDetail:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        name (str):
        description (str):
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_name (None | str):
        client_org_id (None | UUID):
        client_org_name (None | str):
        archived (bool):
        created_at (datetime.datetime):
        updated_at (datetime.datetime):
        card_total (int):
        columns (list[AdminBoardColumn]):
        activity (list[AdminBoardActivity]):
        activity_limit (int): The cap on returned timeline rows, stated so a short list is not read as a complete one.
    """

    id: UUID
    name: str
    description: str
    org_id: UUID
    org_name: None | str
    client_org_id: None | UUID
    client_org_name: None | str
    archived: bool
    created_at: datetime.datetime
    updated_at: datetime.datetime
    card_total: int
    columns: list[AdminBoardColumn]
    activity: list[AdminBoardActivity]
    activity_limit: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        name = self.name

        description = self.description

        org_id = str(self.org_id)

        org_name: None | str
        org_name = self.org_name

        client_org_id: None | str
        if isinstance(self.client_org_id, UUID):
            client_org_id = str(self.client_org_id)
        else:
            client_org_id = self.client_org_id

        client_org_name: None | str
        client_org_name = self.client_org_name

        archived = self.archived

        created_at = self.created_at.isoformat()

        updated_at = self.updated_at.isoformat()

        card_total = self.card_total

        columns = []
        for columns_item_data in self.columns:
            columns_item = columns_item_data.to_dict()
            columns.append(columns_item)

        activity = []
        for activity_item_data in self.activity:
            activity_item = activity_item_data.to_dict()
            activity.append(activity_item)

        activity_limit = self.activity_limit

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "description": description,
                "org_id": org_id,
                "org_name": org_name,
                "client_org_id": client_org_id,
                "client_org_name": client_org_name,
                "archived": archived,
                "created_at": created_at,
                "updated_at": updated_at,
                "card_total": card_total,
                "columns": columns,
                "activity": activity,
                "activity_limit": activity_limit,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_board_activity import AdminBoardActivity  # noqa: PLC0415
        from ..models.admin_board_column import AdminBoardColumn  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        name = d.pop("name")

        description = d.pop("description")

        org_id = UUID(d.pop("org_id"))

        def _parse_org_name(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        org_name = _parse_org_name(d.pop("org_name"))

        def _parse_client_org_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                client_org_id_type_1 = UUID(data)

                return client_org_id_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        client_org_id = _parse_client_org_id(d.pop("client_org_id"))

        def _parse_client_org_name(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        client_org_name = _parse_client_org_name(d.pop("client_org_name"))

        archived = d.pop("archived")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        card_total = d.pop("card_total")

        columns = []
        _columns = d.pop("columns")
        for columns_item_data in _columns:
            columns_item = AdminBoardColumn.from_dict(columns_item_data)

            columns.append(columns_item)

        activity = []
        _activity = d.pop("activity")
        for activity_item_data in _activity:
            activity_item = AdminBoardActivity.from_dict(activity_item_data)

            activity.append(activity_item)

        activity_limit = d.pop("activity_limit")

        admin_board_detail = cls(
            id=id,
            name=name,
            description=description,
            org_id=org_id,
            org_name=org_name,
            client_org_id=client_org_id,
            client_org_name=client_org_name,
            archived=archived,
            created_at=created_at,
            updated_at=updated_at,
            card_total=card_total,
            columns=columns,
            activity=activity,
            activity_limit=activity_limit,
        )

        admin_board_detail.additional_properties = d
        return admin_board_detail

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
