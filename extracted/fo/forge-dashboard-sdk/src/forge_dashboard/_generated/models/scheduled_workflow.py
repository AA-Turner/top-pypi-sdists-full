from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..models.forge import Forge
from ..models.schedule_reason import ScheduleReason
from ..models.scheduled_workflow_last_run_status import ScheduledWorkflowLastRunStatus
from ..models.scheduled_workflow_state import ScheduledWorkflowState
from ..types import UNSET, Unset
from typing import cast
import datetime

if TYPE_CHECKING:
  from ..models.missed_schedule import MissedSchedule
  from ..models.run_by_hand import RunByHand
  from ..models.schedule_line import ScheduleLine
  from ..models.schedule_run import ScheduleRun
  from ..models.scheduled_rerun import ScheduledRerun





T = TypeVar("T", bound="ScheduledWorkflow")



@_attrs_define
class ScheduledWorkflow:
    """ 
        Attributes:
            forge (Forge):
            full_name (str): "owner/repo".
            workflow (str): The workflow's file name, such as "nightly.yml".
            name (str): The workflow's name, or its file name when it has none.
            url (str): The workflow's page on the forge.
            schedules (list[ScheduleLine]): The cron lines, as written, in the file's order. At most 20.
            state (ScheduledWorkflowState): Whether the forge runs it. GitHub turns a workflow off after a
                stretch of inactivity, by hand, or in a fork. Forgejo's API has no
                workflow state, so it is `unknown` there. A `disabledInactivity`
                one is also listed under Needs you, as `inactiveSchedules` on GET
                /api/v1/main-branches.
            dispatchable (bool): True when the workflow can also be run by hand.
            since (datetime.datetime): When the server first saw the workflow with these cron lines, or saw
                it turned back on. A time due before this says nothing.
            next_run_at (datetime.datetime | None): The earliest time any line is next due. Null when the workflow is
                turned off, when a line can't be read, or when every line runs on
                an interval. An interval line among others is left out of it.
            last_run_status (ScheduledWorkflowLastRunStatus): `run`: `lastRun` is the newest scheduled run. `none`: there is
                none.
                `unknown`: it could not be read, see `lastRunReason`; a `lastRun`
                beside it is from the read at `lastRunReadAt`.
            last_run_read_at (datetime.datetime | None): When the last run was last read, null if never.
            last_run (None | ScheduleRun):
            failing_since (datetime.datetime | None): When the streak of failures began, while `lastRun` failed. Null
                otherwise, or when the server didn't see it start.
            rerun (None | ScheduledRerun): Whether the failed run held for this workflow can be rerun with POST
                /api/v1/scheduled-workflows/rerun-checks. Null when no failed run is
                held, or when lastRun passed and is newer than it: a higher run id,
                or the same run finished later. An older pass hides nothing.
            missed (MissedSchedule | None): Set when a run that was due more than 24 hours ago on GitHub (which
                starts scheduled runs hours late), or two hours on Forgejo, never
                started,
                as of `lastRunReadAt`. Due times since the last scheduled run was
                made are counted, and none before `since`. A run started by hand,
                or a rerun, changes nothing. Null otherwise, and always null when
                `lastRunStatus` is `unknown`, the workflow is turned off, a run
                waits for approval, or a line has an `error`. Forgejo doesn't say
                whether a workflow is turned off, so a missed one there may be.
            run_by_hand (None | RunByHand): Whether to offer a run by hand, with `POST /api/v1/workflows/run`.
                Set when `missed` is set, or `lastRunStatus` is `none`. Null
                otherwise.
            last_run_by_hand (None | ScheduleRun): The newest run started by hand (the `workflow_dispatch` event) on the
                default branch. With `runByHand` set, it is one since
                `missed.firstDueAt`, or since `since` when no schedule has run it.
                When there is none and the last scheduled run failed, it is one
                since that failure, so one started before `missed.firstDueAt` is
                of the failure and not the miss. On any other row it is one made
                since the workflow's scheduled run failed. It ends neither a miss
                nor a failure: only a scheduled run does, or for a failure a rerun.
                A passing one since `missed.firstDueAt` takes the workflow off
                `missedSchedules` on GET /api/v1/main-branches.
                It is collected in the background like `lastRun`, so a run just
                started shows up to five minutes later. Null when there is none. On
                Forgejo it is looked for among the workflow's newest 150 runs.
            last_run_reason (ScheduleReason | Unset): Why something isn't known: not read yet, the request budget is spent,
                the read failed, or the run is further back than the server looks.
     """

    forge: Forge
    full_name: str
    workflow: str
    name: str
    url: str
    schedules: list[ScheduleLine]
    state: ScheduledWorkflowState
    dispatchable: bool
    since: datetime.datetime
    next_run_at: datetime.datetime | None
    last_run_status: ScheduledWorkflowLastRunStatus
    last_run_read_at: datetime.datetime | None
    last_run: None | ScheduleRun
    failing_since: datetime.datetime | None
    rerun: None | ScheduledRerun
    missed: MissedSchedule | None
    run_by_hand: None | RunByHand
    last_run_by_hand: None | ScheduleRun
    last_run_reason: ScheduleReason | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        from ..models.missed_schedule import MissedSchedule # noqa: PLC0415
        from ..models.run_by_hand import RunByHand # noqa: PLC0415
        from ..models.schedule_line import ScheduleLine # noqa: PLC0415
        from ..models.schedule_run import ScheduleRun # noqa: PLC0415
        from ..models.scheduled_rerun import ScheduledRerun # noqa: PLC0415
        forge = self.forge.value

        full_name = self.full_name

        workflow = self.workflow

        name = self.name

        url = self.url

        schedules = []
        for schedules_item_data in self.schedules:
            schedules_item = schedules_item_data.to_dict()
            schedules.append(schedules_item)



        state = self.state.value

        dispatchable = self.dispatchable

        since = self.since.isoformat()

        next_run_at: None | str
        if isinstance(self.next_run_at, datetime.datetime):
            next_run_at = self.next_run_at.isoformat()
        else:
            next_run_at = self.next_run_at

        last_run_status = self.last_run_status.value

        last_run_read_at: None | str
        if isinstance(self.last_run_read_at, datetime.datetime):
            last_run_read_at = self.last_run_read_at.isoformat()
        else:
            last_run_read_at = self.last_run_read_at

        last_run: dict[str, Any] | None
        if isinstance(self.last_run, ScheduleRun):
            last_run = self.last_run.to_dict()
        else:
            last_run = self.last_run

        failing_since: None | str
        if isinstance(self.failing_since, datetime.datetime):
            failing_since = self.failing_since.isoformat()
        else:
            failing_since = self.failing_since

        rerun: dict[str, Any] | None
        if isinstance(self.rerun, ScheduledRerun):
            rerun = self.rerun.to_dict()
        else:
            rerun = self.rerun

        missed: dict[str, Any] | None
        if isinstance(self.missed, MissedSchedule):
            missed = self.missed.to_dict()
        else:
            missed = self.missed

        run_by_hand: dict[str, Any] | None
        if isinstance(self.run_by_hand, RunByHand):
            run_by_hand = self.run_by_hand.to_dict()
        else:
            run_by_hand = self.run_by_hand

        last_run_by_hand: dict[str, Any] | None
        if isinstance(self.last_run_by_hand, ScheduleRun):
            last_run_by_hand = self.last_run_by_hand.to_dict()
        else:
            last_run_by_hand = self.last_run_by_hand

        last_run_reason: str | Unset = UNSET
        if not isinstance(self.last_run_reason, Unset):
            last_run_reason = self.last_run_reason.value



        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "forge": forge,
            "fullName": full_name,
            "workflow": workflow,
            "name": name,
            "url": url,
            "schedules": schedules,
            "state": state,
            "dispatchable": dispatchable,
            "since": since,
            "nextRunAt": next_run_at,
            "lastRunStatus": last_run_status,
            "lastRunReadAt": last_run_read_at,
            "lastRun": last_run,
            "failingSince": failing_since,
            "rerun": rerun,
            "missed": missed,
            "runByHand": run_by_hand,
            "lastRunByHand": last_run_by_hand,
        })
        if last_run_reason is not UNSET:
            field_dict["lastRunReason"] = last_run_reason

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.missed_schedule import MissedSchedule # noqa: PLC0415
        from ..models.run_by_hand import RunByHand # noqa: PLC0415
        from ..models.schedule_line import ScheduleLine # noqa: PLC0415
        from ..models.schedule_run import ScheduleRun # noqa: PLC0415
        from ..models.scheduled_rerun import ScheduledRerun # noqa: PLC0415
        d = dict(src_dict)
        forge = Forge(d.pop("forge"))




        full_name = d.pop("fullName")

        workflow = d.pop("workflow")

        name = d.pop("name")

        url = d.pop("url")

        schedules = []
        _schedules = d.pop("schedules")
        for schedules_item_data in (_schedules):
            schedules_item = ScheduleLine.from_dict(schedules_item_data)



            schedules.append(schedules_item)


        state = ScheduledWorkflowState(d.pop("state"))




        dispatchable = d.pop("dispatchable")

        since = datetime.datetime.fromisoformat(d.pop("since"))




        def _parse_next_run_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                next_run_at_type_0 = datetime.datetime.fromisoformat(data)



                return next_run_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        next_run_at = _parse_next_run_at(d.pop("nextRunAt"))


        last_run_status = ScheduledWorkflowLastRunStatus(d.pop("lastRunStatus"))




        def _parse_last_run_read_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_run_read_at_type_0 = datetime.datetime.fromisoformat(data)



                return last_run_read_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_run_read_at = _parse_last_run_read_at(d.pop("lastRunReadAt"))


        def _parse_last_run(data: object) -> None | ScheduleRun:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                last_run_type_0 = ScheduleRun.from_dict(data)



                return last_run_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | ScheduleRun, data)

        last_run = _parse_last_run(d.pop("lastRun"))


        def _parse_failing_since(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                failing_since_type_0 = datetime.datetime.fromisoformat(data)



                return failing_since_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        failing_since = _parse_failing_since(d.pop("failingSince"))


        def _parse_rerun(data: object) -> None | ScheduledRerun:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                rerun_type_0 = ScheduledRerun.from_dict(data)



                return rerun_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | ScheduledRerun, data)

        rerun = _parse_rerun(d.pop("rerun"))


        def _parse_missed(data: object) -> MissedSchedule | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                missed_type_0 = MissedSchedule.from_dict(data)



                return missed_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(MissedSchedule | None, data)

        missed = _parse_missed(d.pop("missed"))


        def _parse_run_by_hand(data: object) -> None | RunByHand:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                run_by_hand_type_0 = RunByHand.from_dict(data)



                return run_by_hand_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | RunByHand, data)

        run_by_hand = _parse_run_by_hand(d.pop("runByHand"))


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


        _last_run_reason = d.pop("lastRunReason", UNSET)
        last_run_reason: ScheduleReason | Unset
        if isinstance(_last_run_reason,  Unset):
            last_run_reason = UNSET
        else:
            last_run_reason = ScheduleReason(_last_run_reason)




        scheduled_workflow = cls(
            forge=forge,
            full_name=full_name,
            workflow=workflow,
            name=name,
            url=url,
            schedules=schedules,
            state=state,
            dispatchable=dispatchable,
            since=since,
            next_run_at=next_run_at,
            last_run_status=last_run_status,
            last_run_read_at=last_run_read_at,
            last_run=last_run,
            failing_since=failing_since,
            rerun=rerun,
            missed=missed,
            run_by_hand=run_by_hand,
            last_run_by_hand=last_run_by_hand,
            last_run_reason=last_run_reason,
        )


        scheduled_workflow.additional_properties = d
        return scheduled_workflow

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
