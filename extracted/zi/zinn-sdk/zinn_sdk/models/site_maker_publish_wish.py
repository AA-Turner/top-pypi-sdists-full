from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_maker_publish_wish_status import SiteMakerPublishWishStatus

T = TypeVar("T", bound="SiteMakerPublishWish")


@_attrs_define
class SiteMakerPublishWish:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        build_id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        hostname (str):
        status (SiteMakerPublishWishStatus):
        reason (str): A code for why it is waiting or why it ended, for example `site_not_ready`, `site_suspended`,
            `not_in_good_standing` or `folder_not_empty`. Blank when there is nothing to say. New codes may be added.
        publication_id (None | UUID):
        created_at (datetime.datetime):
        deadline_at (datetime.datetime): When it stops waiting for the site and the customer is told.
        finished_at (datetime.datetime | None):
    """

    id: UUID
    build_id: UUID
    site_id: UUID
    hostname: str
    status: SiteMakerPublishWishStatus
    reason: str
    publication_id: None | UUID
    created_at: datetime.datetime
    deadline_at: datetime.datetime
    finished_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        build_id = str(self.build_id)

        site_id = str(self.site_id)

        hostname = self.hostname

        status = self.status.value

        reason = self.reason

        publication_id: None | str
        if isinstance(self.publication_id, UUID):
            publication_id = str(self.publication_id)
        else:
            publication_id = self.publication_id

        created_at = self.created_at.isoformat()

        deadline_at = self.deadline_at.isoformat()

        finished_at: None | str
        if isinstance(self.finished_at, datetime.datetime):
            finished_at = self.finished_at.isoformat()
        else:
            finished_at = self.finished_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "build_id": build_id,
                "site_id": site_id,
                "hostname": hostname,
                "status": status,
                "reason": reason,
                "publication_id": publication_id,
                "created_at": created_at,
                "deadline_at": deadline_at,
                "finished_at": finished_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        build_id = UUID(d.pop("build_id"))

        site_id = UUID(d.pop("site_id"))

        hostname = d.pop("hostname")

        status = SiteMakerPublishWishStatus(d.pop("status"))

        reason = d.pop("reason")

        def _parse_publication_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                publication_id_type_0 = UUID(data)

                return publication_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        publication_id = _parse_publication_id(d.pop("publication_id"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        deadline_at = datetime.datetime.fromisoformat(d.pop("deadline_at"))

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

        site_maker_publish_wish = cls(
            id=id,
            build_id=build_id,
            site_id=site_id,
            hostname=hostname,
            status=status,
            reason=reason,
            publication_id=publication_id,
            created_at=created_at,
            deadline_at=deadline_at,
            finished_at=finished_at,
        )

        site_maker_publish_wish.additional_properties = d
        return site_maker_publish_wish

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
