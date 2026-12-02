from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.site_scheduled_task_write_kind import SiteScheduledTaskWriteKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteScheduledTaskWrite")


@_attrs_define
class SiteScheduledTaskWrite:
    """The fields of a task. On create, `name`, `kind` and `schedule` are expected (`kind` defaults to `command` and `name`
    to "Scheduled task" for older clients that send only `schedule` + `command`). On update, only the fields given
    change.

        Attributes:
            name (str | Unset):  Example: Send newsletter.
            kind (SiteScheduledTaskWriteKind | Unset):
            target (str | Unset): The command (one line), the .php path inside the site folder, or the address. Example:
                scripts/nightly.php.
            command (str | Unset): The old field — the same as `target` for a `command` task.
            schedule (str | Unset): Five fields `minute hour day-of-month month day-of-week`, UTC, or @hourly, @daily,
                @weekly, @monthly, @yearly. At most once every 5 minutes. Example: 30 2 * * 1-5.
            email_output (str | Unset): An address to mail each scheduled run's output to, or empty for none. Example:
                ops@example.com.
            enabled (bool | Unset): Switch the task on (default) or off.
    """

    name: str | Unset = UNSET
    kind: SiteScheduledTaskWriteKind | Unset = UNSET
    target: str | Unset = UNSET
    command: str | Unset = UNSET
    schedule: str | Unset = UNSET
    email_output: str | Unset = UNSET
    enabled: bool | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        kind: str | Unset = UNSET
        if not isinstance(self.kind, Unset):
            kind = self.kind.value

        target = self.target

        command = self.command

        schedule = self.schedule

        email_output = self.email_output

        enabled = self.enabled

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if name is not UNSET:
            field_dict["name"] = name
        if kind is not UNSET:
            field_dict["kind"] = kind
        if target is not UNSET:
            field_dict["target"] = target
        if command is not UNSET:
            field_dict["command"] = command
        if schedule is not UNSET:
            field_dict["schedule"] = schedule
        if email_output is not UNSET:
            field_dict["email_output"] = email_output
        if enabled is not UNSET:
            field_dict["enabled"] = enabled

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name", UNSET)

        _kind = d.pop("kind", UNSET)
        kind: SiteScheduledTaskWriteKind | Unset
        if isinstance(_kind, Unset):
            kind = UNSET
        else:
            kind = SiteScheduledTaskWriteKind(_kind)

        target = d.pop("target", UNSET)

        command = d.pop("command", UNSET)

        schedule = d.pop("schedule", UNSET)

        email_output = d.pop("email_output", UNSET)

        enabled = d.pop("enabled", UNSET)

        site_scheduled_task_write = cls(
            name=name,
            kind=kind,
            target=target,
            command=command,
            schedule=schedule,
            email_output=email_output,
            enabled=enabled,
        )

        return site_scheduled_task_write
