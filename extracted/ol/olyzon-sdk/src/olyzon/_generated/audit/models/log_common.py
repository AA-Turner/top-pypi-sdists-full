from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="LogCommon")


@_attrs_define
class LogCommon:
    """What a log has in common, decision or outcome.

    Attributes:
        id (str): A log's ID: `aud_` and a UUID.
        at (datetime.datetime): When it was decided, or answered (ISO 8601).
        service (str): The registry name of the service that decided, or made the change.
        org (str): The workspace (Clerk org) the request acted in: the session's.
        operation (str): The operation's ID.
        action (str): The Cedar action, qualified.
    """

    id: str
    at: datetime.datetime
    service: str
    org: str
    operation: str
    action: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        at = self.at.isoformat()

        service = self.service

        org = self.org

        operation = self.operation

        action = self.action

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "at": at,
                "service": service,
                "org": org,
                "operation": operation,
                "action": action,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        at = datetime.datetime.fromisoformat(d.pop("at"))

        service = d.pop("service")

        org = d.pop("org")

        operation = d.pop("operation")

        action = d.pop("action")

        log_common = cls(
            id=id,
            at=at,
            service=service,
            org=org,
            operation=operation,
            action=action,
        )

        log_common.additional_properties = d
        return log_common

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
