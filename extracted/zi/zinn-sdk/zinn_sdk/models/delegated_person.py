from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.delegated_person_status import DelegatedPersonStatus

if TYPE_CHECKING:
    from ..models.delegated_site import DelegatedSite


T = TypeVar("T", bound="DelegatedPerson")


@_attrs_define
class DelegatedPerson:
    """One person and every unrevoked site they hold in this organisation. `status` is `active` when any site is in force,
    else `pending` when any waits for them to accept, else `expired`.

        Attributes:
            email (str):
            user_id (None | UUID): Null for somebody who has only been invited.
            name (str):
            status (DelegatedPersonStatus):
            site_count (int): Sites in force or awaiting acceptance.
            reason (str): The most recent reason recorded for sharing with this person.
            invited_at (datetime.datetime):
            accepted_at (datetime.datetime | None): When they accepted — or, shared with somebody already in the
                organisation, when access began. Null while pending.
            invitation_expires_at (datetime.datetime | None): When a pending invitation stops being acceptable. Saving the
                person sends a lapsed one again.
            last_active_at (datetime.datetime | None):
            sites (list[DelegatedSite]):
    """

    email: str
    user_id: None | UUID
    name: str
    status: DelegatedPersonStatus
    site_count: int
    reason: str
    invited_at: datetime.datetime
    accepted_at: datetime.datetime | None
    invitation_expires_at: datetime.datetime | None
    last_active_at: datetime.datetime | None
    sites: list[DelegatedSite]

    def to_dict(self) -> dict[str, Any]:
        email = self.email

        user_id: None | str
        if isinstance(self.user_id, UUID):
            user_id = str(self.user_id)
        else:
            user_id = self.user_id

        name = self.name

        status = self.status.value

        site_count = self.site_count

        reason = self.reason

        invited_at = self.invited_at.isoformat()

        accepted_at: None | str
        if isinstance(self.accepted_at, datetime.datetime):
            accepted_at = self.accepted_at.isoformat()
        else:
            accepted_at = self.accepted_at

        invitation_expires_at: None | str
        if isinstance(self.invitation_expires_at, datetime.datetime):
            invitation_expires_at = self.invitation_expires_at.isoformat()
        else:
            invitation_expires_at = self.invitation_expires_at

        last_active_at: None | str
        if isinstance(self.last_active_at, datetime.datetime):
            last_active_at = self.last_active_at.isoformat()
        else:
            last_active_at = self.last_active_at

        sites = []
        for sites_item_data in self.sites:
            sites_item = sites_item_data.to_dict()
            sites.append(sites_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "email": email,
                "user_id": user_id,
                "name": name,
                "status": status,
                "site_count": site_count,
                "reason": reason,
                "invited_at": invited_at,
                "accepted_at": accepted_at,
                "invitation_expires_at": invitation_expires_at,
                "last_active_at": last_active_at,
                "sites": sites,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.delegated_site import DelegatedSite  # noqa: PLC0415

        d = dict(src_dict)
        email = d.pop("email")

        def _parse_user_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                user_id_type_0 = UUID(data)

                return user_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        user_id = _parse_user_id(d.pop("user_id"))

        name = d.pop("name")

        status = DelegatedPersonStatus(d.pop("status"))

        site_count = d.pop("site_count")

        reason = d.pop("reason")

        invited_at = datetime.datetime.fromisoformat(d.pop("invited_at"))

        def _parse_accepted_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                accepted_at_type_0 = datetime.datetime.fromisoformat(data)

                return accepted_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        accepted_at = _parse_accepted_at(d.pop("accepted_at"))

        def _parse_invitation_expires_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                invitation_expires_at_type_0 = datetime.datetime.fromisoformat(data)

                return invitation_expires_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        invitation_expires_at = _parse_invitation_expires_at(d.pop("invitation_expires_at"))

        def _parse_last_active_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_active_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_active_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_active_at = _parse_last_active_at(d.pop("last_active_at"))

        sites = []
        _sites = d.pop("sites")
        for sites_item_data in _sites:
            sites_item = DelegatedSite.from_dict(sites_item_data)

            sites.append(sites_item)

        delegated_person = cls(
            email=email,
            user_id=user_id,
            name=name,
            status=status,
            site_count=site_count,
            reason=reason,
            invited_at=invited_at,
            accepted_at=accepted_at,
            invitation_expires_at=invitation_expires_at,
            last_active_at=last_active_at,
            sites=sites,
        )

        return delegated_person
