from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..models.forge import Forge
from ..models.listed_milestone_state import ListedMilestoneState
from typing import cast
import datetime






T = TypeVar("T", bound="ListedMilestone")



@_attrs_define
class ListedMilestone:
    """ 
        Attributes:
            forge (Forge):
            repo (str): "owner/repo".
            number (int): The number in the milestone's own address, as on `Milestone`.
            title (str):
            description (str): The milestone's description as written, empty when it has none.
            state (ListedMilestoneState):
            due_on (datetime.date | None): The due date as a calendar date, or null when there is none. Show it
                as it is; don't convert it to another timezone.
            open_count (int): Open issues in the milestone, pull requests not counted.
            closed_count (int): Closed issues in the milestone, pull requests not counted.
            url (str): The milestone's page on its forge.
            updated_at (datetime.datetime): When the forge last changed the milestone or its counts.
     """

    forge: Forge
    repo: str
    number: int
    title: str
    description: str
    state: ListedMilestoneState
    due_on: datetime.date | None
    open_count: int
    closed_count: int
    url: str
    updated_at: datetime.datetime





    def to_dict(self) -> dict[str, Any]:
        forge = self.forge.value

        repo = self.repo

        number = self.number

        title = self.title

        description = self.description

        state = self.state.value

        due_on: None | str
        if isinstance(self.due_on, datetime.date):
            due_on = self.due_on.isoformat()
        else:
            due_on = self.due_on

        open_count = self.open_count

        closed_count = self.closed_count

        url = self.url

        updated_at = self.updated_at.isoformat()


        field_dict: dict[str, Any] = {}

        field_dict.update({
            "forge": forge,
            "repo": repo,
            "number": number,
            "title": title,
            "description": description,
            "state": state,
            "dueOn": due_on,
            "openCount": open_count,
            "closedCount": closed_count,
            "url": url,
            "updatedAt": updated_at,
        })

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        forge = Forge(d.pop("forge"))




        repo = d.pop("repo")

        number = d.pop("number")

        title = d.pop("title")

        description = d.pop("description")

        state = ListedMilestoneState(d.pop("state"))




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

        updated_at = datetime.datetime.fromisoformat(d.pop("updatedAt"))




        listed_milestone = cls(
            forge=forge,
            repo=repo,
            number=number,
            title=title,
            description=description,
            state=state,
            due_on=due_on,
            open_count=open_count,
            closed_count=closed_count,
            url=url,
            updated_at=updated_at,
        )

        return listed_milestone

