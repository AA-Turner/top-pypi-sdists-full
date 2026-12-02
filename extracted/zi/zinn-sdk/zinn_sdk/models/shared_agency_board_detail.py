from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.shared_agency_board_attachment import SharedAgencyBoardAttachment
    from ..models.shared_agency_board_card import SharedAgencyBoardCard
    from ..models.shared_agency_board_column import SharedAgencyBoardColumn
    from ..models.shared_agency_board_comment import SharedAgencyBoardComment
    from ..models.shared_agency_board_question import SharedAgencyBoardQuestion


T = TypeVar("T", bound="SharedAgencyBoardDetail")


@_attrs_define
class SharedAgencyBoardDetail:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        name (str):
        columns (list[SharedAgencyBoardColumn]):
        cards (list[SharedAgencyBoardCard]):
        description (str | Unset):
        open_question_count (int | Unset):
        intake_column_id (None | Unset | UUID):
        comments (list[SharedAgencyBoardComment] | Unset):
        questions (list[SharedAgencyBoardQuestion] | Unset):
        attachments (list[SharedAgencyBoardAttachment] | Unset):
    """

    id: UUID
    name: str
    columns: list[SharedAgencyBoardColumn]
    cards: list[SharedAgencyBoardCard]
    description: str | Unset = UNSET
    open_question_count: int | Unset = UNSET
    intake_column_id: None | Unset | UUID = UNSET
    comments: list[SharedAgencyBoardComment] | Unset = UNSET
    questions: list[SharedAgencyBoardQuestion] | Unset = UNSET
    attachments: list[SharedAgencyBoardAttachment] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        name = self.name

        columns = []
        for columns_item_data in self.columns:
            columns_item = columns_item_data.to_dict()
            columns.append(columns_item)

        cards = []
        for cards_item_data in self.cards:
            cards_item = cards_item_data.to_dict()
            cards.append(cards_item)

        description = self.description

        open_question_count = self.open_question_count

        intake_column_id: None | str | Unset
        if isinstance(self.intake_column_id, Unset):
            intake_column_id = UNSET
        elif isinstance(self.intake_column_id, UUID):
            intake_column_id = str(self.intake_column_id)
        else:
            intake_column_id = self.intake_column_id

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

        attachments: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.attachments, Unset):
            attachments = []
            for attachments_item_data in self.attachments:
                attachments_item = attachments_item_data.to_dict()
                attachments.append(attachments_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "columns": columns,
                "cards": cards,
            }
        )
        if description is not UNSET:
            field_dict["description"] = description
        if open_question_count is not UNSET:
            field_dict["open_question_count"] = open_question_count
        if intake_column_id is not UNSET:
            field_dict["intake_column_id"] = intake_column_id
        if comments is not UNSET:
            field_dict["comments"] = comments
        if questions is not UNSET:
            field_dict["questions"] = questions
        if attachments is not UNSET:
            field_dict["attachments"] = attachments

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.shared_agency_board_attachment import SharedAgencyBoardAttachment  # noqa: PLC0415
        from ..models.shared_agency_board_card import SharedAgencyBoardCard  # noqa: PLC0415
        from ..models.shared_agency_board_column import SharedAgencyBoardColumn  # noqa: PLC0415
        from ..models.shared_agency_board_comment import SharedAgencyBoardComment  # noqa: PLC0415
        from ..models.shared_agency_board_question import SharedAgencyBoardQuestion  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        name = d.pop("name")

        columns = []
        _columns = d.pop("columns")
        for columns_item_data in _columns:
            columns_item = SharedAgencyBoardColumn.from_dict(columns_item_data)

            columns.append(columns_item)

        cards = []
        _cards = d.pop("cards")
        for cards_item_data in _cards:
            cards_item = SharedAgencyBoardCard.from_dict(cards_item_data)

            cards.append(cards_item)

        description = d.pop("description", UNSET)

        open_question_count = d.pop("open_question_count", UNSET)

        def _parse_intake_column_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                intake_column_id_type_0 = UUID(data)

                return intake_column_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        intake_column_id = _parse_intake_column_id(d.pop("intake_column_id", UNSET))

        _comments = d.pop("comments", UNSET)
        comments: list[SharedAgencyBoardComment] | Unset = UNSET
        if _comments is not UNSET:
            comments = []
            for comments_item_data in _comments:
                comments_item = SharedAgencyBoardComment.from_dict(comments_item_data)

                comments.append(comments_item)

        _questions = d.pop("questions", UNSET)
        questions: list[SharedAgencyBoardQuestion] | Unset = UNSET
        if _questions is not UNSET:
            questions = []
            for questions_item_data in _questions:
                questions_item = SharedAgencyBoardQuestion.from_dict(questions_item_data)

                questions.append(questions_item)

        _attachments = d.pop("attachments", UNSET)
        attachments: list[SharedAgencyBoardAttachment] | Unset = UNSET
        if _attachments is not UNSET:
            attachments = []
            for attachments_item_data in _attachments:
                attachments_item = SharedAgencyBoardAttachment.from_dict(attachments_item_data)

                attachments.append(attachments_item)

        shared_agency_board_detail = cls(
            id=id,
            name=name,
            columns=columns,
            cards=cards,
            description=description,
            open_question_count=open_question_count,
            intake_column_id=intake_column_id,
            comments=comments,
            questions=questions,
            attachments=attachments,
        )

        shared_agency_board_detail.additional_properties = d
        return shared_agency_board_detail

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
