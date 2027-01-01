from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..types import UNSET, Unset
from typing import cast
import datetime

if TYPE_CHECKING:
  from ..models.schedule_run import ScheduleRun
  from ..models.scheduled_rerun import ScheduledRerun





T = TypeVar("T", bound="ScheduledFailure")



@_attrs_define
class ScheduledFailure:
    """ A scheduled workflow whose newest finished run failed.

        Attributes:
            hide_id (str): Names this workflow's streak of failures to POST
                /api/v1/needs-you/hide and /unhide, as kind `scheduledFailure`. It
                holds over later failed runs, and over cancelled and skipped ones. A
                failure after a run that passed has another one. Send it back as it
                is, and don't read anything into it.
            workflow (str): The workflow's file name, such as "nightly.yml".
            name (str): The workflow's name. Its file name while the server hasn't read
                the repository's workflows.
            url (str): The failed run's page on the forge.
            commit (str): The commit the run was on.
            finished_at (datetime.datetime | None): When the run finished, or null when the forge didn't say.
            last_run_by_hand (None | ScheduleRun): The newest run started by hand (the `workflow_dispatch` event) on
                the default branch since this run finished, or since a newer
                failure of the workflow. A passing one doesn't clear the failure: only a scheduled run or a rerun does. It is
                collected in the background, so it shows up to five minutes later.
                Null when there is none, or `finishedAt` is null. On Forgejo it is
                looked for among the workflow's newest 150 runs.
            hidden (bool | Unset): True while this item is hidden. Absent otherwise.
            hidden_until (datetime.datetime | Unset): When the hide ends by itself. Absent when it has no end.
            rerun (ScheduledRerun | Unset): Whether a failed scheduled run can be rerun with POST
                /api/v1/scheduled-workflows/rerun-checks, going by what the server
                already knows. It doesn't ask the forge, so a connection that lacks the
                permission to rerun still says it is available.
     """

    hide_id: str
    workflow: str
    name: str
    url: str
    commit: str
    finished_at: datetime.datetime | None
    last_run_by_hand: None | ScheduleRun
    hidden: bool | Unset = UNSET
    hidden_until: datetime.datetime | Unset = UNSET
    rerun: ScheduledRerun | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        from ..models.schedule_run import ScheduleRun # noqa: PLC0415
        from ..models.scheduled_rerun import ScheduledRerun # noqa: PLC0415
        hide_id = self.hide_id

        workflow = self.workflow

        name = self.name

        url = self.url

        commit = self.commit

        finished_at: None | str
        if isinstance(self.finished_at, datetime.datetime):
            finished_at = self.finished_at.isoformat()
        else:
            finished_at = self.finished_at

        last_run_by_hand: dict[str, Any] | None
        if isinstance(self.last_run_by_hand, ScheduleRun):
            last_run_by_hand = self.last_run_by_hand.to_dict()
        else:
            last_run_by_hand = self.last_run_by_hand

        hidden = self.hidden

        hidden_until: str | Unset = UNSET
        if not isinstance(self.hidden_until, Unset):
            hidden_until = self.hidden_until.isoformat()

        rerun: dict[str, Any] | Unset = UNSET
        if not isinstance(self.rerun, Unset):
            rerun = self.rerun.to_dict()


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "hideId": hide_id,
            "workflow": workflow,
            "name": name,
            "url": url,
            "commit": commit,
            "finishedAt": finished_at,
            "lastRunByHand": last_run_by_hand,
        })
        if hidden is not UNSET:
            field_dict["hidden"] = hidden
        if hidden_until is not UNSET:
            field_dict["hiddenUntil"] = hidden_until
        if rerun is not UNSET:
            field_dict["rerun"] = rerun

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.schedule_run import ScheduleRun # noqa: PLC0415
        from ..models.scheduled_rerun import ScheduledRerun # noqa: PLC0415
        d = dict(src_dict)
        hide_id = d.pop("hideId")

        workflow = d.pop("workflow")

        name = d.pop("name")

        url = d.pop("url")

        commit = d.pop("commit")

        def _parse_finished_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                finished_at_type_0 = datetime.datetime.fromisoformat(data)



                return finished_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        finished_at = _parse_finished_at(d.pop("finishedAt"))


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




        _rerun = d.pop("rerun", UNSET)
        rerun: ScheduledRerun | Unset
        if isinstance(_rerun,  Unset):
            rerun = UNSET
        else:
            rerun = ScheduledRerun.from_dict(_rerun)




        scheduled_failure = cls(
            hide_id=hide_id,
            workflow=workflow,
            name=name,
            url=url,
            commit=commit,
            finished_at=finished_at,
            last_run_by_hand=last_run_by_hand,
            hidden=hidden,
            hidden_until=hidden_until,
            rerun=rerun,
        )


        scheduled_failure.additional_properties = d
        return scheduled_failure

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
