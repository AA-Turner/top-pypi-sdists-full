from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.decision_log_decision import DecisionLogDecision
from ..models.decision_log_kind import DecisionLogKind
from ..models.decision_log_type import DecisionLogType
from ..types import UNSET, Unset

T = TypeVar("T", bound="DecisionLog")


@_attrs_define
class DecisionLog:
    """An authorization decision of a request, with who asked, how, and from where.

    Attributes:
        type_ (DecisionLogType):
        id (str): A log's ID: `aud_` and a UUID.
        at (datetime.datetime): When it was decided, or answered (ISO 8601).
        service (str): The registry name of the service that decided, or made the change.
        org (str): The workspace (Clerk org) the request acted in: the session's.
        operation (str): The operation's ID.
        action (str): The Cedar action, qualified.
        kind (DecisionLogKind): What the action does: reads only, or changes something.
        method (str):
        path (str):
        resource_type (str): The Cedar type of the resource.
        resource_id (str):
        decision (DecisionLogDecision):
        reasons (list[str]): The IDs of the Cedar policies that decided.
        principal_kind (str): The session's kind: a person, an org key, a service's machine.
        subject (str): The session's subject.
        cred (str): The credential the session was exchanged for: `session`, `api_key`, `m2m`, `oauth`, `grant`.
        azp (str): Who the session was issued to: `web`, an API key, a machine, an OAuth client.
        sid (str): The session's ID.
        jkt (str): The thumbprint of the key the session is bound to.
        via (list[str]): The services the request came through, innermost first.
        session_hash (str): base64url(SHA-256(the session)): the session itself is never kept.
        refusal (str | Unset): How a denial was answered: `forbidden` (403), `not_found` (404).
        scopes (list[str] | Unset): The session's scopes, as given: patterns (`*:manage`) kept.
        kn (str | Unset): The Clerk name of the API key or machine, or the OAuth client's ID.
        grant_id (str | Unset): The grant the session came from.
        ip (str | Unset): The caller's IP address.
        user_agent (str | Unset):
    """

    type_: DecisionLogType
    id: str
    at: datetime.datetime
    service: str
    org: str
    operation: str
    action: str
    kind: DecisionLogKind
    method: str
    path: str
    resource_type: str
    resource_id: str
    decision: DecisionLogDecision
    reasons: list[str]
    principal_kind: str
    subject: str
    cred: str
    azp: str
    sid: str
    jkt: str
    via: list[str]
    session_hash: str
    refusal: str | Unset = UNSET
    scopes: list[str] | Unset = UNSET
    kn: str | Unset = UNSET
    grant_id: str | Unset = UNSET
    ip: str | Unset = UNSET
    user_agent: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        type_ = self.type_.value

        id = self.id

        at = self.at.isoformat()

        service = self.service

        org = self.org

        operation = self.operation

        action = self.action

        kind = self.kind.value

        method = self.method

        path = self.path

        resource_type = self.resource_type

        resource_id = self.resource_id

        decision = self.decision.value

        reasons = self.reasons

        principal_kind = self.principal_kind

        subject = self.subject

        cred = self.cred

        azp = self.azp

        sid = self.sid

        jkt = self.jkt

        via = self.via

        session_hash = self.session_hash

        refusal = self.refusal

        scopes: list[str] | Unset = UNSET
        if not isinstance(self.scopes, Unset):
            scopes = self.scopes

        kn = self.kn

        grant_id = self.grant_id

        ip = self.ip

        user_agent = self.user_agent

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "type": type_,
                "id": id,
                "at": at,
                "service": service,
                "org": org,
                "operation": operation,
                "action": action,
                "kind": kind,
                "method": method,
                "path": path,
                "resourceType": resource_type,
                "resourceId": resource_id,
                "decision": decision,
                "reasons": reasons,
                "principalKind": principal_kind,
                "subject": subject,
                "cred": cred,
                "azp": azp,
                "sid": sid,
                "jkt": jkt,
                "via": via,
                "sessionHash": session_hash,
            }
        )
        if refusal is not UNSET:
            field_dict["refusal"] = refusal
        if scopes is not UNSET:
            field_dict["scopes"] = scopes
        if kn is not UNSET:
            field_dict["kn"] = kn
        if grant_id is not UNSET:
            field_dict["grantId"] = grant_id
        if ip is not UNSET:
            field_dict["ip"] = ip
        if user_agent is not UNSET:
            field_dict["userAgent"] = user_agent

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        type_ = DecisionLogType(d.pop("type"))

        id = d.pop("id")

        at = datetime.datetime.fromisoformat(d.pop("at"))

        service = d.pop("service")

        org = d.pop("org")

        operation = d.pop("operation")

        action = d.pop("action")

        kind = DecisionLogKind(d.pop("kind"))

        method = d.pop("method")

        path = d.pop("path")

        resource_type = d.pop("resourceType")

        resource_id = d.pop("resourceId")

        decision = DecisionLogDecision(d.pop("decision"))

        reasons = cast(list[str], d.pop("reasons"))

        principal_kind = d.pop("principalKind")

        subject = d.pop("subject")

        cred = d.pop("cred")

        azp = d.pop("azp")

        sid = d.pop("sid")

        jkt = d.pop("jkt")

        via = cast(list[str], d.pop("via"))

        session_hash = d.pop("sessionHash")

        refusal = d.pop("refusal", UNSET)

        scopes = cast(list[str], d.pop("scopes", UNSET))

        kn = d.pop("kn", UNSET)

        grant_id = d.pop("grantId", UNSET)

        ip = d.pop("ip", UNSET)

        user_agent = d.pop("userAgent", UNSET)

        decision_log = cls(
            type_=type_,
            id=id,
            at=at,
            service=service,
            org=org,
            operation=operation,
            action=action,
            kind=kind,
            method=method,
            path=path,
            resource_type=resource_type,
            resource_id=resource_id,
            decision=decision,
            reasons=reasons,
            principal_kind=principal_kind,
            subject=subject,
            cred=cred,
            azp=azp,
            sid=sid,
            jkt=jkt,
            via=via,
            session_hash=session_hash,
            refusal=refusal,
            scopes=scopes,
            kn=kn,
            grant_id=grant_id,
            ip=ip,
            user_agent=user_agent,
        )

        decision_log.additional_properties = d
        return decision_log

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
