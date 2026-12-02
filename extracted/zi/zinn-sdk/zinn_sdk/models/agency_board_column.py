from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.agency_board_visibility import AgencyBoardVisibility
from ..types import UNSET, Unset

T = TypeVar("T", bound="AgencyBoardColumn")


@_attrs_define
class AgencyBoardColumn:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        name (str):
        position (int):
        visibility (AgencyBoardVisibility): Who may see this object. `internal` is always the default. A **card**
            reaches the client only when it is `client` **and its column is too** — an AND, not inheritance, because that is
            the only rule under which both of the obvious slips (dragging a shared card into an internal column; marking a
            column shared while it already holds internal cards) fail towards hiding.
        is_intake (bool): The single column a client may raise a request in. At most one per board.
        wip_limit (int | None | Unset): Advisory only, shown in the UI. ⛔ It never refuses a move: a WIP limit that
            blocks work turns a management convention into an outage on a Friday evening.
    """

    id: UUID
    board_id: UUID
    name: str
    position: int
    visibility: AgencyBoardVisibility
    is_intake: bool
    wip_limit: int | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        board_id = str(self.board_id)

        name = self.name

        position = self.position

        visibility = self.visibility.value

        is_intake = self.is_intake

        wip_limit: int | None | Unset
        if isinstance(self.wip_limit, Unset):
            wip_limit = UNSET
        else:
            wip_limit = self.wip_limit

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "board_id": board_id,
                "name": name,
                "position": position,
                "visibility": visibility,
                "is_intake": is_intake,
            }
        )
        if wip_limit is not UNSET:
            field_dict["wip_limit"] = wip_limit

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        board_id = UUID(d.pop("board_id"))

        name = d.pop("name")

        position = d.pop("position")

        visibility = AgencyBoardVisibility(d.pop("visibility"))

        is_intake = d.pop("is_intake")

        def _parse_wip_limit(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        wip_limit = _parse_wip_limit(d.pop("wip_limit", UNSET))

        agency_board_column = cls(
            id=id,
            board_id=board_id,
            name=name,
            position=position,
            visibility=visibility,
            is_intake=is_intake,
            wip_limit=wip_limit,
        )

        agency_board_column.additional_properties = d
        return agency_board_column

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
