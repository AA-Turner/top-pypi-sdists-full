from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.board_automation_status import BoardAutomationStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="BoardWebhookWithSecret")


@_attrs_define
class BoardWebhookWithSecret:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        name (str):
        url (str):
        status (BoardAutomationStatus): `suspended` means WE paused it after repeated failure and it carries a reason
            the customer has not read. It is a third state rather than a reuse of `disabled`, because collapsing them makes
            our decision look like theirs.
        has_secret (bool): Whether a signing secret is stored. The secret itself is in Vault and is returned only by
            create and rotate; no endpoint can read it back.
        secret (str): Shown ONCE, here. Store it now; rotate to get a new one.
        events (list[str] | Unset):
        consecutive_failures (int | Unset):
        suspended_reason (str | Unset): Why we paused this webhook, in authored copy from a closed table — never an
            exception from our own code. It distinguishes your endpoint refusing a delivery, your endpoint being
            unreachable, and a fault of ours; per-attempt detail, including your endpoint's own response body, is on the
            delivery log. Example: We paused this webhook after your endpoint refused several deliveries in a row. Check it
            is reachable over HTTPS and answers with a 2xx status, then switch it back on..
        suspended_at (datetime.datetime | None | Unset):
        last_delivered_at (datetime.datetime | None | Unset):
        last_failed_at (datetime.datetime | None | Unset):
        created_at (datetime.datetime | Unset):
    """

    id: UUID
    board_id: UUID
    name: str
    url: str
    status: BoardAutomationStatus
    has_secret: bool
    secret: str
    events: list[str] | Unset = UNSET
    consecutive_failures: int | Unset = UNSET
    suspended_reason: str | Unset = UNSET
    suspended_at: datetime.datetime | None | Unset = UNSET
    last_delivered_at: datetime.datetime | None | Unset = UNSET
    last_failed_at: datetime.datetime | None | Unset = UNSET
    created_at: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        board_id = str(self.board_id)

        name = self.name

        url = self.url

        status = self.status.value

        has_secret = self.has_secret

        secret = self.secret

        events: list[str] | Unset = UNSET
        if not isinstance(self.events, Unset):
            events = self.events

        consecutive_failures = self.consecutive_failures

        suspended_reason = self.suspended_reason

        suspended_at: None | str | Unset
        if isinstance(self.suspended_at, Unset):
            suspended_at = UNSET
        elif isinstance(self.suspended_at, datetime.datetime):
            suspended_at = self.suspended_at.isoformat()
        else:
            suspended_at = self.suspended_at

        last_delivered_at: None | str | Unset
        if isinstance(self.last_delivered_at, Unset):
            last_delivered_at = UNSET
        elif isinstance(self.last_delivered_at, datetime.datetime):
            last_delivered_at = self.last_delivered_at.isoformat()
        else:
            last_delivered_at = self.last_delivered_at

        last_failed_at: None | str | Unset
        if isinstance(self.last_failed_at, Unset):
            last_failed_at = UNSET
        elif isinstance(self.last_failed_at, datetime.datetime):
            last_failed_at = self.last_failed_at.isoformat()
        else:
            last_failed_at = self.last_failed_at

        created_at: str | Unset = UNSET
        if not isinstance(self.created_at, Unset):
            created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "board_id": board_id,
                "name": name,
                "url": url,
                "status": status,
                "has_secret": has_secret,
                "secret": secret,
            }
        )
        if events is not UNSET:
            field_dict["events"] = events
        if consecutive_failures is not UNSET:
            field_dict["consecutive_failures"] = consecutive_failures
        if suspended_reason is not UNSET:
            field_dict["suspended_reason"] = suspended_reason
        if suspended_at is not UNSET:
            field_dict["suspended_at"] = suspended_at
        if last_delivered_at is not UNSET:
            field_dict["last_delivered_at"] = last_delivered_at
        if last_failed_at is not UNSET:
            field_dict["last_failed_at"] = last_failed_at
        if created_at is not UNSET:
            field_dict["created_at"] = created_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        board_id = UUID(d.pop("board_id"))

        name = d.pop("name")

        url = d.pop("url")

        status = BoardAutomationStatus(d.pop("status"))

        has_secret = d.pop("has_secret")

        secret = d.pop("secret")

        events = cast(list[str], d.pop("events", UNSET))

        consecutive_failures = d.pop("consecutive_failures", UNSET)

        suspended_reason = d.pop("suspended_reason", UNSET)

        def _parse_suspended_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                suspended_at_type_0 = datetime.datetime.fromisoformat(data)

                return suspended_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        suspended_at = _parse_suspended_at(d.pop("suspended_at", UNSET))

        def _parse_last_delivered_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_delivered_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_delivered_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_delivered_at = _parse_last_delivered_at(d.pop("last_delivered_at", UNSET))

        def _parse_last_failed_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_failed_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_failed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_failed_at = _parse_last_failed_at(d.pop("last_failed_at", UNSET))

        _created_at = d.pop("created_at", UNSET)
        created_at: datetime.datetime | Unset
        if isinstance(_created_at, Unset):
            created_at = UNSET
        else:
            created_at = datetime.datetime.fromisoformat(_created_at)

        board_webhook_with_secret = cls(
            id=id,
            board_id=board_id,
            name=name,
            url=url,
            status=status,
            has_secret=has_secret,
            secret=secret,
            events=events,
            consecutive_failures=consecutive_failures,
            suspended_reason=suspended_reason,
            suspended_at=suspended_at,
            last_delivered_at=last_delivered_at,
            last_failed_at=last_failed_at,
            created_at=created_at,
        )

        board_webhook_with_secret.additional_properties = d
        return board_webhook_with_secret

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
