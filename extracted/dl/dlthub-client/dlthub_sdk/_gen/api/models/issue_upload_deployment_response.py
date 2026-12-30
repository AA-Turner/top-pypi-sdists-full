from __future__ import annotations

# Python internals
from collections.abc import Mapping
from typing import Any, Self, TypeVar
from uuid import UUID

# Other libraries
from attrs import define as _attrs_define, field as _attrs_field

T = TypeVar("T", bound="IssueUploadDeploymentResponse")


@_attrs_define
class IssueUploadDeploymentResponse:
    """
    Attributes:
        deployment_id (UUID): ID the uploaded deployment will be created under
        upload_token (str): Token for the upload; send it as `Authorization: Bearer <upload_token>`. Valid for 10
            minutes.
        upload_url (str): Data plane URL to send the multipart upload POST to.
    """

    deployment_id: UUID
    upload_token: str
    upload_url: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        deployment_id = str(self.deployment_id)

        upload_token = self.upload_token

        upload_url = self.upload_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "deployment_id": deployment_id,
                "upload_token": upload_token,
                "upload_url": upload_url,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        d = dict(src_dict)
        deployment_id = UUID(d.pop("deployment_id"))

        upload_token = d.pop("upload_token")

        upload_url = d.pop("upload_url")

        issue_upload_deployment_response = cls(
            deployment_id=deployment_id,
            upload_token=upload_token,
            upload_url=upload_url,
        )

        issue_upload_deployment_response.additional_properties = d
        return issue_upload_deployment_response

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
