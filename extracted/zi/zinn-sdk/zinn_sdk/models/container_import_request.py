from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.container_import_provider import ContainerImportProvider
from ..models.container_import_request_plan import ContainerImportRequestPlan
from ..types import UNSET, Unset

T = TypeVar("T", bound="ContainerImportRequest")


@_attrs_define
class ContainerImportRequest:
    """
    Attributes:
        provider (ContainerImportProvider): The platform the project is imported from.
        token (str):
        project_id (str):
        plan (ContainerImportRequestPlan):
        device_id (str | Unset): The random id our dashboard keeps in this browser. Only a free app uses it, to keep the
            free plan at one app per person; stored as a keyed hash. Leave it out elsewhere.
        location (str | Unset): A `code` of `listContainers`' `locations`; Nuremberg (`nbg1`) without it.
        name (str | Unset): The app name; empty takes the project's own name.
        git_url (str | Unset): Overrides the repository the platform names (required for Heroku).
        git_ref (str | Unset):
    """

    provider: ContainerImportProvider
    token: str
    project_id: str
    plan: ContainerImportRequestPlan
    device_id: str | Unset = UNSET
    location: str | Unset = UNSET
    name: str | Unset = UNSET
    git_url: str | Unset = UNSET
    git_ref: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        provider = self.provider.value

        token = self.token

        project_id = self.project_id

        plan = self.plan.value

        device_id = self.device_id

        location = self.location

        name = self.name

        git_url = self.git_url

        git_ref = self.git_ref

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "provider": provider,
                "token": token,
                "project_id": project_id,
                "plan": plan,
            }
        )
        if device_id is not UNSET:
            field_dict["device_id"] = device_id
        if location is not UNSET:
            field_dict["location"] = location
        if name is not UNSET:
            field_dict["name"] = name
        if git_url is not UNSET:
            field_dict["git_url"] = git_url
        if git_ref is not UNSET:
            field_dict["git_ref"] = git_ref

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        provider = ContainerImportProvider(d.pop("provider"))

        token = d.pop("token")

        project_id = d.pop("project_id")

        plan = ContainerImportRequestPlan(d.pop("plan"))

        device_id = d.pop("device_id", UNSET)

        location = d.pop("location", UNSET)

        name = d.pop("name", UNSET)

        git_url = d.pop("git_url", UNSET)

        git_ref = d.pop("git_ref", UNSET)

        container_import_request = cls(
            provider=provider,
            token=token,
            project_id=project_id,
            plan=plan,
            device_id=device_id,
            location=location,
            name=name,
            git_url=git_url,
            git_ref=git_ref,
        )

        container_import_request.additional_properties = d
        return container_import_request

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
