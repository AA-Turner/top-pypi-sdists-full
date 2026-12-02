from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.invitation_status import InvitationStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.invitation_site_grants_item import InvitationSiteGrantsItem


T = TypeVar("T", bound="Invitation")


@_attrs_define
class Invitation:
    """A pending (or resolved) invitation to join an organization with a role. No secret is exposed — accept is authorized
    by the invitee's verified email (register #31).

        Attributes:
            id (UUID):
            org_id (UUID):
            org_name (str): The inviting organisation's display name, so an invitee can answer "accept?". Example: Agency
                Ltd.
            email (str):  Example: teammate@example.com.
            role (str):  Example: manager.
            site_grants (list[InvitationSiteGrantsItem]): The individual sites this invitation lends, when it was created by
                sharing a site with an address that had no account (`POST /v1/sites/{siteId}/collaborators`). Empty for an
                ordinary team invitation. Each becomes a live per-site grant for the accepting person the moment they accept.
            status (InvitationStatus):  Example: pending.
            expires_at (datetime.datetime):
            created_at (datetime.datetime):
            accepted_at (datetime.datetime | None | Unset):
    """

    id: UUID
    org_id: UUID
    org_name: str
    email: str
    role: str
    site_grants: list[InvitationSiteGrantsItem]
    status: InvitationStatus
    expires_at: datetime.datetime
    created_at: datetime.datetime
    accepted_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        org_id = str(self.org_id)

        org_name = self.org_name

        email = self.email

        role = self.role

        site_grants = []
        for site_grants_item_data in self.site_grants:
            site_grants_item = site_grants_item_data.to_dict()
            site_grants.append(site_grants_item)

        status = self.status.value

        expires_at = self.expires_at.isoformat()

        created_at = self.created_at.isoformat()

        accepted_at: None | str | Unset
        if isinstance(self.accepted_at, Unset):
            accepted_at = UNSET
        elif isinstance(self.accepted_at, datetime.datetime):
            accepted_at = self.accepted_at.isoformat()
        else:
            accepted_at = self.accepted_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "org_name": org_name,
                "email": email,
                "role": role,
                "site_grants": site_grants,
                "status": status,
                "expires_at": expires_at,
                "created_at": created_at,
            }
        )
        if accepted_at is not UNSET:
            field_dict["accepted_at"] = accepted_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.invitation_site_grants_item import InvitationSiteGrantsItem  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        org_name = d.pop("org_name")

        email = d.pop("email")

        role = d.pop("role")

        site_grants = []
        _site_grants = d.pop("site_grants")
        for site_grants_item_data in _site_grants:
            site_grants_item = InvitationSiteGrantsItem.from_dict(site_grants_item_data)

            site_grants.append(site_grants_item)

        status = InvitationStatus(d.pop("status"))

        expires_at = datetime.datetime.fromisoformat(d.pop("expires_at"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_accepted_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                accepted_at_type_0 = datetime.datetime.fromisoformat(data)

                return accepted_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        accepted_at = _parse_accepted_at(d.pop("accepted_at", UNSET))

        invitation = cls(
            id=id,
            org_id=org_id,
            org_name=org_name,
            email=email,
            role=role,
            site_grants=site_grants,
            status=status,
            expires_at=expires_at,
            created_at=created_at,
            accepted_at=accepted_at,
        )

        invitation.additional_properties = d
        return invitation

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
