from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.integration_hook_status import IntegrationHookStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="IntegrationHook")


@_attrs_define
class IntegrationHook:
    """
    Attributes:
        id (UUID):
        event (str):
        target_url (str):
        status (IntegrationHookStatus): `disabled` after three `404`/`410` answers in a row.
        consecutive_failures (int):
        created_at (datetime.datetime):
        secret (str | Unset): The signing secret. Present ONLY in the 201 that creates or re-keys the hook.
    """

    id: UUID
    event: str
    target_url: str
    status: IntegrationHookStatus
    consecutive_failures: int
    created_at: datetime.datetime
    secret: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        event = self.event

        target_url = self.target_url

        status = self.status.value

        consecutive_failures = self.consecutive_failures

        created_at = self.created_at.isoformat()

        secret = self.secret

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "event": event,
                "target_url": target_url,
                "status": status,
                "consecutive_failures": consecutive_failures,
                "created_at": created_at,
            }
        )
        if secret is not UNSET:
            field_dict["secret"] = secret

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        event = d.pop("event")

        target_url = d.pop("target_url")

        status = IntegrationHookStatus(d.pop("status"))

        consecutive_failures = d.pop("consecutive_failures")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        secret = d.pop("secret", UNSET)

        integration_hook = cls(
            id=id,
            event=event,
            target_url=target_url,
            status=status,
            consecutive_failures=consecutive_failures,
            created_at=created_at,
            secret=secret,
        )

        integration_hook.additional_properties = d
        return integration_hook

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
