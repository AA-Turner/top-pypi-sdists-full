from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="TimeProjectCreate")


@_attrs_define
class TimeProjectCreate:
    """
    Attributes:
        name (str):
        client_id (None | Unset | UUID):
        board_id (None | Unset | UUID):
        currency (str | Unset):  Default: 'GBP'.
        org_id (UUID | Unset):
    """

    name: str
    client_id: None | Unset | UUID = UNSET
    board_id: None | Unset | UUID = UNSET
    currency: str | Unset = "GBP"
    org_id: UUID | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        client_id: None | str | Unset
        if isinstance(self.client_id, Unset):
            client_id = UNSET
        elif isinstance(self.client_id, UUID):
            client_id = str(self.client_id)
        else:
            client_id = self.client_id

        board_id: None | str | Unset
        if isinstance(self.board_id, Unset):
            board_id = UNSET
        elif isinstance(self.board_id, UUID):
            board_id = str(self.board_id)
        else:
            board_id = self.board_id

        currency = self.currency

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "name": name,
            }
        )
        if client_id is not UNSET:
            field_dict["client_id"] = client_id
        if board_id is not UNSET:
            field_dict["board_id"] = board_id
        if currency is not UNSET:
            field_dict["currency"] = currency
        if org_id is not UNSET:
            field_dict["org_id"] = org_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        def _parse_client_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                client_id_type_0 = UUID(data)

                return client_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        client_id = _parse_client_id(d.pop("client_id", UNSET))

        def _parse_board_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                board_id_type_0 = UUID(data)

                return board_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        board_id = _parse_board_id(d.pop("board_id", UNSET))

        currency = d.pop("currency", UNSET)

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        time_project_create = cls(
            name=name,
            client_id=client_id,
            board_id=board_id,
            currency=currency,
            org_id=org_id,
        )

        return time_project_create
