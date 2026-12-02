from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.deploy_status import DeployStatus
from ..models.deploy_target import DeployTarget

T = TypeVar("T", bound="SiteDeploy")


@_attrs_define
class SiteDeploy:
    """
    Attributes:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        target (DeployTarget | None): Null when no target can be derived yet.
        status (DeployStatus): `idle` means the site has never been deployed. It is reported, never stored — a stored
            idle would be a second way to say "no deployments" that could contradict the first.
        last_deployed_at (datetime.datetime | None): When the site last went live, or null if it never has. Null means
            nothing to show — never zero and never an epoch date.
        live_url (None | str): The served URL once live, always https, else null. A non-HTTPS value is rejected server-
            side rather than returned.
        repo (None | str): Source repository for the Pages targets, else null.
        commit (None | str): The deployed commit ref, else null.
        message (None | str): Why the last deploy failed, else null. Rendered to the customer verbatim.
        can_deploy (bool): False while a deploy is in flight or the site cannot be deployed.
    """

    site_id: UUID
    target: DeployTarget | None
    status: DeployStatus
    last_deployed_at: datetime.datetime | None
    live_url: None | str
    repo: None | str
    commit: None | str
    message: None | str
    can_deploy: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        target: None | str
        if isinstance(self.target, DeployTarget):
            target = self.target.value
        else:
            target = self.target

        status = self.status.value

        last_deployed_at: None | str
        if isinstance(self.last_deployed_at, datetime.datetime):
            last_deployed_at = self.last_deployed_at.isoformat()
        else:
            last_deployed_at = self.last_deployed_at

        live_url: None | str
        live_url = self.live_url

        repo: None | str
        repo = self.repo

        commit: None | str
        commit = self.commit

        message: None | str
        message = self.message

        can_deploy = self.can_deploy

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "target": target,
                "status": status,
                "last_deployed_at": last_deployed_at,
                "live_url": live_url,
                "repo": repo,
                "commit": commit,
                "message": message,
                "can_deploy": can_deploy,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        def _parse_target(data: object) -> DeployTarget | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                target_type_0 = DeployTarget(data)

                return target_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(DeployTarget | None, data)

        target = _parse_target(d.pop("target"))

        status = DeployStatus(d.pop("status"))

        def _parse_last_deployed_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_deployed_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_deployed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_deployed_at = _parse_last_deployed_at(d.pop("last_deployed_at"))

        def _parse_live_url(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        live_url = _parse_live_url(d.pop("live_url"))

        def _parse_repo(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        repo = _parse_repo(d.pop("repo"))

        def _parse_commit(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        commit = _parse_commit(d.pop("commit"))

        def _parse_message(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        message = _parse_message(d.pop("message"))

        can_deploy = d.pop("can_deploy")

        site_deploy = cls(
            site_id=site_id,
            target=target,
            status=status,
            last_deployed_at=last_deployed_at,
            live_url=live_url,
            repo=repo,
            commit=commit,
            message=message,
            can_deploy=can_deploy,
        )

        site_deploy.additional_properties = d
        return site_deploy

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
