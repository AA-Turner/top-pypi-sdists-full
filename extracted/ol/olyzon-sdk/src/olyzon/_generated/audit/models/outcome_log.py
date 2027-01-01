from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.outcome_log_outcome import OutcomeLogOutcome
from ..models.outcome_log_type import OutcomeLogType
from ..types import UNSET, Unset

T = TypeVar("T", bound="OutcomeLog")


@_attrs_define
class OutcomeLog:
    """What a change made in another system (Clerk) came to: `done`, `refused`
    by that system, or `failed` (its result unknown). A decision allowing
    such a change without an outcome is a change whose result is unknown.

        Attributes:
            type_ (OutcomeLogType):
            id (str): A log's ID: `aud_` and a UUID.
            at (datetime.datetime): When it was decided, or answered (ISO 8601).
            service (str): The registry name of the service that decided, or made the change.
            org (str): The workspace (Clerk org) the request acted in: the session's.
            operation (str): The operation's ID.
            action (str): The Cedar action, qualified.
            decision_id (str): A log's ID: `aud_` and a UUID.
            outcome (OutcomeLogOutcome):
            status (int | Unset): The other system's HTTP status, when it answered.
            code (str | Unset): Its error code, when it gave one.
            created_id (str | Unset): The ID of what the change created.
    """

    type_: OutcomeLogType
    id: str
    at: datetime.datetime
    service: str
    org: str
    operation: str
    action: str
    decision_id: str
    outcome: OutcomeLogOutcome
    status: int | Unset = UNSET
    code: str | Unset = UNSET
    created_id: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        type_ = self.type_.value

        id = self.id

        at = self.at.isoformat()

        service = self.service

        org = self.org

        operation = self.operation

        action = self.action

        decision_id = self.decision_id

        outcome = self.outcome.value

        status = self.status

        code = self.code

        created_id = self.created_id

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
                "decisionId": decision_id,
                "outcome": outcome,
            }
        )
        if status is not UNSET:
            field_dict["status"] = status
        if code is not UNSET:
            field_dict["code"] = code
        if created_id is not UNSET:
            field_dict["createdId"] = created_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        type_ = OutcomeLogType(d.pop("type"))

        id = d.pop("id")

        at = datetime.datetime.fromisoformat(d.pop("at"))

        service = d.pop("service")

        org = d.pop("org")

        operation = d.pop("operation")

        action = d.pop("action")

        decision_id = d.pop("decisionId")

        outcome = OutcomeLogOutcome(d.pop("outcome"))

        status = d.pop("status", UNSET)

        code = d.pop("code", UNSET)

        created_id = d.pop("createdId", UNSET)

        outcome_log = cls(
            type_=type_,
            id=id,
            at=at,
            service=service,
            org=org,
            operation=operation,
            action=action,
            decision_id=decision_id,
            outcome=outcome,
            status=status,
            code=code,
            created_id=created_id,
        )

        outcome_log.additional_properties = d
        return outcome_log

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
