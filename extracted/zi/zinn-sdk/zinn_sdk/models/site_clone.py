from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_clone_failure_code import SiteCloneFailureCode
from ..models.site_clone_step import SiteCloneStep
from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteClone")


@_attrs_define
class SiteClone:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        blueprint_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        site_name (str):
        site_domain (str):
        site_status (str): The new site's status, or `deleted` when it no longer exists.
        step (SiteCloneStep): `copying` — the copy of the original is being taken; `waiting` — the new site is still
            being built; `restoring` — the copy is being put onto it; `done`; `failed`.
        message (str): Why it failed (the English sentence for `failure_code`), or what still needs attention on a
            finished copy. Never the internal diagnosis.
        failure_code (SiteCloneFailureCode): Empty unless `step` is `failed`. `copy_not_made`: the copy of the original
            site could not be taken. `target_not_built`: the new site never came up. `app_copy_unavailable`: copying this
            kind of app is temporarily off. `not_compatible`: the two sites run different software. `database_not_separate`:
            the site does not use the database login we issued, so the copy would have used the original's data; nothing was
            changed. `unknown`: a fault on our side. Clients translate the code; `message` is its English.
        can_retry (bool): Whether `retrySiteClone` will accept this row.
        created_at (datetime.datetime):
        finished_at (datetime.datetime | None | Unset):
    """

    id: UUID
    blueprint_id: UUID
    site_id: UUID
    site_name: str
    site_domain: str
    site_status: str
    step: SiteCloneStep
    message: str
    failure_code: SiteCloneFailureCode
    can_retry: bool
    created_at: datetime.datetime
    finished_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        blueprint_id = str(self.blueprint_id)

        site_id = str(self.site_id)

        site_name = self.site_name

        site_domain = self.site_domain

        site_status = self.site_status

        step = self.step.value

        message = self.message

        failure_code = self.failure_code.value

        can_retry = self.can_retry

        created_at = self.created_at.isoformat()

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
                "site_name": site_name,
                "site_domain": site_domain,
                "site_status": site_status,
                "step": step,
                "message": message,
                "failure_code": failure_code,
                "can_retry": can_retry,
                "created_at": created_at,
            }
        )
        if finished_at is not UNSET:
            field_dict["finished_at"] = finished_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        blueprint_id = UUID(d.pop("blueprint_id"))

        site_id = UUID(d.pop("site_id"))

        site_name = d.pop("site_name")

        site_domain = d.pop("site_domain")

        site_status = d.pop("site_status")

        step = SiteCloneStep(d.pop("step"))

        message = d.pop("message")

        failure_code = SiteCloneFailureCode(d.pop("failure_code"))

        can_retry = d.pop("can_retry")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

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

        site_clone = cls(
            id=id,
            blueprint_id=blueprint_id,
            site_id=site_id,
            site_name=site_name,
            site_domain=site_domain,
            site_status=site_status,
            step=step,
            message=message,
            failure_code=failure_code,
            can_retry=can_retry,
            created_at=created_at,
            finished_at=finished_at,
        )

        site_clone.additional_properties = d
        return site_clone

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
