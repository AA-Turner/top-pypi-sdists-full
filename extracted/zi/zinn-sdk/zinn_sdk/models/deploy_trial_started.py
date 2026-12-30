from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="DeployTrialStarted")


@_attrs_define
class DeployTrialStarted:
    """
    Attributes:
        app_id (UUID):
        name (str):
        url (str):  Example: https://shop-a1b2c3.zinncontainers.com.
        status (str):
        build_status (str): The newest build's state, empty before the first.
        failure_code (str): Why the trial app does not work, or empty. A failed build: the codes of
            `ContainerBuild.failure_code`. An app that was built and does not run (`status` is `deploying` or `failed`): the
            cause found in its output, for example `needs_root` (the image has to start as root, which no app here may do:
            use an image with a normal user) or `missing_env`, else the kind of crash (`exited`, `out_of_memory`,
            `image_pull`, ...).
        failure_file (str): The file, library, branch, variable or port the cause names, or empty.
        expires_at (datetime.datetime | None):
        claim_token (str): Shown once; only its hash is kept.
        claim_url (str):  Example: https://app.zinndigital.com/deploy/claim#TOKEN.
        build_id (UUID):
    """

    app_id: UUID
    name: str
    url: str
    status: str
    build_status: str
    failure_code: str
    failure_file: str
    expires_at: datetime.datetime | None
    claim_token: str
    claim_url: str
    build_id: UUID
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        app_id = str(self.app_id)

        name = self.name

        url = self.url

        status = self.status

        build_status = self.build_status

        failure_code = self.failure_code

        failure_file = self.failure_file

        expires_at: None | str
        if isinstance(self.expires_at, datetime.datetime):
            expires_at = self.expires_at.isoformat()
        else:
            expires_at = self.expires_at

        claim_token = self.claim_token

        claim_url = self.claim_url

        build_id = str(self.build_id)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "app_id": app_id,
                "name": name,
                "url": url,
                "status": status,
                "build_status": build_status,
                "failure_code": failure_code,
                "failure_file": failure_file,
                "expires_at": expires_at,
                "claim_token": claim_token,
                "claim_url": claim_url,
                "build_id": build_id,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        app_id = UUID(d.pop("app_id"))

        name = d.pop("name")

        url = d.pop("url")

        status = d.pop("status")

        build_status = d.pop("build_status")

        failure_code = d.pop("failure_code")

        failure_file = d.pop("failure_file")

        def _parse_expires_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                expires_at_type_0 = datetime.datetime.fromisoformat(data)

                return expires_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        expires_at = _parse_expires_at(d.pop("expires_at"))

        claim_token = d.pop("claim_token")

        claim_url = d.pop("claim_url")

        build_id = UUID(d.pop("build_id"))

        deploy_trial_started = cls(
            app_id=app_id,
            name=name,
            url=url,
            status=status,
            build_status=build_status,
            failure_code=failure_code,
            failure_file=failure_file,
            expires_at=expires_at,
            claim_token=claim_token,
            claim_url=claim_url,
            build_id=build_id,
        )

        deploy_trial_started.additional_properties = d
        return deploy_trial_started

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
