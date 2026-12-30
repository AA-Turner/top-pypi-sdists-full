from __future__ import annotations

# Python internals
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, Self, TypeVar, cast

# Other libraries
from attrs import define as _attrs_define, field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.deploy_workspace_request_jobs_item import (
        DeployWorkspaceRequestJobsItem,
    )


T = TypeVar("T", bound="DeployWorkspaceRequest")


@_attrs_define
class DeployWorkspaceRequest:
    """
    Attributes:
        job_definition_engine_version (int): Not used; send the value `dlt` produces.
        job_definition_hash (str): Not used; send the value `dlt` produces.
        jobs (list[DeployWorkspaceRequestJobsItem]): Job definitions from the deployment manifest.
        deployment_module (None | str | Unset): Deployment module the jobs come from, e.g. `__deployment__` for a
            standard deploy. `null` makes an ad-hoc deploy, which never archives jobs.
        description (None | str | Unset): Workspace description, e.g. from the `__deployment__` module docstring.
            Applied only when `deployment_module` is `__deployment__`.
        dry_run (bool | Unset): Preview the changes without saving them. Created and updated jobs then carry the zero
            UUID as `id` and version 0. Default: False.
    """

    job_definition_engine_version: int
    job_definition_hash: str
    jobs: list[DeployWorkspaceRequestJobsItem]
    deployment_module: None | str | Unset = UNSET
    description: None | str | Unset = UNSET
    dry_run: bool | Unset = False
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        job_definition_engine_version = self.job_definition_engine_version

        job_definition_hash = self.job_definition_hash

        jobs = []
        for jobs_item_data in self.jobs:
            jobs_item = jobs_item_data.to_dict()
            jobs.append(jobs_item)

        deployment_module: None | str | Unset
        if isinstance(self.deployment_module, Unset):
            deployment_module = UNSET
        else:
            deployment_module = self.deployment_module

        description: None | str | Unset
        if isinstance(self.description, Unset):
            description = UNSET
        else:
            description = self.description

        dry_run = self.dry_run

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "job_definition_engine_version": job_definition_engine_version,
                "job_definition_hash": job_definition_hash,
                "jobs": jobs,
            }
        )
        if deployment_module is not UNSET:
            field_dict["deployment_module"] = deployment_module
        if description is not UNSET:
            field_dict["description"] = description
        if dry_run is not UNSET:
            field_dict["dry_run"] = dry_run

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        from ..models.deploy_workspace_request_jobs_item import (
            DeployWorkspaceRequestJobsItem,
        )

        d = dict(src_dict)
        job_definition_engine_version = d.pop("job_definition_engine_version")

        job_definition_hash = d.pop("job_definition_hash")

        jobs = []
        _jobs = d.pop("jobs")
        for jobs_item_data in _jobs:
            jobs_item = DeployWorkspaceRequestJobsItem.from_dict(jobs_item_data)

            jobs.append(jobs_item)

        def _parse_deployment_module(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        deployment_module = _parse_deployment_module(d.pop("deployment_module", UNSET))

        def _parse_description(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        description = _parse_description(d.pop("description", UNSET))

        dry_run = d.pop("dry_run", UNSET)

        deploy_workspace_request = cls(
            job_definition_engine_version=job_definition_engine_version,
            job_definition_hash=job_definition_hash,
            jobs=jobs,
            deployment_module=deployment_module,
            description=description,
            dry_run=dry_run,
        )

        deploy_workspace_request.additional_properties = d
        return deploy_workspace_request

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
