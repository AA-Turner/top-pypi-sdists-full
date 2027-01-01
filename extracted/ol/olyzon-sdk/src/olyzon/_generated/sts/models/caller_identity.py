from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.caller_identity_cred import CallerIdentityCred
from ..models.caller_identity_kind import CallerIdentityKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="CallerIdentity")


@_attrs_define
class CallerIdentity:
    """The caller's session, as the STS issued it: who, in which workspace, until when.

    Attributes:
        sub (str): Clerk's ID of the person, the org API key or the machine.
        kind (CallerIdentityKind): A person, an org (its API key) or a machine.
        org (str): The workspace (Clerk org) the session acts in.
        org_name (str):
        azp (str): The client: `web`, `desktop`, `mobile`, `cli`, an API key's ID, a machine's ID.
        cred (CallerIdentityCred): The credential the session was exchanged for: a Clerk credential, or a grant.
        sid (str): The session's ID.
        exp (int): When the session expires, in seconds since the epoch.
        scopes (list[str] | Unset): What the session may do, read at exchange: `<service>:<level>` and the person
            scopes, from a
            person's Clerk permissions (narrowed by their API key's or OAuth client's), or an org API key's
            own, patterns kept (`*`, `*:read`, `projects:*`). Absent for a machine.
        kn (str | Unset): An API key's or machine's name, an OAuth client's ID.
        kc (str | Unset): A machine's component: the worker of its service it runs as. Absent for the service's API.
    """

    sub: str
    kind: CallerIdentityKind
    org: str
    org_name: str
    azp: str
    cred: CallerIdentityCred
    sid: str
    exp: int
    scopes: list[str] | Unset = UNSET
    kn: str | Unset = UNSET
    kc: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        sub = self.sub

        kind = self.kind.value

        org = self.org

        org_name = self.org_name

        azp = self.azp

        cred = self.cred.value

        sid = self.sid

        exp = self.exp

        scopes: list[str] | Unset = UNSET
        if not isinstance(self.scopes, Unset):
            scopes = self.scopes

        kn = self.kn

        kc = self.kc

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "sub": sub,
                "kind": kind,
                "org": org,
                "org_name": org_name,
                "azp": azp,
                "cred": cred,
                "sid": sid,
                "exp": exp,
            }
        )
        if scopes is not UNSET:
            field_dict["scopes"] = scopes
        if kn is not UNSET:
            field_dict["kn"] = kn
        if kc is not UNSET:
            field_dict["kc"] = kc

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        sub = d.pop("sub")

        kind = CallerIdentityKind(d.pop("kind"))

        org = d.pop("org")

        org_name = d.pop("org_name")

        azp = d.pop("azp")

        cred = CallerIdentityCred(d.pop("cred"))

        sid = d.pop("sid")

        exp = d.pop("exp")

        scopes = cast(list[str], d.pop("scopes", UNSET))

        kn = d.pop("kn", UNSET)

        kc = d.pop("kc", UNSET)

        caller_identity = cls(
            sub=sub,
            kind=kind,
            org=org,
            org_name=org_name,
            azp=azp,
            cred=cred,
            sid=sid,
            exp=exp,
            scopes=scopes,
            kn=kn,
            kc=kc,
        )

        caller_identity.additional_properties = d
        return caller_identity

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
