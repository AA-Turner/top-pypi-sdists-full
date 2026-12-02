from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.site_scheduled_task_kind import SiteScheduledTaskKind
from ..models.site_scheduled_task_source import SiteScheduledTaskSource

T = TypeVar("T", bound="SiteScheduledTask")


@_attrs_define
class SiteScheduledTask:
    """One scheduled task (cron job) on a site. `source: panel` is managed here (panel, API, MCP); `source: crontab` is a
    line added over SSH, listed read-only.

        Attributes:
            id (str): A UUID for a managed task; a 16-character id for a crontab line. Example: 01a11760-2553-7196-acae-
                ec179099437f.
            name (str): The name the customer gave it (empty for a crontab line). Example: Send newsletter.
            kind (SiteScheduledTaskKind): `command` a shell command; `php` a .php file in the site folder run with the
                site's PHP version; `url` open an http(s) address; `wpcron` WordPress's due events.
            target (str): The command, the script path or the address (empty for `wpcron`). Example: scripts/nightly.php.
            schedule (str): Five fields, UTC, as written to the crontab. A `*/N` minute field is moved to a fixed offset
                inside its window, so this can differ from what was sent. Example: 7-59/15 * * * *.
            command (str): The command line for a `command` task (the old field); empty otherwise.
            enabled (bool): Whether the customer has it switched on.
            email_output (str): Where each scheduled run's output is mailed, or `""`.
            paused_reason (str): `staff` when our team switched it off; `""` otherwise.
            source (SiteScheduledTaskSource):
            site_id (str):
            site_domain (str): Filled on the account-wide list.
    """

    id: str
    name: str
    kind: SiteScheduledTaskKind
    target: str
    schedule: str
    command: str
    enabled: bool
    email_output: str
    paused_reason: str
    source: SiteScheduledTaskSource
    site_id: str
    site_domain: str

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        name = self.name

        kind = self.kind.value

        target = self.target

        schedule = self.schedule

        command = self.command

        enabled = self.enabled

        email_output = self.email_output

        paused_reason = self.paused_reason

        source = self.source.value

        site_id = self.site_id

        site_domain = self.site_domain

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "name": name,
                "kind": kind,
                "target": target,
                "schedule": schedule,
                "command": command,
                "enabled": enabled,
                "email_output": email_output,
                "paused_reason": paused_reason,
                "source": source,
                "site_id": site_id,
                "site_domain": site_domain,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        name = d.pop("name")

        kind = SiteScheduledTaskKind(d.pop("kind"))

        target = d.pop("target")

        schedule = d.pop("schedule")

        command = d.pop("command")

        enabled = d.pop("enabled")

        email_output = d.pop("email_output")

        paused_reason = d.pop("paused_reason")

        source = SiteScheduledTaskSource(d.pop("source"))

        site_id = d.pop("site_id")

        site_domain = d.pop("site_domain")

        site_scheduled_task = cls(
            id=id,
            name=name,
            kind=kind,
            target=target,
            schedule=schedule,
            command=command,
            enabled=enabled,
            email_output=email_output,
            paused_reason=paused_reason,
            source=source,
            site_id=site_id,
            site_domain=site_domain,
        )

        return site_scheduled_task
