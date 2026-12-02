from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.time_project import TimeProject


T = TypeVar("T", bound="TimeProjectFromQuoteResult")


@_attrs_define
class TimeProjectFromQuoteResult:
    """
    Attributes:
        project (TimeProject):
        board_id (str):
        client_id (str):
        created (bool): FALSE when a project for this request already existed and was returned.
        price_already_billed_on (None | str | Unset): The reference of a bill already drafted straight from this
            request, when there was one — in which case the project carries no fixed price, because that bill charges it.
    """

    project: TimeProject
    board_id: str
    client_id: str
    created: bool
    price_already_billed_on: None | str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        project = self.project.to_dict()

        board_id = self.board_id

        client_id = self.client_id

        created = self.created

        price_already_billed_on: None | str | Unset
        if isinstance(self.price_already_billed_on, Unset):
            price_already_billed_on = UNSET
        else:
            price_already_billed_on = self.price_already_billed_on

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "project": project,
                "board_id": board_id,
                "client_id": client_id,
                "created": created,
            }
        )
        if price_already_billed_on is not UNSET:
            field_dict["price_already_billed_on"] = price_already_billed_on

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.time_project import TimeProject  # noqa: PLC0415

        d = dict(src_dict)
        project = TimeProject.from_dict(d.pop("project"))

        board_id = d.pop("board_id")

        client_id = d.pop("client_id")

        created = d.pop("created")

        def _parse_price_already_billed_on(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        price_already_billed_on = _parse_price_already_billed_on(d.pop("price_already_billed_on", UNSET))

        time_project_from_quote_result = cls(
            project=project,
            board_id=board_id,
            client_id=client_id,
            created=created,
            price_already_billed_on=price_already_billed_on,
        )

        return time_project_from_quote_result
