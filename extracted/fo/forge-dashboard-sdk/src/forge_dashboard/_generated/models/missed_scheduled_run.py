from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..models.missed_scheduled_run_state import MissedScheduledRunState
from ..types import UNSET, Unset
from typing import cast
import datetime

if TYPE_CHECKING:
  from ..models.run_by_hand import RunByHand
  from ..models.schedule_run import ScheduleRun





T = TypeVar("T", bound="MissedScheduledRun")



@_attrs_define
class MissedScheduledRun:
    """ A scheduled workflow that has stopped starting runs: the same finding as
    `missed` on GET /api/v1/scheduled-workflows. One is left out, and out
    of the needs-you counts, once the newest run by hand on the default
    branch since `firstDueAt` has passed, though the schedule still hasn't
    fired. No notification is sent.

        Attributes:
            workflow (str): The workflow's file name, such as "nightly.yml".
            name (str): The workflow's name.
            url (str): The workflow's page on the forge.
            state (MissedScheduledRunState): `unknown` is a forge that doesn't say whether a workflow is turned
                off, as Forgejo doesn't, so the workflow may be. A turned off
                workflow is never listed.
            last_run_at (datetime.datetime | None): When the last scheduled run was made, null when there never was one.
            last_run_url (None | str): The forge's page for the last scheduled run that started, the
                `lastRun.url` of GET /api/v1/scheduled-workflows. Null when there
                never was one.
            first_due_at (datetime.datetime): The oldest due time no run started for.
            due_count (int): How many times it was due since. Counting stops at 1000, so 1000
                means that many or more.
            hide_id (str): Names this miss to POST /api/v1/needs-you/hide and /unhide, as kind
                `missedSchedule`. It holds over later due times and ends when the
                next scheduled run starts. Send it back as it is, and don't read
                anything into it.
            run_by_hand (RunByHand):
            last_run_by_hand (None | ScheduleRun): The newest run started by hand on the default branch since
                `firstDueAt`, the `lastRunByHand` of GET /api/v1/scheduled-workflows. A run just
                started shows up to five minutes later. Null when there is none. It
                doesn't end the miss. A passing one takes the line off this list.
            hidden (bool | Unset): True while this item is hidden. Absent otherwise.
            hidden_until (datetime.datetime | Unset): When the hide ends by itself. Absent when it has no end.
     """

    workflow: str
    name: str
    url: str
    state: MissedScheduledRunState
    last_run_at: datetime.datetime | None
    last_run_url: None | str
    first_due_at: datetime.datetime
    due_count: int
    hide_id: str
    run_by_hand: RunByHand
    last_run_by_hand: None | ScheduleRun
    hidden: bool | Unset = UNSET
    hidden_until: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        from ..models.run_by_hand import RunByHand # noqa: PLC0415
        from ..models.schedule_run import ScheduleRun # noqa: PLC0415
        workflow = self.workflow

        name = self.name

        url = self.url

        state = self.state.value

        last_run_at: None | str
        if isinstance(self.last_run_at, datetime.datetime):
            last_run_at = self.last_run_at.isoformat()
        else:
            last_run_at = self.last_run_at

        last_run_url: None | str
        last_run_url = self.last_run_url

        first_due_at = self.first_due_at.isoformat()

        due_count = self.due_count

        hide_id = self.hide_id

        run_by_hand = self.run_by_hand.to_dict()

        last_run_by_hand: dict[str, Any] | None
        if isinstance(self.last_run_by_hand, ScheduleRun):
            last_run_by_hand = self.last_run_by_hand.to_dict()
        else:
            last_run_by_hand = self.last_run_by_hand

        hidden = self.hidden

        hidden_until: str | Unset = UNSET
        if not isinstance(self.hidden_until, Unset):
            hidden_until = self.hidden_until.isoformat()


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "workflow": workflow,
            "name": name,
            "url": url,
            "state": state,
            "lastRunAt": last_run_at,
            "lastRunUrl": last_run_url,
            "firstDueAt": first_due_at,
            "dueCount": due_count,
            "hideId": hide_id,
            "runByHand": run_by_hand,
            "lastRunByHand": last_run_by_hand,
        })
        if hidden is not UNSET:
            field_dict["hidden"] = hidden
        if hidden_until is not UNSET:
            field_dict["hiddenUntil"] = hidden_until

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.run_by_hand import RunByHand # noqa: PLC0415
        from ..models.schedule_run import ScheduleRun # noqa: PLC0415
        d = dict(src_dict)
        workflow = d.pop("workflow")

        name = d.pop("name")

        url = d.pop("url")

        state = MissedScheduledRunState(d.pop("state"))




        def _parse_last_run_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_run_at_type_0 = datetime.datetime.fromisoformat(data)



                return last_run_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_run_at = _parse_last_run_at(d.pop("lastRunAt"))


        def _parse_last_run_url(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        last_run_url = _parse_last_run_url(d.pop("lastRunUrl"))


        first_due_at = datetime.datetime.fromisoformat(d.pop("firstDueAt"))




        due_count = d.pop("dueCount")

        hide_id = d.pop("hideId")

        run_by_hand = RunByHand.from_dict(d.pop("runByHand"))




        def _parse_last_run_by_hand(data: object) -> None | ScheduleRun:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                last_run_by_hand_type_0 = ScheduleRun.from_dict(data)



                return last_run_by_hand_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | ScheduleRun, data)

        last_run_by_hand = _parse_last_run_by_hand(d.pop("lastRunByHand"))


        hidden = d.pop("hidden", UNSET)

        _hidden_until = d.pop("hiddenUntil", UNSET)
        hidden_until: datetime.datetime | Unset
        if isinstance(_hidden_until,  Unset):
            hidden_until = UNSET
        else:
            hidden_until = datetime.datetime.fromisoformat(_hidden_until)




        missed_scheduled_run = cls(
            workflow=workflow,
            name=name,
            url=url,
            state=state,
            last_run_at=last_run_at,
            last_run_url=last_run_url,
            first_due_at=first_due_at,
            due_count=due_count,
            hide_id=hide_id,
            run_by_hand=run_by_hand,
            last_run_by_hand=last_run_by_hand,
            hidden=hidden,
            hidden_until=hidden_until,
        )


        missed_scheduled_run.additional_properties = d
        return missed_scheduled_run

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
