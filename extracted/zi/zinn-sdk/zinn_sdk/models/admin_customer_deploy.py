from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdminCustomerDeploy")


@_attrs_define
class AdminCustomerDeploy:
    """One deploy attempt, with the site it belongs to named rather than only keyed.

    Attributes:
        id (str):
        site_id (str):
        site_name (str):
        site_domain (str):
        target (str):
        status (str): `queued`, `building`, `live` or `failed`.
        trigger (str): `manual`, `push`, `rollback` or `provision`.
        repo (str):
        branch (str):
        commit (str):
        commit_message (str):
        live_url (str):
        message (str):
        requested_by (str):
        provider_deployment_id (str):
        started_at (datetime.datetime | None):
        finished_at (datetime.datetime | None):
        created_at (datetime.datetime | None):
    """

    id: str
    site_id: str
    site_name: str
    site_domain: str
    target: str
    status: str
    trigger: str
    repo: str
    branch: str
    commit: str
    commit_message: str
    live_url: str
    message: str
    requested_by: str
    provider_deployment_id: str
    started_at: datetime.datetime | None
    finished_at: datetime.datetime | None
    created_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        site_id = self.site_id

        site_name = self.site_name

        site_domain = self.site_domain

        target = self.target

        status = self.status

        trigger = self.trigger

        repo = self.repo

        branch = self.branch

        commit = self.commit

        commit_message = self.commit_message

        live_url = self.live_url

        message = self.message

        requested_by = self.requested_by

        provider_deployment_id = self.provider_deployment_id

        started_at: None | str
        if isinstance(self.started_at, datetime.datetime):
            started_at = self.started_at.isoformat()
        else:
            started_at = self.started_at

        finished_at: None | str
        if isinstance(self.finished_at, datetime.datetime):
            finished_at = self.finished_at.isoformat()
        else:
            finished_at = self.finished_at

        created_at: None | str
        if isinstance(self.created_at, datetime.datetime):
            created_at = self.created_at.isoformat()
        else:
            created_at = self.created_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "site_id": site_id,
                "site_name": site_name,
                "site_domain": site_domain,
                "target": target,
                "status": status,
                "trigger": trigger,
                "repo": repo,
                "branch": branch,
                "commit": commit,
                "commit_message": commit_message,
                "live_url": live_url,
                "message": message,
                "requested_by": requested_by,
                "provider_deployment_id": provider_deployment_id,
                "started_at": started_at,
                "finished_at": finished_at,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        site_id = d.pop("site_id")

        site_name = d.pop("site_name")

        site_domain = d.pop("site_domain")

        target = d.pop("target")

        status = d.pop("status")

        trigger = d.pop("trigger")

        repo = d.pop("repo")

        branch = d.pop("branch")

        commit = d.pop("commit")

        commit_message = d.pop("commit_message")

        live_url = d.pop("live_url")

        message = d.pop("message")

        requested_by = d.pop("requested_by")

        provider_deployment_id = d.pop("provider_deployment_id")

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

        admin_customer_deploy = cls(
            id=id,
            site_id=site_id,
            site_name=site_name,
            site_domain=site_domain,
            target=target,
            status=status,
            trigger=trigger,
            repo=repo,
            branch=branch,
            commit=commit,
            commit_message=commit_message,
            live_url=live_url,
            message=message,
            requested_by=requested_by,
            provider_deployment_id=provider_deployment_id,
            started_at=started_at,
            finished_at=finished_at,
            created_at=created_at,
        )

        admin_customer_deploy.additional_properties = d
        return admin_customer_deploy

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
