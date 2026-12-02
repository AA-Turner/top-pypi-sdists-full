from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.agency_board_visibility import AgencyBoardVisibility
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.agency_board_actor import AgencyBoardActor


T = TypeVar("T", bound="AgencyBoardComment")


@_attrs_define
class AgencyBoardComment:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        card_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (str):
        visibility (AgencyBoardVisibility): Who may see this object. `internal` is always the default. A **card**
            reaches the client only when it is `client` **and its column is too** — an AND, not inheritance, because that is
            the only rule under which both of the obvious slips (dragging a shared card into an internal column; marking a
            column shared while it already holds internal cards) fail towards hiding.
        created_at (datetime.datetime):
        author_id (None | Unset | UUID):
        author_is_client (bool | Unset):
        author (AgencyBoardActor | None | Unset):
    """

    id: UUID
    card_id: UUID
    body: str
    visibility: AgencyBoardVisibility
    created_at: datetime.datetime
    author_id: None | Unset | UUID = UNSET
    author_is_client: bool | Unset = UNSET
    author: AgencyBoardActor | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.agency_board_actor import AgencyBoardActor  # noqa: PLC0415

        id = str(self.id)

        card_id = str(self.card_id)

        body = self.body

        visibility = self.visibility.value

        created_at = self.created_at.isoformat()

        author_id: None | str | Unset
        if isinstance(self.author_id, Unset):
            author_id = UNSET
        elif isinstance(self.author_id, UUID):
            author_id = str(self.author_id)
        else:
            author_id = self.author_id

        author_is_client = self.author_is_client

        author: dict[str, Any] | None | Unset
        if isinstance(self.author, Unset):
            author = UNSET
        elif isinstance(self.author, AgencyBoardActor):
            author = self.author.to_dict()
        else:
            author = self.author

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "card_id": card_id,
                "body": body,
                "visibility": visibility,
                "created_at": created_at,
            }
        )
        if author_id is not UNSET:
            field_dict["author_id"] = author_id
        if author_is_client is not UNSET:
            field_dict["author_is_client"] = author_is_client
        if author is not UNSET:
            field_dict["author"] = author

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.agency_board_actor import AgencyBoardActor  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        card_id = UUID(d.pop("card_id"))

        body = d.pop("body")

        visibility = AgencyBoardVisibility(d.pop("visibility"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_author_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                author_id_type_0 = UUID(data)

                return author_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        author_id = _parse_author_id(d.pop("author_id", UNSET))

        author_is_client = d.pop("author_is_client", UNSET)

        def _parse_author(data: object) -> AgencyBoardActor | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                author_type_1 = AgencyBoardActor.from_dict(data)

                return author_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AgencyBoardActor | None | Unset, data)

        author = _parse_author(d.pop("author", UNSET))

        agency_board_comment = cls(
            id=id,
            card_id=card_id,
            body=body,
            visibility=visibility,
            created_at=created_at,
            author_id=author_id,
            author_is_client=author_is_client,
            author=author,
        )

        agency_board_comment.additional_properties = d
        return agency_board_comment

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
