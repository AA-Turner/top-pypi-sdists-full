from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ActiveAlert")


@_attrs_define
class ActiveAlert:
    """One firing alert, carrying the SENTENCES rather than the label soup. `summary`, `description`, `upgrade` and
    `runbook` are Alertmanager ANNOTATIONS - they do not exist in PromQL, which is why this reads Alertmanager and not
    Prometheus.

        Attributes:
            name (str): The rule that fired.
            severity (str): `critical`, `warning` or `info` - whatever the rule set.
            summary (str): One line - what broke.
            description (str): What it means and why it matters, in plain English.
            upgrade (str): What to buy or change, with a price where one applies. Empty for the many alerts that are not
                about capacity.
            runbook (str): Commands that confirm or fix it.
            scope (str): Where - namespace/pod, node, or volume, whichever the rule carried. Empty for a cluster-wide alert
                rather than a misleading guess.
            started_at (str): When it began firing.
            silenced (bool): A human muted this deliberately. Shown quietly rather than hidden, so a silence cannot outlive
                the incident it was created for unnoticed.
    """

    name: str
    severity: str
    summary: str
    description: str
    upgrade: str
    runbook: str
    scope: str
    started_at: str
    silenced: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        severity = self.severity

        summary = self.summary

        description = self.description

        upgrade = self.upgrade

        runbook = self.runbook

        scope = self.scope

        started_at = self.started_at

        silenced = self.silenced

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "severity": severity,
                "summary": summary,
                "description": description,
                "upgrade": upgrade,
                "runbook": runbook,
                "scope": scope,
                "started_at": started_at,
                "silenced": silenced,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        severity = d.pop("severity")

        summary = d.pop("summary")

        description = d.pop("description")

        upgrade = d.pop("upgrade")

        runbook = d.pop("runbook")

        scope = d.pop("scope")

        started_at = d.pop("started_at")

        silenced = d.pop("silenced")

        active_alert = cls(
            name=name,
            severity=severity,
            summary=summary,
            description=description,
            upgrade=upgrade,
            runbook=runbook,
            scope=scope,
            started_at=started_at,
            silenced=silenced,
        )

        active_alert.additional_properties = d
        return active_alert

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
