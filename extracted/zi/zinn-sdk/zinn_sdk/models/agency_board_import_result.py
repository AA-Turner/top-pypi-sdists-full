from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.agency_board import AgencyBoard
    from ..models.agency_board_import_result_counts import AgencyBoardImportResultCounts


T = TypeVar("T", bound="AgencyBoardImportResult")


@_attrs_define
class AgencyBoardImportResult:
    """
    Attributes:
        board (AgencyBoard):
        counts (AgencyBoardImportResultCounts):
    """

    board: AgencyBoard
    counts: AgencyBoardImportResultCounts
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        board = self.board.to_dict()

        counts = self.counts.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "board": board,
                "counts": counts,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.agency_board import AgencyBoard  # noqa: PLC0415
        from ..models.agency_board_import_result_counts import AgencyBoardImportResultCounts  # noqa: PLC0415

        d = dict(src_dict)
        board = AgencyBoard.from_dict(d.pop("board"))

        counts = AgencyBoardImportResultCounts.from_dict(d.pop("counts"))

        agency_board_import_result = cls(
            board=board,
            counts=counts,
        )

        agency_board_import_result.additional_properties = d
        return agency_board_import_result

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
