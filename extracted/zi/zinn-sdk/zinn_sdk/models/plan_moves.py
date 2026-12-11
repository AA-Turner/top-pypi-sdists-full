from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.plan_moves_interval import PlanMovesInterval
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.plan_move import PlanMove
    from ..models.plan_move_current import PlanMoveCurrent


T = TypeVar("T", bound="PlanMoves")


@_attrs_define
class PlanMoves:
    """The plan an organization holds on one product line, and every tier it can move to.

    Attributes:
        current (None | PlanMoveCurrent): The plan they are on. Null when they hold none on this line, in which case
            `moves` is empty — there is nothing to move from.
        moves (list[PlanMove]):
        interval (PlanMovesInterval | Unset): The billing term every price in `current` and `moves` is quoted for, so a
            client can print `/mo` or `/yr` beside it. Omitted when they hold no plan on this line.
        handle_site_id (str | Unset): The site to POST a plan change to. A **handle, not a scope** — `change_plan`
            applies the new entitlements to every site the subscription entitles, so which one is used changes only whose
            page shows the new allowance first. Empty when the subscription entitles no site. Example:
            01920000-0000-7000-8000-000000000000.
    """

    current: None | PlanMoveCurrent
    moves: list[PlanMove]
    interval: PlanMovesInterval | Unset = UNSET
    handle_site_id: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.plan_move_current import PlanMoveCurrent  # noqa: PLC0415

        current: dict[str, Any] | None
        if isinstance(self.current, PlanMoveCurrent):
            current = self.current.to_dict()
        else:
            current = self.current

        moves = []
        for moves_item_data in self.moves:
            moves_item = moves_item_data.to_dict()
            moves.append(moves_item)

        interval: str | Unset = UNSET
        if not isinstance(self.interval, Unset):
            interval = self.interval.value

        handle_site_id = self.handle_site_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "current": current,
                "moves": moves,
            }
        )
        if interval is not UNSET:
            field_dict["interval"] = interval
        if handle_site_id is not UNSET:
            field_dict["handle_site_id"] = handle_site_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.plan_move import PlanMove  # noqa: PLC0415
        from ..models.plan_move_current import PlanMoveCurrent  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_current(data: object) -> None | PlanMoveCurrent:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                current_type_1 = PlanMoveCurrent.from_dict(data)

                return current_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | PlanMoveCurrent, data)

        current = _parse_current(d.pop("current"))

        moves = []
        _moves = d.pop("moves")
        for moves_item_data in _moves:
            moves_item = PlanMove.from_dict(moves_item_data)

            moves.append(moves_item)

        _interval = d.pop("interval", UNSET)
        interval: PlanMovesInterval | Unset
        if isinstance(_interval, Unset):
            interval = UNSET
        else:
            interval = PlanMovesInterval(_interval)

        handle_site_id = d.pop("handle_site_id", UNSET)

        plan_moves = cls(
            current=current,
            moves=moves,
            interval=interval,
            handle_site_id=handle_site_id,
        )

        plan_moves.additional_properties = d
        return plan_moves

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
