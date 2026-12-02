from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="TimeProject")


@_attrs_define
class TimeProject:
    """
    Attributes:
        id (UUID):
        name (str):
        client_id (None | UUID): The agency's client this work is for, in the agency invoicing suite. `null` means
            **internal** work — reported on, never invoiced.
        board_id (None | UUID): The agency project board this work is run on, when there is one.
        currency (str): ISO currency this project's work is billed in. On the project because an invoice has exactly one
            currency; a rate card in another currency is refused rather than converted.
        archived (bool):
        created_at (datetime.datetime):
        source_quote_id (None | Unset | UUID): The free-quote request this project was started from (docs/670 §2), or
            `null` for a project made by hand. At most one project per quote.
    """

    id: UUID
    name: str
    client_id: None | UUID
    board_id: None | UUID
    currency: str
    archived: bool
    created_at: datetime.datetime
    source_quote_id: None | Unset | UUID = UNSET

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        name = self.name

        client_id: None | str
        if isinstance(self.client_id, UUID):
            client_id = str(self.client_id)
        else:
            client_id = self.client_id

        board_id: None | str
        if isinstance(self.board_id, UUID):
            board_id = str(self.board_id)
        else:
            board_id = self.board_id

        currency = self.currency

        archived = self.archived

        created_at = self.created_at.isoformat()

        source_quote_id: None | str | Unset
        if isinstance(self.source_quote_id, Unset):
            source_quote_id = UNSET
        elif isinstance(self.source_quote_id, UUID):
            source_quote_id = str(self.source_quote_id)
        else:
            source_quote_id = self.source_quote_id

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "name": name,
                "client_id": client_id,
                "board_id": board_id,
                "currency": currency,
                "archived": archived,
                "created_at": created_at,
            }
        )
        if source_quote_id is not UNSET:
            field_dict["source_quote_id"] = source_quote_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        name = d.pop("name")

        def _parse_client_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                client_id_type_0 = UUID(data)

                return client_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        client_id = _parse_client_id(d.pop("client_id"))

        def _parse_board_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                board_id_type_0 = UUID(data)

                return board_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        board_id = _parse_board_id(d.pop("board_id"))

        currency = d.pop("currency")

        archived = d.pop("archived")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_source_quote_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                source_quote_id_type_0 = UUID(data)

                return source_quote_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        source_quote_id = _parse_source_quote_id(d.pop("source_quote_id", UNSET))

        time_project = cls(
            id=id,
            name=name,
            client_id=client_id,
            board_id=board_id,
            currency=currency,
            archived=archived,
            created_at=created_at,
            source_quote_id=source_quote_id,
        )

        return time_project
