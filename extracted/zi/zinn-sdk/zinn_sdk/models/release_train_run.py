from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.release_train_run_state import ReleaseTrainRunState

if TYPE_CHECKING:
    from ..models.release_train_notice import ReleaseTrainNotice
    from ..models.release_train_run_problems import ReleaseTrainRunProblems
    from ..models.release_train_run_results import ReleaseTrainRunResults
    from ..models.release_train_run_skipped import ReleaseTrainRunSkipped


T = TypeVar("T", bound="ReleaseTrainRun")


@_attrs_define
class ReleaseTrainRun:
    """
    Attributes:
        run_id (str):
        component (str):
        target (str):
        what (str):
        state (ReleaseTrainRunState):
        canary (str):
        rest (list[str]):
        after (list[list[str]]): ⚖️ D85: `[box, predecessor]` pairs — each box goes alone after the parallel batch, only
            once its predecessor has passed its health checks in this run (pbn-1 after main-1).
        skipped (ReleaseTrainRunSkipped):
        results (ReleaseTrainRunResults):
        problems (ReleaseTrainRunProblems):
        stop_reason (str):
        soak_minutes (int):
        incident_slug (str):
        created_by (str):
        created_at (datetime.datetime | None):
        started_at (datetime.datetime | None):
        canary_passed_at (datetime.datetime | None):
        finished_at (datetime.datetime | None):
        cleared_at (datetime.datetime | None):
        cleared_by (str):
        notices (list[ReleaseTrainNotice]):
    """

    run_id: str
    component: str
    target: str
    what: str
    state: ReleaseTrainRunState
    canary: str
    rest: list[str]
    after: list[list[str]]
    skipped: ReleaseTrainRunSkipped
    results: ReleaseTrainRunResults
    problems: ReleaseTrainRunProblems
    stop_reason: str
    soak_minutes: int
    incident_slug: str
    created_by: str
    created_at: datetime.datetime | None
    started_at: datetime.datetime | None
    canary_passed_at: datetime.datetime | None
    finished_at: datetime.datetime | None
    cleared_at: datetime.datetime | None
    cleared_by: str
    notices: list[ReleaseTrainNotice]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        run_id = self.run_id

        component = self.component

        target = self.target

        what = self.what

        state = self.state.value

        canary = self.canary

        rest = self.rest

        after = []
        for after_item_data in self.after:
            after_item = after_item_data

            after.append(after_item)

        skipped = self.skipped.to_dict()

        results = self.results.to_dict()

        problems = self.problems.to_dict()

        stop_reason = self.stop_reason

        soak_minutes = self.soak_minutes

        incident_slug = self.incident_slug

        created_by = self.created_by

        created_at: None | str
        if isinstance(self.created_at, datetime.datetime):
            created_at = self.created_at.isoformat()
        else:
            created_at = self.created_at

        started_at: None | str
        if isinstance(self.started_at, datetime.datetime):
            started_at = self.started_at.isoformat()
        else:
            started_at = self.started_at

        canary_passed_at: None | str
        if isinstance(self.canary_passed_at, datetime.datetime):
            canary_passed_at = self.canary_passed_at.isoformat()
        else:
            canary_passed_at = self.canary_passed_at

        finished_at: None | str
        if isinstance(self.finished_at, datetime.datetime):
            finished_at = self.finished_at.isoformat()
        else:
            finished_at = self.finished_at

        cleared_at: None | str
        if isinstance(self.cleared_at, datetime.datetime):
            cleared_at = self.cleared_at.isoformat()
        else:
            cleared_at = self.cleared_at

        cleared_by = self.cleared_by

        notices = []
        for notices_item_data in self.notices:
            notices_item = notices_item_data.to_dict()
            notices.append(notices_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "run_id": run_id,
                "component": component,
                "target": target,
                "what": what,
                "state": state,
                "canary": canary,
                "rest": rest,
                "after": after,
                "skipped": skipped,
                "results": results,
                "problems": problems,
                "stop_reason": stop_reason,
                "soak_minutes": soak_minutes,
                "incident_slug": incident_slug,
                "created_by": created_by,
                "created_at": created_at,
                "started_at": started_at,
                "canary_passed_at": canary_passed_at,
                "finished_at": finished_at,
                "cleared_at": cleared_at,
                "cleared_by": cleared_by,
                "notices": notices,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.release_train_notice import ReleaseTrainNotice  # noqa: PLC0415
        from ..models.release_train_run_problems import ReleaseTrainRunProblems  # noqa: PLC0415
        from ..models.release_train_run_results import ReleaseTrainRunResults  # noqa: PLC0415
        from ..models.release_train_run_skipped import ReleaseTrainRunSkipped  # noqa: PLC0415

        d = dict(src_dict)
        run_id = d.pop("run_id")

        component = d.pop("component")

        target = d.pop("target")

        what = d.pop("what")

        state = ReleaseTrainRunState(d.pop("state"))

        canary = d.pop("canary")

        rest = cast(list[str], d.pop("rest"))

        after = []
        _after = d.pop("after")
        for after_item_data in _after:
            after_item = cast(list[str], after_item_data)

            after.append(after_item)

        skipped = ReleaseTrainRunSkipped.from_dict(d.pop("skipped"))

        results = ReleaseTrainRunResults.from_dict(d.pop("results"))

        problems = ReleaseTrainRunProblems.from_dict(d.pop("problems"))

        stop_reason = d.pop("stop_reason")

        soak_minutes = d.pop("soak_minutes")

        incident_slug = d.pop("incident_slug")

        created_by = d.pop("created_by")

        def _parse_created_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                created_at_type_0 = datetime.datetime.fromisoformat(data)

                return created_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        created_at = _parse_created_at(d.pop("created_at"))

        def _parse_started_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                started_at_type_0 = datetime.datetime.fromisoformat(data)

                return started_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        started_at = _parse_started_at(d.pop("started_at"))

        def _parse_canary_passed_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                canary_passed_at_type_0 = datetime.datetime.fromisoformat(data)

                return canary_passed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        canary_passed_at = _parse_canary_passed_at(d.pop("canary_passed_at"))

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

        finished_at = _parse_finished_at(d.pop("finished_at"))

        def _parse_cleared_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                cleared_at_type_0 = datetime.datetime.fromisoformat(data)

                return cleared_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        cleared_at = _parse_cleared_at(d.pop("cleared_at"))

        cleared_by = d.pop("cleared_by")

        notices = []
        _notices = d.pop("notices")
        for notices_item_data in _notices:
            notices_item = ReleaseTrainNotice.from_dict(notices_item_data)

            notices.append(notices_item)

        release_train_run = cls(
            run_id=run_id,
            component=component,
            target=target,
            what=what,
            state=state,
            canary=canary,
            rest=rest,
            after=after,
            skipped=skipped,
            results=results,
            problems=problems,
            stop_reason=stop_reason,
            soak_minutes=soak_minutes,
            incident_slug=incident_slug,
            created_by=created_by,
            created_at=created_at,
            started_at=started_at,
            canary_passed_at=canary_passed_at,
            finished_at=finished_at,
            cleared_at=cleared_at,
            cleared_by=cleared_by,
            notices=notices,
        )

        release_train_run.additional_properties = d
        return release_train_run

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
