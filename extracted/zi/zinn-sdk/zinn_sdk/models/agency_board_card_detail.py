from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.agency_board_label_colour import AgencyBoardLabelColour
from ..models.agency_board_visibility import AgencyBoardVisibility
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.agency_board_comment import AgencyBoardComment
    from ..models.agency_board_label import AgencyBoardLabel
    from ..models.agency_board_question import AgencyBoardQuestion


T = TypeVar("T", bound="AgencyBoardCardDetail")


@_attrs_define
class AgencyBoardCardDetail:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        board_id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        column_id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        title (str):
        visibility (AgencyBoardVisibility): Who may see this object. `internal` is always the default. A **card**
            reaches the client only when it is `client` **and its column is too** — an AND, not inheritance, because that is
            the only rule under which both of the obvious slips (dragging a shared card into an internal column; marking a
            column shared while it already holds internal cards) fail towards hiding.
        position (int):
        body (str | Unset):
        assignee_id (None | Unset | UUID):
        due_at (datetime.datetime | None | Unset):
        start_at (datetime.datetime | None | Unset): When the work starts. Never after `due_at`.
        created_by_client (bool | Unset): Whether the client raised this card themselves.
        archived_at (datetime.datetime | None | Unset):
        cover_colour (AgencyBoardLabelColour | Unset): ⛔ A palette **token**, never a hex string. The consoles render in
            the viewer's theme and every colour the design system owns has a dark variant; a hex an agency picked in
            daylight is a white-on-white chip at night, on a screen no type, test or gate can check because the value is
            data rather than code.
        labels (list[AgencyBoardLabel] | Unset): The labels this card wears, in the board's label order. ⛔ Agency-only —
            the client's projection of a card carries no labels at all, because a label is the agency's private vocabulary
            for its own pipeline (*Chasing payment*, *Low margin*) and a card can be fine to share when the word it is filed
            under is not.
        created_at (datetime.datetime | Unset):
        updated_at (datetime.datetime | Unset):
        comments (list[AgencyBoardComment] | Unset):
        questions (list[AgencyBoardQuestion] | Unset):
    """

    id: UUID
    board_id: UUID
    column_id: UUID
    title: str
    visibility: AgencyBoardVisibility
    position: int
    body: str | Unset = UNSET
    assignee_id: None | Unset | UUID = UNSET
    due_at: datetime.datetime | None | Unset = UNSET
    start_at: datetime.datetime | None | Unset = UNSET
    created_by_client: bool | Unset = UNSET
    archived_at: datetime.datetime | None | Unset = UNSET
    cover_colour: AgencyBoardLabelColour | Unset = UNSET
    labels: list[AgencyBoardLabel] | Unset = UNSET
    created_at: datetime.datetime | Unset = UNSET
    updated_at: datetime.datetime | Unset = UNSET
    comments: list[AgencyBoardComment] | Unset = UNSET
    questions: list[AgencyBoardQuestion] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        board_id = str(self.board_id)

        column_id = str(self.column_id)

        title = self.title

        visibility = self.visibility.value

        position = self.position

        body = self.body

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

        created_by_client = self.created_by_client

        archived_at: None | str | Unset
        if isinstance(self.archived_at, Unset):
            archived_at = UNSET
        elif isinstance(self.archived_at, datetime.datetime):
            archived_at = self.archived_at.isoformat()
        else:
            archived_at = self.archived_at

        cover_colour: str | Unset = UNSET
        if not isinstance(self.cover_colour, Unset):
            cover_colour = self.cover_colour.value

        labels: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.labels, Unset):
            labels = []
            for labels_item_data in self.labels:
                labels_item = labels_item_data.to_dict()
                labels.append(labels_item)

        created_at: str | Unset = UNSET
        if not isinstance(self.created_at, Unset):
            created_at = self.created_at.isoformat()

        updated_at: str | Unset = UNSET
        if not isinstance(self.updated_at, Unset):
            updated_at = self.updated_at.isoformat()

        comments: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.comments, Unset):
            comments = []
            for comments_item_data in self.comments:
                comments_item = comments_item_data.to_dict()
                comments.append(comments_item)

        questions: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.questions, Unset):
            questions = []
            for questions_item_data in self.questions:
                questions_item = questions_item_data.to_dict()
                questions.append(questions_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "board_id": board_id,
                "column_id": column_id,
                "title": title,
                "visibility": visibility,
                "position": position,
            }
        )
        if body is not UNSET:
            field_dict["body"] = body
        if assignee_id is not UNSET:
            field_dict["assignee_id"] = assignee_id
        if due_at is not UNSET:
            field_dict["due_at"] = due_at
        if start_at is not UNSET:
            field_dict["start_at"] = start_at
        if created_by_client is not UNSET:
            field_dict["created_by_client"] = created_by_client
        if archived_at is not UNSET:
            field_dict["archived_at"] = archived_at
        if cover_colour is not UNSET:
            field_dict["cover_colour"] = cover_colour
        if labels is not UNSET:
            field_dict["labels"] = labels
        if created_at is not UNSET:
            field_dict["created_at"] = created_at
        if updated_at is not UNSET:
            field_dict["updated_at"] = updated_at
        if comments is not UNSET:
            field_dict["comments"] = comments
        if questions is not UNSET:
            field_dict["questions"] = questions

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.agency_board_comment import AgencyBoardComment  # noqa: PLC0415
        from ..models.agency_board_label import AgencyBoardLabel  # noqa: PLC0415
        from ..models.agency_board_question import AgencyBoardQuestion  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        board_id = UUID(d.pop("board_id"))

        column_id = UUID(d.pop("column_id"))

        title = d.pop("title")

        visibility = AgencyBoardVisibility(d.pop("visibility"))

        position = d.pop("position")

        body = d.pop("body", UNSET)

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

        created_by_client = d.pop("created_by_client", UNSET)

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

        _cover_colour = d.pop("cover_colour", UNSET)
        cover_colour: AgencyBoardLabelColour | Unset
        if isinstance(_cover_colour, Unset):
            cover_colour = UNSET
        else:
            cover_colour = AgencyBoardLabelColour(_cover_colour)

        _labels = d.pop("labels", UNSET)
        labels: list[AgencyBoardLabel] | Unset = UNSET
        if _labels is not UNSET:
            labels = []
            for labels_item_data in _labels:
                labels_item = AgencyBoardLabel.from_dict(labels_item_data)

                labels.append(labels_item)

        _created_at = d.pop("created_at", UNSET)
        created_at: datetime.datetime | Unset
        if isinstance(_created_at, Unset):
            created_at = UNSET
        else:
            created_at = datetime.datetime.fromisoformat(_created_at)

        _updated_at = d.pop("updated_at", UNSET)
        updated_at: datetime.datetime | Unset
        if isinstance(_updated_at, Unset):
            updated_at = UNSET
        else:
            updated_at = datetime.datetime.fromisoformat(_updated_at)

        _comments = d.pop("comments", UNSET)
        comments: list[AgencyBoardComment] | Unset = UNSET
        if _comments is not UNSET:
            comments = []
            for comments_item_data in _comments:
                comments_item = AgencyBoardComment.from_dict(comments_item_data)

                comments.append(comments_item)

        _questions = d.pop("questions", UNSET)
        questions: list[AgencyBoardQuestion] | Unset = UNSET
        if _questions is not UNSET:
            questions = []
            for questions_item_data in _questions:
                questions_item = AgencyBoardQuestion.from_dict(questions_item_data)

                questions.append(questions_item)

        agency_board_card_detail = cls(
            id=id,
            board_id=board_id,
            column_id=column_id,
            title=title,
            visibility=visibility,
            position=position,
            body=body,
            assignee_id=assignee_id,
            due_at=due_at,
            start_at=start_at,
            created_by_client=created_by_client,
            archived_at=archived_at,
            cover_colour=cover_colour,
            labels=labels,
            created_at=created_at,
            updated_at=updated_at,
            comments=comments,
            questions=questions,
        )

        agency_board_card_detail.additional_properties = d
        return agency_board_card_detail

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
