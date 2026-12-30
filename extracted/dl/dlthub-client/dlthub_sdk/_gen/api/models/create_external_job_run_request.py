from __future__ import annotations

# Python internals
import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, Self, TypeVar, cast
from uuid import UUID

# Other libraries
from attrs import define as _attrs_define, field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.external_run_details import ExternalRunDetails


T = TypeVar("T", bound="CreateExternalJobRunRequest")


@_attrs_define
class CreateExternalJobRunRequest:
    """
    Attributes:
        dlt_version (str): The dlt version installed in the image the job runs in; the run's entry point is shaped for
            it.
        external_id (str): The run's id on the external runner, unique per workspace. A start repeated with it answers
            the run it created.
        job_ref (str): The ref of the externally controlled job the run belongs to.
        trigger (str): What fired the run: the job's own `schedule:`, `every:` or `once:` trigger for a tick of its
            schedule, `job.success:<job_ref>` or `job.fail:<job_ref>` for a follow-up, `manual:<job_ref>` for a manual run.
        external_details (ExternalRunDetails | None | Unset): What the external runner reports about the run, shown and
            never billed; at most 16 KB. `logs_url` and `job_run_url` are shown as links and must be https.
        previous_job_run_id (None | Unset | UUID): The id of the upstream run this run follows. With a `schedule:`,
            `every:` or `once:` trigger it marks a freshness wake-up, which is declined while the job's last completed run
            covers its period.
        refresh (bool | Unset): The requested refresh. Default: False.
        runner_bootstrap_version (int | None | Unset): The newest bootstrap version the runner in the image reads
            (`dlt_runtime.external.runner_bootstrap_version()`); kept in the run's `external_details`, and a runner too old
            for dltHub is refused with `runner_too_old`.
        scheduled_at (datetime.datetime | None | Unset): For a tick of the job's schedule, the time it was planned for;
            now when missing or in the future. The shown next run of an `every:` job is counted from it, that of a
            `schedule:` job always from now; the run's interval never uses it. Ignored when `trigger` is not a tick.
        started_at (datetime.datetime | None | Unset): Deprecated and ignored: the end report says when the run started.
    """

    dlt_version: str
    external_id: str
    job_ref: str
    trigger: str
    external_details: ExternalRunDetails | None | Unset = UNSET
    previous_job_run_id: None | Unset | UUID = UNSET
    refresh: bool | Unset = False
    runner_bootstrap_version: int | None | Unset = UNSET
    scheduled_at: datetime.datetime | None | Unset = UNSET
    started_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.external_run_details import ExternalRunDetails  # noqa: PLC0415

        dlt_version = self.dlt_version

        external_id = self.external_id

        job_ref = self.job_ref

        trigger = self.trigger

        external_details: dict[str, Any] | None | Unset
        if isinstance(self.external_details, Unset):
            external_details = UNSET
        elif isinstance(self.external_details, ExternalRunDetails):
            external_details = self.external_details.to_dict()
        else:
            external_details = self.external_details

        previous_job_run_id: None | str | Unset
        if isinstance(self.previous_job_run_id, Unset):
            previous_job_run_id = UNSET
        elif isinstance(self.previous_job_run_id, UUID):
            previous_job_run_id = str(self.previous_job_run_id)
        else:
            previous_job_run_id = self.previous_job_run_id

        refresh = self.refresh

        runner_bootstrap_version: int | None | Unset
        if isinstance(self.runner_bootstrap_version, Unset):
            runner_bootstrap_version = UNSET
        else:
            runner_bootstrap_version = self.runner_bootstrap_version

        scheduled_at: None | str | Unset
        if isinstance(self.scheduled_at, Unset):
            scheduled_at = UNSET
        elif isinstance(self.scheduled_at, datetime.datetime):
            scheduled_at = self.scheduled_at.isoformat()
        else:
            scheduled_at = self.scheduled_at

        started_at: None | str | Unset
        if isinstance(self.started_at, Unset):
            started_at = UNSET
        elif isinstance(self.started_at, datetime.datetime):
            started_at = self.started_at.isoformat()
        else:
            started_at = self.started_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "dlt_version": dlt_version,
                "external_id": external_id,
                "job_ref": job_ref,
                "trigger": trigger,
            }
        )
        if external_details is not UNSET:
            field_dict["external_details"] = external_details
        if previous_job_run_id is not UNSET:
            field_dict["previous_job_run_id"] = previous_job_run_id
        if refresh is not UNSET:
            field_dict["refresh"] = refresh
        if runner_bootstrap_version is not UNSET:
            field_dict["runner_bootstrap_version"] = runner_bootstrap_version
        if scheduled_at is not UNSET:
            field_dict["scheduled_at"] = scheduled_at
        if started_at is not UNSET:
            field_dict["started_at"] = started_at

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        from ..models.external_run_details import ExternalRunDetails  # noqa: PLC0415

        d = dict(src_dict)
        dlt_version = d.pop("dlt_version")

        external_id = d.pop("external_id")

        job_ref = d.pop("job_ref")

        trigger = d.pop("trigger")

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

        refresh = d.pop("refresh", UNSET)

        def _parse_runner_bootstrap_version(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        runner_bootstrap_version = _parse_runner_bootstrap_version(
            d.pop("runner_bootstrap_version", UNSET)
        )

        def _parse_scheduled_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                scheduled_at_type_0 = datetime.datetime.fromisoformat(data)

                return scheduled_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        scheduled_at = _parse_scheduled_at(d.pop("scheduled_at", UNSET))

        def _parse_started_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                started_at_type_0 = datetime.datetime.fromisoformat(data)

                return started_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        started_at = _parse_started_at(d.pop("started_at", UNSET))

        create_external_job_run_request = cls(
            dlt_version=dlt_version,
            external_id=external_id,
            job_ref=job_ref,
            trigger=trigger,
            external_details=external_details,
            previous_job_run_id=previous_job_run_id,
            refresh=refresh,
            runner_bootstrap_version=runner_bootstrap_version,
            scheduled_at=scheduled_at,
            started_at=started_at,
        )

        create_external_job_run_request.additional_properties = d
        return create_external_job_run_request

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
