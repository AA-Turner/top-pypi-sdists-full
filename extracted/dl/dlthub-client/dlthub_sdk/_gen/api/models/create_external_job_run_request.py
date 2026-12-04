from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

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
        started_at (datetime.datetime): When the external runner started the run.
        trigger (str): What fired the run.
        external_details (ExternalRunDetails | None | Unset): What the external runner reports about the run, shown and
            never billed; at most 16 KB. `logs_url` and `job_run_url` are shown as links and must be https.
        previous_job_run_id (None | Unset | UUID): For a follow-up, the id of the upstream run it follows; lineage only.
        refresh (bool | Unset): The requested refresh. Default: False.
        runner_bootstrap_version (int | None | Unset): The newest bootstrap version the runner in the image reads
            (`dlt_runtime.external.runner_bootstrap_version()`); kept in the run's `external_details`, and a runner too old
            for dltHub is refused with `runner_too_old`.
    """

    dlt_version: str
    external_id: str
    job_ref: str
    started_at: datetime.datetime
    trigger: str
    external_details: ExternalRunDetails | None | Unset = UNSET
    previous_job_run_id: None | Unset | UUID = UNSET
    refresh: bool | Unset = False
    runner_bootstrap_version: int | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.external_run_details import ExternalRunDetails  # noqa: PLC0415

        dlt_version = self.dlt_version

        external_id = self.external_id

        job_ref = self.job_ref

        started_at = self.started_at.isoformat()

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

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "dlt_version": dlt_version,
                "external_id": external_id,
                "job_ref": job_ref,
                "started_at": started_at,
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

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.external_run_details import ExternalRunDetails  # noqa: PLC0415

        d = dict(src_dict)
        dlt_version = d.pop("dlt_version")

        external_id = d.pop("external_id")

        job_ref = d.pop("job_ref")

        started_at = datetime.datetime.fromisoformat(d.pop("started_at"))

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

        create_external_job_run_request = cls(
            dlt_version=dlt_version,
            external_id=external_id,
            job_ref=job_ref,
            started_at=started_at,
            trigger=trigger,
            external_details=external_details,
            previous_job_run_id=previous_job_run_id,
            refresh=refresh,
            runner_bootstrap_version=runner_bootstrap_version,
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
