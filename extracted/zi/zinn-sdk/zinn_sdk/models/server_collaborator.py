from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.server_collaborator_role import ServerCollaboratorRole
from ..models.server_collaborator_status import ServerCollaboratorStatus

T = TypeVar("T", bound="ServerCollaborator")


@_attrs_define
class ServerCollaborator:
    """One person's access to one cloud server (DAY-0964). `active` and `status` are computed by the engine, never the
    client.

        Attributes:
            id (UUID):
            server_id (UUID):
            user_id (None | UUID): Null while the grant is pending an accepted invitation.
            email (str):
            role (ServerCollaboratorRole): `viewer` reads the server; `operator` adds restart, the server panel and reading
                databases; `manager` adds managing databases and creating sites on it. None reaches billing or deletion.
            reason (str): The owner's own note on why this person has the server.
            granted_by (str):
            created_at (datetime.datetime):
            expires_at (datetime.datetime | None):
            active (bool):
            status (ServerCollaboratorStatus):
    """

    id: UUID
    server_id: UUID
    user_id: None | UUID
    email: str
    role: ServerCollaboratorRole
    reason: str
    granted_by: str
    created_at: datetime.datetime
    expires_at: datetime.datetime | None
    active: bool
    status: ServerCollaboratorStatus
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        server_id = str(self.server_id)

        user_id: None | str
        if isinstance(self.user_id, UUID):
            user_id = str(self.user_id)
        else:
            user_id = self.user_id

        email = self.email

        role = self.role.value

        reason = self.reason

        granted_by = self.granted_by

        created_at = self.created_at.isoformat()

        expires_at: None | str
        if isinstance(self.expires_at, datetime.datetime):
            expires_at = self.expires_at.isoformat()
        else:
            expires_at = self.expires_at

        active = self.active

        status = self.status.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "server_id": server_id,
                "user_id": user_id,
                "email": email,
                "role": role,
                "reason": reason,
                "granted_by": granted_by,
                "created_at": created_at,
                "expires_at": expires_at,
                "active": active,
                "status": status,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        server_id = UUID(d.pop("server_id"))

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

        email = d.pop("email")

        role = ServerCollaboratorRole(d.pop("role"))

        reason = d.pop("reason")

        granted_by = d.pop("granted_by")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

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

        active = d.pop("active")

        status = ServerCollaboratorStatus(d.pop("status"))

        server_collaborator = cls(
            id=id,
            server_id=server_id,
            user_id=user_id,
            email=email,
            role=role,
            reason=reason,
            granted_by=granted_by,
            created_at=created_at,
            expires_at=expires_at,
            active=active,
            status=status,
        )

        server_collaborator.additional_properties = d
        return server_collaborator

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
