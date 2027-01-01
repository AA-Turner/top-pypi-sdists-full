from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="NewGrant")


@_attrs_define
class NewGrant:
    """A grant to create. Its subject and org come from the forwarded credentials; its actor is the
    calling service unless it names an agent it runs.

        Attributes:
            audience (list[str]):
            expires_at (datetime.datetime):
            actor (str | Unset): An agent the calling service runs, by registry name: it exchanges the grant instead.
            actor_component (str | Unset): The one component of the actor, a service, that may exchange it for the services:
                its machine's
                `kc`, a worker's name (`runtime`), never its API's. Services then see that component through a
                delegate too. Any of its components still exchanges it for the STS, to revoke it.
            actions (list[str] | Unset): The Cedar actions its sessions may perform, qualified, a finer bound than its
                scopes: without
                them, its scopes alone bound its sessions. At least one of `actions` and `scopes`.
            scopes (list[str] | Unset): What its sessions' scopes may cover, patterns allowed. The grant keeps the caller's
                scopes these
                cover, never more; without them, the caller's scopes as they are. A person scope
                (`profile:read`) only when a pattern names it (`profile:*`, `*`). At least one of `actions` and
                `scopes`.
            delegates (list[str] | Unset): Registered services of its audience, other than its actor and the service that
                runs it, that may
                exchange it as its actor does, for its actor (never for the STS): a service the actor calls
                that must keep acting for the subject on its own.
            bind_jkt (str | Unset): Only the actor's key with this JWK SHA-256 thumbprint (RFC 7638) may exchange it.
    """

    audience: list[str]
    expires_at: datetime.datetime
    actor: str | Unset = UNSET
    actor_component: str | Unset = UNSET
    actions: list[str] | Unset = UNSET
    scopes: list[str] | Unset = UNSET
    delegates: list[str] | Unset = UNSET
    bind_jkt: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        audience = self.audience

        expires_at = self.expires_at.isoformat()

        actor = self.actor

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

        bind_jkt = self.bind_jkt

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "audience": audience,
                "expiresAt": expires_at,
            }
        )
        if actor is not UNSET:
            field_dict["actor"] = actor
        if actor_component is not UNSET:
            field_dict["actorComponent"] = actor_component
        if actions is not UNSET:
            field_dict["actions"] = actions
        if scopes is not UNSET:
            field_dict["scopes"] = scopes
        if delegates is not UNSET:
            field_dict["delegates"] = delegates
        if bind_jkt is not UNSET:
            field_dict["bindJkt"] = bind_jkt

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        audience = cast(list[str], d.pop("audience"))

        expires_at = datetime.datetime.fromisoformat(d.pop("expiresAt"))

        actor = d.pop("actor", UNSET)

        actor_component = d.pop("actorComponent", UNSET)

        actions = cast(list[str], d.pop("actions", UNSET))

        scopes = cast(list[str], d.pop("scopes", UNSET))

        delegates = cast(list[str], d.pop("delegates", UNSET))

        bind_jkt = d.pop("bindJkt", UNSET)

        new_grant = cls(
            audience=audience,
            expires_at=expires_at,
            actor=actor,
            actor_component=actor_component,
            actions=actions,
            scopes=scopes,
            delegates=delegates,
            bind_jkt=bind_jkt,
        )

        new_grant.additional_properties = d
        return new_grant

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
