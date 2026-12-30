from __future__ import annotations

# Python internals
import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, Self, TypeVar, cast
from uuid import UUID

# Other libraries
from attrs import define as _attrs_define, field as _attrs_field

from ..models.attention_reason import AttentionReason
from ..models.run_exit_reason import RunExitReason
from ..models.run_status import RunStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.downstream_job_run_response import DownstreamJobRunResponse
    from ..models.external_run_details import ExternalRunDetails
    from ..models.job_response import JobResponse
    from ..models.job_version_response import JobVersionResponse
    from ..models.pipeline_run_summary_response import PipelineRunSummaryResponse
    from ..models.runner_bootstrap import RunnerBootstrap


T = TypeVar("T", bound="ExternalJobRunResponse")


@_attrs_define
class ExternalJobRunResponse:
    """
    Attributes:
        attention_reasons (list[AttentionReason | str]): Why the run needs an operator's look, every reason that applies
            in a fixed order: it failed, it completed but loaded no rows, it completed after more than 5 hours. A run still
            in progress is never flagged. Empty when nothing applies.
        configuration_id (UUID): The ID of the configuration the run uses; the nil UUID for a run of an externally
            controlled job, which has none.
        created_at (datetime.datetime): When it was created.
        deployment_id (UUID): The ID of the deployment the run uses; the nil UUID for a run of an externally controlled
            job, which has none.
        duration_seconds (float | None): Duration of the run in seconds, possibly fractional; `null` until it has
            finished.
        finished_at (datetime.datetime | None): When the run finished; `null` until it has.
        id (UUID): Unique ID (a UUID).
        job (JobResponse):
        job_version (JobVersionResponse):
        job_version_id (UUID): The ID of the job version the run uses.
        logs_url (None | str): A link to the logs of the run
        number (int): Number of the run within its job, counting up from 1; numbers repeat across jobs.
        profile (str): The name of the profile that was used for the run
        started_at (datetime.datetime | None): When the run started; `null` until it has. While an external run is
            running, when its external runner reported the start.
        status (RunStatus | str): The status of the run
        trigger (str): The trigger the run fired with, e.g. `schedule:0 8 * * *`, `manual:jobs.my_job`,
            `job.success:jobs.upstream`.
        triggered_by (None | UUID): The `organization_membership_id` of the member who started the run; set for any run
            started through the API, `null` for runs the scheduler, another job or a public URL started.
        updated_at (datetime.datetime): When it was last changed.
        workspace_id (UUID): The ID of the workspace the run belongs to
        attempt (int | Unset): Which try this is of the run, starting at 1. Later tries share `number`. Default: 1.
        bootstrap (None | RunnerBootstrap | Unset): What the external runner hands our runner as bootstrap.json;
            answered only by a start, and null once the run has ended.
        downstream_job_runs (list[DownstreamJobRunResponse] | None | Unset): Runs this run triggered, newest first.
            Included only when `downstream_job_runs_limit` is requested; null otherwise. Only runs started by this run's
            outcome are linked, so a manually started one is absent.
        exit_code (int | None | Unset): Process exit code of a finished run; null until the run has one.
        exit_reason (None | RunExitReason | str | Unset): Why the run finished, when that is known.
        external_details (ExternalRunDetails | None | Unset): What the external runner reported about the run; `null`
            for a run dltHub started.
        external_id (None | str | Unset): The run's id on the external runner that ran it, e.g. a Snowflake job service;
            `null` for a run dltHub started.
        interval_end (datetime.datetime | None | Unset): End of the interval the run processes; `null` for a job without
            intervals.
        interval_start (datetime.datetime | None | Unset): Start of the interval the run processes; `null` for a job
            without intervals.
        is_refresh (bool | Unset): Whether the run reloads its data from scratch instead of continuing where the last
            completed run stopped. Default: False.
        pipeline_run_summaries (list[PipelineRunSummaryResponse] | Unset): One entry per dlt pipeline name the run
            reported; a pipeline that ran more than once shows its latest report. In no particular order, and empty until
            telemetry has received the reports.
        previous_job_run_id (None | Unset | UUID): The upstream run whose completion started this one, through a
            `job.success:` / `job.fail:` trigger or a freshness dependency; `null` for a run started manually, by its own
            schedule, or by a trigger request.
        retry_at (datetime.datetime | None | Unset): When a failed run is scheduled to be tried again; null when none is
            pending.
    """

    attention_reasons: list[AttentionReason | str]
    configuration_id: UUID
    created_at: datetime.datetime
    deployment_id: UUID
    duration_seconds: float | None
    finished_at: datetime.datetime | None
    id: UUID
    job: JobResponse
    job_version: JobVersionResponse
    job_version_id: UUID
    logs_url: None | str
    number: int
    profile: str
    started_at: datetime.datetime | None
    status: RunStatus | str
    trigger: str
    triggered_by: None | UUID
    updated_at: datetime.datetime
    workspace_id: UUID
    attempt: int | Unset = 1
    bootstrap: None | RunnerBootstrap | Unset = UNSET
    downstream_job_runs: list[DownstreamJobRunResponse] | None | Unset = UNSET
    exit_code: int | None | Unset = UNSET
    exit_reason: None | RunExitReason | str | Unset = UNSET
    external_details: ExternalRunDetails | None | Unset = UNSET
    external_id: None | str | Unset = UNSET
    interval_end: datetime.datetime | None | Unset = UNSET
    interval_start: datetime.datetime | None | Unset = UNSET
    is_refresh: bool | Unset = False
    pipeline_run_summaries: list[PipelineRunSummaryResponse] | Unset = UNSET
    previous_job_run_id: None | Unset | UUID = UNSET
    retry_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.external_run_details import ExternalRunDetails  # noqa: PLC0415
        from ..models.runner_bootstrap import RunnerBootstrap  # noqa: PLC0415

        attention_reasons = []
        for attention_reasons_item_data in self.attention_reasons:
            attention_reasons_item: str
            if isinstance(attention_reasons_item_data, AttentionReason):
                attention_reasons_item = attention_reasons_item_data.value
            else:
                attention_reasons_item = attention_reasons_item_data
            attention_reasons.append(attention_reasons_item)

        configuration_id = str(self.configuration_id)

        created_at = self.created_at.isoformat()

        deployment_id = str(self.deployment_id)

        duration_seconds: float | None
        duration_seconds = self.duration_seconds

        finished_at: None | str
        if isinstance(self.finished_at, datetime.datetime):
            finished_at = self.finished_at.isoformat()
        else:
            finished_at = self.finished_at

        id = str(self.id)

        job = self.job.to_dict()

        job_version = self.job_version.to_dict()

        job_version_id = str(self.job_version_id)

        logs_url: None | str
        logs_url = self.logs_url

        number = self.number

        profile = self.profile

        started_at: None | str
        if isinstance(self.started_at, datetime.datetime):
            started_at = self.started_at.isoformat()
        else:
            started_at = self.started_at

        status: str
        if isinstance(self.status, RunStatus):
            status = self.status.value
        else:
            status = self.status

        trigger = self.trigger

        triggered_by: None | str
        if isinstance(self.triggered_by, UUID):
            triggered_by = str(self.triggered_by)
        else:
            triggered_by = self.triggered_by

        updated_at = self.updated_at.isoformat()

        workspace_id = str(self.workspace_id)

        attempt = self.attempt

        bootstrap: dict[str, Any] | None | Unset
        if isinstance(self.bootstrap, Unset):
            bootstrap = UNSET
        elif isinstance(self.bootstrap, RunnerBootstrap):
            bootstrap = self.bootstrap.to_dict()
        else:
            bootstrap = self.bootstrap

        downstream_job_runs: list[dict[str, Any]] | None | Unset
        if isinstance(self.downstream_job_runs, Unset):
            downstream_job_runs = UNSET
        elif isinstance(self.downstream_job_runs, list):
            downstream_job_runs = []
            for downstream_job_runs_type_0_item_data in self.downstream_job_runs:
                downstream_job_runs_type_0_item = (
                    downstream_job_runs_type_0_item_data.to_dict()
                )
                downstream_job_runs.append(downstream_job_runs_type_0_item)

        else:
            downstream_job_runs = self.downstream_job_runs

        exit_code: int | None | Unset
        if isinstance(self.exit_code, Unset):
            exit_code = UNSET
        else:
            exit_code = self.exit_code

        exit_reason: None | str | Unset
        if isinstance(self.exit_reason, Unset):
            exit_reason = UNSET
        elif isinstance(self.exit_reason, RunExitReason):
            exit_reason = self.exit_reason.value
        else:
            exit_reason = self.exit_reason

        external_details: dict[str, Any] | None | Unset
        if isinstance(self.external_details, Unset):
            external_details = UNSET
        elif isinstance(self.external_details, ExternalRunDetails):
            external_details = self.external_details.to_dict()
        else:
            external_details = self.external_details

        external_id: None | str | Unset
        if isinstance(self.external_id, Unset):
            external_id = UNSET
        else:
            external_id = self.external_id

        interval_end: None | str | Unset
        if isinstance(self.interval_end, Unset):
            interval_end = UNSET
        elif isinstance(self.interval_end, datetime.datetime):
            interval_end = self.interval_end.isoformat()
        else:
            interval_end = self.interval_end

        interval_start: None | str | Unset
        if isinstance(self.interval_start, Unset):
            interval_start = UNSET
        elif isinstance(self.interval_start, datetime.datetime):
            interval_start = self.interval_start.isoformat()
        else:
            interval_start = self.interval_start

        is_refresh = self.is_refresh

        pipeline_run_summaries: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.pipeline_run_summaries, Unset):
            pipeline_run_summaries = []
            for pipeline_run_summaries_item_data in self.pipeline_run_summaries:
                pipeline_run_summaries_item = pipeline_run_summaries_item_data.to_dict()
                pipeline_run_summaries.append(pipeline_run_summaries_item)

        previous_job_run_id: None | str | Unset
        if isinstance(self.previous_job_run_id, Unset):
            previous_job_run_id = UNSET
        elif isinstance(self.previous_job_run_id, UUID):
            previous_job_run_id = str(self.previous_job_run_id)
        else:
            previous_job_run_id = self.previous_job_run_id

        retry_at: None | str | Unset
        if isinstance(self.retry_at, Unset):
            retry_at = UNSET
        elif isinstance(self.retry_at, datetime.datetime):
            retry_at = self.retry_at.isoformat()
        else:
            retry_at = self.retry_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "attention_reasons": attention_reasons,
                "configuration_id": configuration_id,
                "created_at": created_at,
                "deployment_id": deployment_id,
                "duration_seconds": duration_seconds,
                "finished_at": finished_at,
                "id": id,
                "job": job,
                "job_version": job_version,
                "job_version_id": job_version_id,
                "logs_url": logs_url,
                "number": number,
                "profile": profile,
                "started_at": started_at,
                "status": status,
                "trigger": trigger,
                "triggered_by": triggered_by,
                "updated_at": updated_at,
                "workspace_id": workspace_id,
            }
        )
        if attempt is not UNSET:
            field_dict["attempt"] = attempt
        if bootstrap is not UNSET:
            field_dict["bootstrap"] = bootstrap
        if downstream_job_runs is not UNSET:
            field_dict["downstream_job_runs"] = downstream_job_runs
        if exit_code is not UNSET:
            field_dict["exit_code"] = exit_code
        if exit_reason is not UNSET:
            field_dict["exit_reason"] = exit_reason
        if external_details is not UNSET:
            field_dict["external_details"] = external_details
        if external_id is not UNSET:
            field_dict["external_id"] = external_id
        if interval_end is not UNSET:
            field_dict["interval_end"] = interval_end
        if interval_start is not UNSET:
            field_dict["interval_start"] = interval_start
        if is_refresh is not UNSET:
            field_dict["is_refresh"] = is_refresh
        if pipeline_run_summaries is not UNSET:
            field_dict["pipeline_run_summaries"] = pipeline_run_summaries
        if previous_job_run_id is not UNSET:
            field_dict["previous_job_run_id"] = previous_job_run_id
        if retry_at is not UNSET:
            field_dict["retry_at"] = retry_at

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        from ..models.downstream_job_run_response import DownstreamJobRunResponse  # noqa: PLC0415
        from ..models.external_run_details import ExternalRunDetails  # noqa: PLC0415
        from ..models.job_response import JobResponse  # noqa: PLC0415
        from ..models.job_version_response import JobVersionResponse  # noqa: PLC0415
        from ..models.pipeline_run_summary_response import PipelineRunSummaryResponse  # noqa: PLC0415
        from ..models.runner_bootstrap import RunnerBootstrap  # noqa: PLC0415

        d = dict(src_dict)
        attention_reasons = []
        _attention_reasons = d.pop("attention_reasons")
        for attention_reasons_item_data in _attention_reasons:

            def _parse_attention_reasons_item(data: object) -> AttentionReason | str:
                try:
                    if not isinstance(data, str):
                        raise TypeError()
                    attention_reasons_item_type_0 = AttentionReason(data)

                    return attention_reasons_item_type_0
                except (TypeError, ValueError, AttributeError, KeyError):
                    pass
                return cast(AttentionReason | str, data)

            attention_reasons_item = _parse_attention_reasons_item(
                attention_reasons_item_data
            )

            attention_reasons.append(attention_reasons_item)

        configuration_id = UUID(d.pop("configuration_id"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        deployment_id = UUID(d.pop("deployment_id"))

        def _parse_duration_seconds(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        duration_seconds = _parse_duration_seconds(d.pop("duration_seconds"))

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

        id = UUID(d.pop("id"))

        job = JobResponse.from_dict(d.pop("job"))

        job_version = JobVersionResponse.from_dict(d.pop("job_version"))

        job_version_id = UUID(d.pop("job_version_id"))

        def _parse_logs_url(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        logs_url = _parse_logs_url(d.pop("logs_url"))

        number = d.pop("number")

        profile = d.pop("profile")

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

        def _parse_status(data: object) -> RunStatus | str:
            try:
                if not isinstance(data, str):
                    raise TypeError()
                status_type_0 = RunStatus(data)

                return status_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(RunStatus | str, data)

        status = _parse_status(d.pop("status"))

        trigger = d.pop("trigger")

        def _parse_triggered_by(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                triggered_by_type_0 = UUID(data)

                return triggered_by_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        triggered_by = _parse_triggered_by(d.pop("triggered_by"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        workspace_id = UUID(d.pop("workspace_id"))

        attempt = d.pop("attempt", UNSET)

        def _parse_bootstrap(data: object) -> None | RunnerBootstrap | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                bootstrap_type_0 = RunnerBootstrap.from_dict(data)

                return bootstrap_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | RunnerBootstrap | Unset, data)

        bootstrap = _parse_bootstrap(d.pop("bootstrap", UNSET))

        def _parse_downstream_job_runs(
            data: object,
        ) -> list[DownstreamJobRunResponse] | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, list):
                    raise TypeError()
                downstream_job_runs_type_0 = []
                _downstream_job_runs_type_0 = data
                for downstream_job_runs_type_0_item_data in _downstream_job_runs_type_0:
                    downstream_job_runs_type_0_item = (
                        DownstreamJobRunResponse.from_dict(
                            downstream_job_runs_type_0_item_data
                        )
                    )

                    downstream_job_runs_type_0.append(downstream_job_runs_type_0_item)

                return downstream_job_runs_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(list[DownstreamJobRunResponse] | None | Unset, data)

        downstream_job_runs = _parse_downstream_job_runs(
            d.pop("downstream_job_runs", UNSET)
        )

        def _parse_exit_code(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        exit_code = _parse_exit_code(d.pop("exit_code", UNSET))

        def _parse_exit_reason(data: object) -> None | RunExitReason | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                exit_reason_type_0 = RunExitReason(data)

                return exit_reason_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | RunExitReason | str | Unset, data)

        exit_reason = _parse_exit_reason(d.pop("exit_reason", UNSET))

        def _parse_external_details(data: object) -> ExternalRunDetails | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                external_details_type_0 = ExternalRunDetails.from_dict(data)

                return external_details_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ExternalRunDetails | None | Unset, data)

        external_details = _parse_external_details(d.pop("external_details", UNSET))

        def _parse_external_id(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        external_id = _parse_external_id(d.pop("external_id", UNSET))

        def _parse_interval_end(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                interval_end_type_0 = datetime.datetime.fromisoformat(data)

                return interval_end_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        interval_end = _parse_interval_end(d.pop("interval_end", UNSET))

        def _parse_interval_start(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                interval_start_type_0 = datetime.datetime.fromisoformat(data)

                return interval_start_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        interval_start = _parse_interval_start(d.pop("interval_start", UNSET))

        is_refresh = d.pop("is_refresh", UNSET)

        _pipeline_run_summaries = d.pop("pipeline_run_summaries", UNSET)
        pipeline_run_summaries: list[PipelineRunSummaryResponse] | Unset = UNSET
        if _pipeline_run_summaries is not UNSET:
            pipeline_run_summaries = []
            for pipeline_run_summaries_item_data in _pipeline_run_summaries:
                pipeline_run_summaries_item = PipelineRunSummaryResponse.from_dict(
                    pipeline_run_summaries_item_data
                )

                pipeline_run_summaries.append(pipeline_run_summaries_item)

        def _parse_previous_job_run_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                previous_job_run_id_type_0 = UUID(data)

                return previous_job_run_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        previous_job_run_id = _parse_previous_job_run_id(
            d.pop("previous_job_run_id", UNSET)
        )

        def _parse_retry_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                retry_at_type_0 = datetime.datetime.fromisoformat(data)

                return retry_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        retry_at = _parse_retry_at(d.pop("retry_at", UNSET))

        external_job_run_response = cls(
            attention_reasons=attention_reasons,
            configuration_id=configuration_id,
            created_at=created_at,
            deployment_id=deployment_id,
            duration_seconds=duration_seconds,
            finished_at=finished_at,
            id=id,
            job=job,
            job_version=job_version,
            job_version_id=job_version_id,
            logs_url=logs_url,
            number=number,
            profile=profile,
            started_at=started_at,
            status=status,
            trigger=trigger,
            triggered_by=triggered_by,
            updated_at=updated_at,
            workspace_id=workspace_id,
            attempt=attempt,
            bootstrap=bootstrap,
            downstream_job_runs=downstream_job_runs,
            exit_code=exit_code,
            exit_reason=exit_reason,
            external_details=external_details,
            external_id=external_id,
            interval_end=interval_end,
            interval_start=interval_start,
            is_refresh=is_refresh,
            pipeline_run_summaries=pipeline_run_summaries,
            previous_job_run_id=previous_job_run_id,
            retry_at=retry_at,
        )

        external_job_run_response.additional_properties = d
        return external_job_run_response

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
