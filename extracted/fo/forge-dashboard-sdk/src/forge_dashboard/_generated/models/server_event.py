from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..models.server_event_kind import ServerEventKind
from ..models.server_event_severity import ServerEventSeverity
from ..types import UNSET, Unset
from typing import cast
import datetime

if TYPE_CHECKING:
  from ..models.server_event_attrs import ServerEventAttrs





T = TypeVar("T", bound="ServerEvent")



@_attrs_define
class ServerEvent:
    """ One thing the server did. A field with nothing to say is left out.

        Attributes:
            id (int):
            at (datetime.datetime): UTC, to the millisecond.
            type_ (ServerEventKind): What kind of thing the server did.
            severity (ServerEventSeverity):
            subject (str | Unset): What the event was about: a route pattern, for a forge call one of ForgeCallSubject, for
                an MCP call the tool's name, `stream` for a live stream, `delivery` for a webhook delivery, `hook` for a webhook
                the server couldn't check or maintain, `server` for a start or stop, the part of a dashboard answer that was
                left out, or, for an automation event, `auto_merge`, `queued_action` or `merge_stack`. A `scheduled_merge` event
                is about `scheduled_merge`: its `code` is `scheduled`, `pushed`, `cancelled`, `merged`, `left` (no longer open)
                or `not_merged`, a `warn` recorded once per head when checks passed and the forge still hasn't merged after a
                few minutes. A merge that only a refresh saw is recorded `left`, since the list of open pull requests doesn't
                say how one ended. `attrs` name the forge, repo, number, head, mergeStatus and ci. An `auth` event is about the
                step of signing in or setup, such as `sign_in`. A `request` event that ended 4xx or 5xx with a JSON error body
                keeps the body's `error` and `code` in `attrs` as `response_message` and `response_code`, masked like a log
                line, with control characters replaced by a space and each cut to 200 bytes. An event with no such body, as a
                2xx or an older event, has neither.
            method (str | Unset):
            status (int | Unset):
            duration_ms (int | Unset):
            code (str | Unset): A stable code for the outcome.
            actor (str | Unset):
            attrs (ServerEventAttrs | Unset):
     """

    id: int
    at: datetime.datetime
    type_: ServerEventKind
    severity: ServerEventSeverity
    subject: str | Unset = UNSET
    method: str | Unset = UNSET
    status: int | Unset = UNSET
    duration_ms: int | Unset = UNSET
    code: str | Unset = UNSET
    actor: str | Unset = UNSET
    attrs: ServerEventAttrs | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        from ..models.server_event_attrs import ServerEventAttrs # noqa: PLC0415
        id = self.id

        at = self.at.isoformat()

        type_ = self.type_.value

        severity = self.severity.value

        subject = self.subject

        method = self.method

        status = self.status

        duration_ms = self.duration_ms

        code = self.code

        actor = self.actor

        attrs: dict[str, Any] | Unset = UNSET
        if not isinstance(self.attrs, Unset):
            attrs = self.attrs.to_dict()


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "id": id,
            "at": at,
            "type": type_,
            "severity": severity,
        })
        if subject is not UNSET:
            field_dict["subject"] = subject
        if method is not UNSET:
            field_dict["method"] = method
        if status is not UNSET:
            field_dict["status"] = status
        if duration_ms is not UNSET:
            field_dict["durationMs"] = duration_ms
        if code is not UNSET:
            field_dict["code"] = code
        if actor is not UNSET:
            field_dict["actor"] = actor
        if attrs is not UNSET:
            field_dict["attrs"] = attrs

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.server_event_attrs import ServerEventAttrs # noqa: PLC0415
        d = dict(src_dict)
        id = d.pop("id")

        at = datetime.datetime.fromisoformat(d.pop("at"))




        type_ = ServerEventKind(d.pop("type"))




        severity = ServerEventSeverity(d.pop("severity"))




        subject = d.pop("subject", UNSET)

        method = d.pop("method", UNSET)

        status = d.pop("status", UNSET)

        duration_ms = d.pop("durationMs", UNSET)

        code = d.pop("code", UNSET)

        actor = d.pop("actor", UNSET)

        _attrs = d.pop("attrs", UNSET)
        attrs: ServerEventAttrs | Unset
        if isinstance(_attrs,  Unset):
            attrs = UNSET
        else:
            attrs = ServerEventAttrs.from_dict(_attrs)




        server_event = cls(
            id=id,
            at=at,
            type_=type_,
            severity=severity,
            subject=subject,
            method=method,
            status=status,
            duration_ms=duration_ms,
            code=code,
            actor=actor,
            attrs=attrs,
        )


        server_event.additional_properties = d
        return server_event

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
