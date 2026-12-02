from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_cross_budget_move import AdsCrossBudgetMove


T = TypeVar("T", bound="AdsCrossBudgetLastApplyType0")


@_attrs_define
class AdsCrossBudgetLastApplyType0:
    """
    Attributes:
        at (datetime.datetime | None):
        by (None | str):
        moves (list[AdsCrossBudgetMove]):
        undone_at (datetime.datetime | None):
        can_undo (bool):
    """

    at: datetime.datetime | None
    by: None | str
    moves: list[AdsCrossBudgetMove]
    undone_at: datetime.datetime | None
    can_undo: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        at: None | str
        if isinstance(self.at, datetime.datetime):
            at = self.at.isoformat()
        else:
            at = self.at

        by: None | str
        by = self.by

        moves = []
        for moves_item_data in self.moves:
            moves_item = moves_item_data.to_dict()
            moves.append(moves_item)

        undone_at: None | str
        if isinstance(self.undone_at, datetime.datetime):
            undone_at = self.undone_at.isoformat()
        else:
            undone_at = self.undone_at

        can_undo = self.can_undo

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "at": at,
                "by": by,
                "moves": moves,
                "undone_at": undone_at,
                "can_undo": can_undo,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_cross_budget_move import AdsCrossBudgetMove  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                at_type_0 = datetime.datetime.fromisoformat(data)

                return at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        at = _parse_at(d.pop("at"))

        def _parse_by(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        by = _parse_by(d.pop("by"))

        moves = []
        _moves = d.pop("moves")
        for moves_item_data in _moves:
            moves_item = AdsCrossBudgetMove.from_dict(moves_item_data)

            moves.append(moves_item)

        def _parse_undone_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                undone_at_type_0 = datetime.datetime.fromisoformat(data)

                return undone_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        undone_at = _parse_undone_at(d.pop("undone_at"))

        can_undo = d.pop("can_undo")

        ads_cross_budget_last_apply_type_0 = cls(
            at=at,
            by=by,
            moves=moves,
            undone_at=undone_at,
            can_undo=can_undo,
        )

        ads_cross_budget_last_apply_type_0.additional_properties = d
        return ads_cross_budget_last_apply_type_0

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
