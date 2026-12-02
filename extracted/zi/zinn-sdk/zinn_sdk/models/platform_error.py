from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.platform_error_status import PlatformErrorStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="PlatformError")


@_attrs_define
class PlatformError:
    """
    Attributes:
        id (UUID):
        error_class (str):  Example: SyncUnsupportedError.
        logger (str): Load-bearing rather than decorative. `django.request` means the exception ESCAPED and a 500 went
            out; anything else means our own code caught it and reported it deliberately. Conflating the two made a Redis
            blip the platform absorbed by design report 101 crashes and bury four genuine 500s underneath. Example:
            engine.edge.
        guidance (str): A machine key the console renders as a sentence. `unknown` when we have nothing specific to say,
            which is stated rather than guessed at. Example: sync_unsupported.
        count (int): Total occurrences ever. Never reset.
        status (PlatformErrorStatus):
        fingerprint (str | Unset): sha256 of `class|logger|module|line`. The identity of an issue.
        module (str | Unset):  Example: sync_sweep.
        line (int | Unset):  Example: 335.
        message (str | Unset): The latest message, with any credential-shaped span already replaced.
        stack (str | Unset): The latest traceback. Present on the DETAIL read only.
        customer_affected (bool | Unset): At least one customer's thing is broken by this, so `affected_subject` is
            worth acting on. The customer is not told — the owner ruled on 2026-09-08 that this drives what STAFF see, never
            an outbound message.
        escaped (bool | Unset): The exception was not caught and a request died with a 500.
        environment (str | Unset):  Example: production.
        count_since_status (int | Unset): Occurrences since the row was last moved out of `new`.
        first_seen_at (datetime.datetime | None | Unset):
        last_seen_at (datetime.datetime | None | Unset):
        status_note (str | Unset):
        affected_subject (str | Unset): The LATEST thing this fault was about — a domain, usually. Grouping is by code
            site, so one issue may cover several subjects and this is the most recent, not the only one.
        affected_org_id (None | Unset | UUID): Attribution, never a tenancy scope. This table has no `org_id` and
            nothing filters on this field.
    """

    id: UUID
    error_class: str
    logger: str
    guidance: str
    count: int
    status: PlatformErrorStatus
    fingerprint: str | Unset = UNSET
    module: str | Unset = UNSET
    line: int | Unset = UNSET
    message: str | Unset = UNSET
    stack: str | Unset = UNSET
    customer_affected: bool | Unset = UNSET
    escaped: bool | Unset = UNSET
    environment: str | Unset = UNSET
    count_since_status: int | Unset = UNSET
    first_seen_at: datetime.datetime | None | Unset = UNSET
    last_seen_at: datetime.datetime | None | Unset = UNSET
    status_note: str | Unset = UNSET
    affected_subject: str | Unset = UNSET
    affected_org_id: None | Unset | UUID = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        error_class = self.error_class

        logger = self.logger

        guidance = self.guidance

        count = self.count

        status = self.status.value

        fingerprint = self.fingerprint

        module = self.module

        line = self.line

        message = self.message

        stack = self.stack

        customer_affected = self.customer_affected

        escaped = self.escaped

        environment = self.environment

        count_since_status = self.count_since_status

        first_seen_at: None | str | Unset
        if isinstance(self.first_seen_at, Unset):
            first_seen_at = UNSET
        elif isinstance(self.first_seen_at, datetime.datetime):
            first_seen_at = self.first_seen_at.isoformat()
        else:
            first_seen_at = self.first_seen_at

        last_seen_at: None | str | Unset
        if isinstance(self.last_seen_at, Unset):
            last_seen_at = UNSET
        elif isinstance(self.last_seen_at, datetime.datetime):
            last_seen_at = self.last_seen_at.isoformat()
        else:
            last_seen_at = self.last_seen_at

        status_note = self.status_note

        affected_subject = self.affected_subject

        affected_org_id: None | str | Unset
        if isinstance(self.affected_org_id, Unset):
            affected_org_id = UNSET
        elif isinstance(self.affected_org_id, UUID):
            affected_org_id = str(self.affected_org_id)
        else:
            affected_org_id = self.affected_org_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "error_class": error_class,
                "logger": logger,
                "guidance": guidance,
                "count": count,
                "status": status,
            }
        )
        if fingerprint is not UNSET:
            field_dict["fingerprint"] = fingerprint
        if module is not UNSET:
            field_dict["module"] = module
        if line is not UNSET:
            field_dict["line"] = line
        if message is not UNSET:
            field_dict["message"] = message
        if stack is not UNSET:
            field_dict["stack"] = stack
        if customer_affected is not UNSET:
            field_dict["customer_affected"] = customer_affected
        if escaped is not UNSET:
            field_dict["escaped"] = escaped
        if environment is not UNSET:
            field_dict["environment"] = environment
        if count_since_status is not UNSET:
            field_dict["count_since_status"] = count_since_status
        if first_seen_at is not UNSET:
            field_dict["first_seen_at"] = first_seen_at
        if last_seen_at is not UNSET:
            field_dict["last_seen_at"] = last_seen_at
        if status_note is not UNSET:
            field_dict["status_note"] = status_note
        if affected_subject is not UNSET:
            field_dict["affected_subject"] = affected_subject
        if affected_org_id is not UNSET:
            field_dict["affected_org_id"] = affected_org_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        error_class = d.pop("error_class")

        logger = d.pop("logger")

        guidance = d.pop("guidance")

        count = d.pop("count")

        status = PlatformErrorStatus(d.pop("status"))

        fingerprint = d.pop("fingerprint", UNSET)

        module = d.pop("module", UNSET)

        line = d.pop("line", UNSET)

        message = d.pop("message", UNSET)

        stack = d.pop("stack", UNSET)

        customer_affected = d.pop("customer_affected", UNSET)

        escaped = d.pop("escaped", UNSET)

        environment = d.pop("environment", UNSET)

        count_since_status = d.pop("count_since_status", UNSET)

        def _parse_first_seen_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                first_seen_at_type_0 = datetime.datetime.fromisoformat(data)

                return first_seen_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        first_seen_at = _parse_first_seen_at(d.pop("first_seen_at", UNSET))

        def _parse_last_seen_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_seen_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_seen_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_seen_at = _parse_last_seen_at(d.pop("last_seen_at", UNSET))

        status_note = d.pop("status_note", UNSET)

        affected_subject = d.pop("affected_subject", UNSET)

        def _parse_affected_org_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                affected_org_id_type_0 = UUID(data)

                return affected_org_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        affected_org_id = _parse_affected_org_id(d.pop("affected_org_id", UNSET))

        platform_error = cls(
            id=id,
            error_class=error_class,
            logger=logger,
            guidance=guidance,
            count=count,
            status=status,
            fingerprint=fingerprint,
            module=module,
            line=line,
            message=message,
            stack=stack,
            customer_affected=customer_affected,
            escaped=escaped,
            environment=environment,
            count_since_status=count_since_status,
            first_seen_at=first_seen_at,
            last_seen_at=last_seen_at,
            status_note=status_note,
            affected_subject=affected_subject,
            affected_org_id=affected_org_id,
        )

        platform_error.additional_properties = d
        return platform_error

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
