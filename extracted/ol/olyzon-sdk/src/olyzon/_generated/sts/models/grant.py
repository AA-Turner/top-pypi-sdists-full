from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="Grant")


@_attrs_define
class Grant:
    """A delegation from a person to a registered service (spec §6.2).

    Attributes:
        id (str): A grant's ID: `grt_` and a UUID.
        org (str): The workspace (Clerk org) it acts in: its subject's.
        subject (str): The person who gave it: the caller of the request that created it.
        actor (str): The service or agent allowed to exchange it, by registry name: the service that created it, or
            an agent that service runs.
        audience (list[str]): The services its sessions may call, by registry name: one exchange per service.
        expires_at (datetime.datetime): At most 31 days after its creation, an hour when it has a parent.
        created_at (datetime.datetime):
        actor_run_by (str | Unset): When its actor is an agent: the service that runs it, which creates and revokes its
            grants.
        actor_component (str | Unset): When only one component of its actor, a service, may exchange it for the
            services: that
            component's name, its machine's `kc` (`runtime`). Any of its components still exchanges it for
            the STS, to revoke it. A delegate's sessions name it as the actor's (`act.act.kc`).
        actions (list[str] | Unset): The Cedar actions its sessions may perform, qualified:
            `Olyzon::Reports::Action::"refresh"`.
            Each service still decides with its own policies; a grant only narrows them. Absent when it
            lists none: its scopes alone bound its sessions.
        scopes (list[str] | Unset): The most its sessions' scopes may be: the scopes of the session that created it that
            the asked
            patterns cover, frozen then. Each session's are its subject's at exchange, narrowed to these.
            Absent for a grant created before grants had scopes: its sessions get the subject's.
        delegates (list[str] | Unset): Services of its audience that may exchange it too, for its actor, by registry
            name: their
            sessions name both, the actor innermost. Absent when it names none.
        parent (str | Unset): A grant's ID: `grt_` and a UUID.
        bind_jkt (str | Unset): Set when only one key of its actor may exchange it: that key's JWK SHA-256 thumbprint
            (RFC 7638).
        revoked_at (datetime.datetime | Unset): Set once revoked: its next exchange fails.
    """

    id: str
    org: str
    subject: str
    actor: str
    audience: list[str]
    expires_at: datetime.datetime
    created_at: datetime.datetime
    actor_run_by: str | Unset = UNSET
    actor_component: str | Unset = UNSET
    actions: list[str] | Unset = UNSET
    scopes: list[str] | Unset = UNSET
    delegates: list[str] | Unset = UNSET
    parent: str | Unset = UNSET
    bind_jkt: str | Unset = UNSET
    revoked_at: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        org = self.org

        subject = self.subject

        actor = self.actor

        audience = self.audience

        expires_at = self.expires_at.isoformat()

        created_at = self.created_at.isoformat()

        actor_run_by = self.actor_run_by

        actor_component = self.actor_component

        actions: list[str] | Unset = UNSET
        if not isinstance(self.actions, Unset):
            actions = self.actions

        scopes: list[str] | Unset = UNSET
        if not isinstance(self.scopes, Unset):
            scopes = self.scopes

        delegates: list[str] | Unset = UNSET
        if not isinstance(self.delegates, Unset):
            delegates = self.delegates

        parent = self.parent

        bind_jkt = self.bind_jkt

        revoked_at: str | Unset = UNSET
        if not isinstance(self.revoked_at, Unset):
            revoked_at = self.revoked_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org": org,
                "subject": subject,
                "actor": actor,
                "audience": audience,
                "expiresAt": expires_at,
                "createdAt": created_at,
            }
        )
        if actor_run_by is not UNSET:
            field_dict["actorRunBy"] = actor_run_by
        if actor_component is not UNSET:
            field_dict["actorComponent"] = actor_component
        if actions is not UNSET:
            field_dict["actions"] = actions
        if scopes is not UNSET:
            field_dict["scopes"] = scopes
        if delegates is not UNSET:
            field_dict["delegates"] = delegates
        if parent is not UNSET:
            field_dict["parent"] = parent
        if bind_jkt is not UNSET:
            field_dict["bindJkt"] = bind_jkt
        if revoked_at is not UNSET:
            field_dict["revokedAt"] = revoked_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        org = d.pop("org")

        subject = d.pop("subject")

        actor = d.pop("actor")

        audience = cast(list[str], d.pop("audience"))

        expires_at = datetime.datetime.fromisoformat(d.pop("expiresAt"))

        created_at = datetime.datetime.fromisoformat(d.pop("createdAt"))

        actor_run_by = d.pop("actorRunBy", UNSET)

        actor_component = d.pop("actorComponent", UNSET)

        actions = cast(list[str], d.pop("actions", UNSET))

        scopes = cast(list[str], d.pop("scopes", UNSET))

        delegates = cast(list[str], d.pop("delegates", UNSET))

        parent = d.pop("parent", UNSET)

        bind_jkt = d.pop("bindJkt", UNSET)

        _revoked_at = d.pop("revokedAt", UNSET)
        revoked_at: datetime.datetime | Unset
        if isinstance(_revoked_at, Unset):
            revoked_at = UNSET
        else:
            revoked_at = datetime.datetime.fromisoformat(_revoked_at)

        grant = cls(
            id=id,
            org=org,
            subject=subject,
            actor=actor,
            audience=audience,
            expires_at=expires_at,
            created_at=created_at,
            actor_run_by=actor_run_by,
            actor_component=actor_component,
            actions=actions,
            scopes=scopes,
            delegates=delegates,
            parent=parent,
            bind_jkt=bind_jkt,
            revoked_at=revoked_at,
        )

        grant.additional_properties = d
        return grant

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
