from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..models.milestone_state import MilestoneState
from typing import cast
import datetime






T = TypeVar("T", bound="Milestone")



@_attrs_define
class Milestone:
    """ 
        Attributes:
            number (int): The number in the milestone's own address. GitHub numbers
                milestones per repository. Forgejo's is the milestone's ID, unique
                across the instance.
            title (str):
            state (MilestoneState):
            due_on (datetime.date | None): The due date as a calendar date, or null when there is none. It is
                the date the forge holds, so show it as it is and don't convert it
                to another timezone.
            open_count (int): Open issues in the milestone, pull requests not counted, so it
                agrees with the issues the milestone's dialog lists. Both counts
                are as of the last time one of the milestone's issues was read. A
                GitHub poll between full reads asks only for changed issues, so a
                pull request joining, leaving or closing moves the counts only once
                one of those issues is read again.
            closed_count (int): Closed issues in the milestone, pull requests not counted.
            url (str): The milestone's page on its forge.
     """

    number: int
    title: str
    state: MilestoneState
    due_on: datetime.date | None
    open_count: int
    closed_count: int
    url: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        number = self.number

        title = self.title

        state = self.state.value

        due_on: None | str
        if isinstance(self.due_on, datetime.date):
            due_on = self.due_on.isoformat()
        else:
            due_on = self.due_on

        open_count = self.open_count

        closed_count = self.closed_count

        url = self.url


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "number": number,
            "title": title,
            "state": state,
            "dueOn": due_on,
            "openCount": open_count,
            "closedCount": closed_count,
            "url": url,
        })

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        number = d.pop("number")

        title = d.pop("title")

        state = MilestoneState(d.pop("state"))




        def _parse_due_on(data: object) -> datetime.date | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                due_on_type_0 = datetime.date.fromisoformat(data)



                return due_on_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None, data)

        due_on = _parse_due_on(d.pop("dueOn"))


        open_count = d.pop("openCount")

        closed_count = d.pop("closedCount")

        url = d.pop("url")

        milestone = cls(
            number=number,
            title=title,
            state=state,
            due_on=due_on,
            open_count=open_count,
            closed_count=closed_count,
            url=url,
        )


        milestone.additional_properties = d
        return milestone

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
