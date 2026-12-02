from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_blueprint_deploy_status import SiteBlueprintDeployStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteBlueprintDeployment")


@_attrs_define
class SiteBlueprintDeployment:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        blueprint_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        status (SiteBlueprintDeployStatus): ⭐ `waiting` is a real state and not a synonym for `pending`. A deploy
            started from the create form cannot restore anything until the new site has finished provisioning, which takes
            minutes — so the screen has to be able to say "waiting for the new site to be built" rather than showing a
            restore that looks stuck.
        created_at (datetime.datetime):
        message (str | Unset): Why it failed, or — after a successful restore whose URL rewrite did not take — what
            still needs attention. Rendered to the customer verbatim.
        site_title (str | Unset): The copy's WordPress site title: the one typed at deploy, or the fresh one it was
            given. Empty until the copy step has run, and on a redeploy onto the original site.
        tagline (str | Unset): The copy's WordPress tagline, as for `site_title`.
        started_at (datetime.datetime | None | Unset):
        finished_at (datetime.datetime | None | Unset):
    """

    id: UUID
    blueprint_id: UUID
    site_id: UUID
    status: SiteBlueprintDeployStatus
    created_at: datetime.datetime
    message: str | Unset = UNSET
    site_title: str | Unset = UNSET
    tagline: str | Unset = UNSET
    started_at: datetime.datetime | None | Unset = UNSET
    finished_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        blueprint_id = str(self.blueprint_id)

        site_id = str(self.site_id)

        status = self.status.value

        created_at = self.created_at.isoformat()

        message = self.message

        site_title = self.site_title

        tagline = self.tagline

        started_at: None | str | Unset
        if isinstance(self.started_at, Unset):
            started_at = UNSET
        elif isinstance(self.started_at, datetime.datetime):
            started_at = self.started_at.isoformat()
        else:
            started_at = self.started_at

        finished_at: None | str | Unset
        if isinstance(self.finished_at, Unset):
            finished_at = UNSET
        elif isinstance(self.finished_at, datetime.datetime):
            finished_at = self.finished_at.isoformat()
        else:
            finished_at = self.finished_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "blueprint_id": blueprint_id,
                "site_id": site_id,
                "status": status,
                "created_at": created_at,
            }
        )
        if message is not UNSET:
            field_dict["message"] = message
        if site_title is not UNSET:
            field_dict["site_title"] = site_title
        if tagline is not UNSET:
            field_dict["tagline"] = tagline
        if started_at is not UNSET:
            field_dict["started_at"] = started_at
        if finished_at is not UNSET:
            field_dict["finished_at"] = finished_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        blueprint_id = UUID(d.pop("blueprint_id"))

        site_id = UUID(d.pop("site_id"))

        status = SiteBlueprintDeployStatus(d.pop("status"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        message = d.pop("message", UNSET)

        site_title = d.pop("site_title", UNSET)

        tagline = d.pop("tagline", UNSET)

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

        def _parse_finished_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                finished_at_type_0 = datetime.datetime.fromisoformat(data)

                return finished_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        finished_at = _parse_finished_at(d.pop("finished_at", UNSET))

        site_blueprint_deployment = cls(
            id=id,
            blueprint_id=blueprint_id,
            site_id=site_id,
            status=status,
            created_at=created_at,
            message=message,
            site_title=site_title,
            tagline=tagline,
            started_at=started_at,
            finished_at=finished_at,
        )

        site_blueprint_deployment.additional_properties = d
        return site_blueprint_deployment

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
