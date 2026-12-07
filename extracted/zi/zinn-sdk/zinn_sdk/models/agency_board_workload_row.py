from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.agency_board_actor import AgencyBoardActor


T = TypeVar("T", bound="AgencyBoardWorkloadRow")


@_attrs_define
class AgencyBoardWorkloadRow:
    """
    Attributes:
        person (AgencyBoardActor): One person, resolved to something a human recognises. ⛔ Every `*_by` field on the
            AGENCY's side of this API carries one of these rather than a bare id — the People drawer rendered a raw UUID at
            a colleague's name until 2026-09-01, and an object with no id-shaped field to reach for is what stops that
            recurring.
        open_ (int):
        overdue (int):
        due_soon (int):
        minutes_logged (int): Minutes this person logged in the org in the last `logged_days`.
    """

    person: AgencyBoardActor
    open_: int
    overdue: int
    due_soon: int
    minutes_logged: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        person = self.person.to_dict()

        open_ = self.open_

        overdue = self.overdue

        due_soon = self.due_soon

        minutes_logged = self.minutes_logged

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "person": person,
                "open": open_,
                "overdue": overdue,
                "due_soon": due_soon,
                "minutes_logged": minutes_logged,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.agency_board_actor import AgencyBoardActor  # noqa: PLC0415

        d = dict(src_dict)
        person = AgencyBoardActor.from_dict(d.pop("person"))

        open_ = d.pop("open")

        overdue = d.pop("overdue")

        due_soon = d.pop("due_soon")

        minutes_logged = d.pop("minutes_logged")

        agency_board_workload_row = cls(
            person=person,
            open_=open_,
            overdue=overdue,
            due_soon=due_soon,
            minutes_logged=minutes_logged,
        )

        agency_board_workload_row.additional_properties = d
        return agency_board_workload_row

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
