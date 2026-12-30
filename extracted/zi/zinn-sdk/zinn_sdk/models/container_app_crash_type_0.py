from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.container_app_crash_type_0_kind import ContainerAppCrashType0Kind
from ..types import UNSET, Unset

T = TypeVar("T", bound="ContainerAppCrashType0")


@_attrs_define
class ContainerAppCrashType0:
    """Why the app is not serving, machine-readable so a screen can explain it in the customer's language (written by the
    health sweep; null while it serves). `exited`: the process ended right after starting (`exit_code`; 0 means the
    image ran a command, not a web server); `health_check`: our liveness check stopped it because nothing answered on
    `port` (or `health_path`), whatever exit code that stop left; `out_of_memory`: stopped because of memory: it used
    more than its plan has (`limit_mb`), or, for an app on the free plan, the server was full; `starting`: first run, up
    for under two minutes and not answering yet (still booting, not a fault); `not_listening`: it runs but nothing
    answers on `port`; `image_pull`: the image could not be downloaded; `waiting_room`: our server has no free place for
    it (`reason` is `full` or `maintenance`, `since` when the wait began), no fault of the app, which starts by itself;
    `other`: the cluster's own `reason`.

        Attributes:
            kind (ContainerAppCrashType0Kind):
            exit_code (int | None):
            reason (str):
            since (datetime.datetime | Unset): `waiting_room` only.
            limit_mb (int | Unset): `out_of_memory` only: the app's memory in MB.
            cause (str | Unset): `exited` only: the cause found in the app's output (the codes of
                `ContainerReleaseOutcome.cause`), empty when none is named.
            subject (str | Unset): The file, variable or port `cause` names.
    """

    kind: ContainerAppCrashType0Kind
    exit_code: int | None
    reason: str
    since: datetime.datetime | Unset = UNSET
    limit_mb: int | Unset = UNSET
    cause: str | Unset = UNSET
    subject: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        exit_code: int | None
        exit_code = self.exit_code

        reason = self.reason

        since: str | Unset = UNSET
        if not isinstance(self.since, Unset):
            since = self.since.isoformat()

        limit_mb = self.limit_mb

        cause = self.cause

        subject = self.subject

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "exit_code": exit_code,
                "reason": reason,
            }
        )
        if since is not UNSET:
            field_dict["since"] = since
        if limit_mb is not UNSET:
            field_dict["limit_mb"] = limit_mb
        if cause is not UNSET:
            field_dict["cause"] = cause
        if subject is not UNSET:
            field_dict["subject"] = subject

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = ContainerAppCrashType0Kind(d.pop("kind"))

        def _parse_exit_code(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        exit_code = _parse_exit_code(d.pop("exit_code"))

        reason = d.pop("reason")

        _since = d.pop("since", UNSET)
        since: datetime.datetime | Unset
        if isinstance(_since, Unset):
            since = UNSET
        else:
            since = datetime.datetime.fromisoformat(_since)

        limit_mb = d.pop("limit_mb", UNSET)

        cause = d.pop("cause", UNSET)

        subject = d.pop("subject", UNSET)

        container_app_crash_type_0 = cls(
            kind=kind,
            exit_code=exit_code,
            reason=reason,
            since=since,
            limit_mb=limit_mb,
            cause=cause,
            subject=subject,
        )

        container_app_crash_type_0.additional_properties = d
        return container_app_crash_type_0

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
