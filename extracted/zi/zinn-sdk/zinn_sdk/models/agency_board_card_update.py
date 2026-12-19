from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.agency_board_card_update_cover_colour import AgencyBoardCardUpdateCoverColour
from ..models.agency_board_visibility import AgencyBoardVisibility
from ..types import UNSET, Unset

T = TypeVar("T", bound="AgencyBoardCardUpdate")


@_attrs_define
class AgencyBoardCardUpdate:
    """
    Attributes:
        title (str | Unset):
        body (str | Unset):
        visibility (AgencyBoardVisibility | Unset): Who may see this object. `internal` is always the default. A
            **card** reaches the client only when it is `client` **and its column is too** — an AND, not inheritance,
            because that is the only rule under which both of the obvious slips (dragging a shared card into an internal
            column; marking a column shared while it already holds internal cards) fail towards hiding.
        assignee_id (None | Unset | UUID):
        due_at (datetime.datetime | None | Unset):
        start_at (datetime.datetime | None | Unset): When the work starts; `null` clears it. Refused with 422 when it
            would fall after the due date (checked against the due date already on the card too).
        cover_colour (AgencyBoardCardUpdateCoverColour | Unset): A palette token, or the empty string to clear the
            cover. ⛔ The empty string is the CLEAR rather than `null`, so there is exactly one spelling of "no cover".
    """

    title: str | Unset = UNSET
    body: str | Unset = UNSET
    visibility: AgencyBoardVisibility | Unset = UNSET
    assignee_id: None | Unset | UUID = UNSET
    due_at: datetime.datetime | None | Unset = UNSET
    start_at: datetime.datetime | None | Unset = UNSET
    cover_colour: AgencyBoardCardUpdateCoverColour | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        title = self.title

        body = self.body

        visibility: str | Unset = UNSET
        if not isinstance(self.visibility, Unset):
            visibility = self.visibility.value

        assignee_id: None | str | Unset
        if isinstance(self.assignee_id, Unset):
            assignee_id = UNSET
        elif isinstance(self.assignee_id, UUID):
            assignee_id = str(self.assignee_id)
        else:
            assignee_id = self.assignee_id

        due_at: None | str | Unset
        if isinstance(self.due_at, Unset):
            due_at = UNSET
        elif isinstance(self.due_at, datetime.datetime):
            due_at = self.due_at.isoformat()
        else:
            due_at = self.due_at

        start_at: None | str | Unset
        if isinstance(self.start_at, Unset):
            start_at = UNSET
        elif isinstance(self.start_at, datetime.datetime):
            start_at = self.start_at.isoformat()
        else:
            start_at = self.start_at

        cover_colour: str | Unset = UNSET
        if not isinstance(self.cover_colour, Unset):
            cover_colour = self.cover_colour.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if title is not UNSET:
            field_dict["title"] = title
        if body is not UNSET:
            field_dict["body"] = body
        if visibility is not UNSET:
            field_dict["visibility"] = visibility
        if assignee_id is not UNSET:
            field_dict["assignee_id"] = assignee_id
        if due_at is not UNSET:
            field_dict["due_at"] = due_at
        if start_at is not UNSET:
            field_dict["start_at"] = start_at
        if cover_colour is not UNSET:
            field_dict["cover_colour"] = cover_colour

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        title = d.pop("title", UNSET)

        body = d.pop("body", UNSET)

        _visibility = d.pop("visibility", UNSET)
        visibility: AgencyBoardVisibility | Unset
        if isinstance(_visibility, Unset):
            visibility = UNSET
        else:
            visibility = AgencyBoardVisibility(_visibility)

        def _parse_assignee_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                assignee_id_type_0 = UUID(data)

                return assignee_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        assignee_id = _parse_assignee_id(d.pop("assignee_id", UNSET))

        def _parse_due_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                due_at_type_0 = datetime.datetime.fromisoformat(data)

                return due_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        due_at = _parse_due_at(d.pop("due_at", UNSET))

        def _parse_start_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                start_at_type_0 = datetime.datetime.fromisoformat(data)

                return start_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        start_at = _parse_start_at(d.pop("start_at", UNSET))

        _cover_colour = d.pop("cover_colour", UNSET)
        cover_colour: AgencyBoardCardUpdateCoverColour | Unset
        if isinstance(_cover_colour, Unset):
            cover_colour = UNSET
        else:
            cover_colour = AgencyBoardCardUpdateCoverColour(_cover_colour)

        agency_board_card_update = cls(
            title=title,
            body=body,
            visibility=visibility,
            assignee_id=assignee_id,
            due_at=due_at,
            start_at=start_at,
            cover_colour=cover_colour,
        )

        agency_board_card_update.additional_properties = d
        return agency_board_card_update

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
