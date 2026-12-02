from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ops_digest_kind import OpsDigestKind
from ..models.ops_digest_severity import OpsDigestSeverity

T = TypeVar("T", bound="OpsDigest")


@_attrs_define
class OpsDigest:
    """One operator digest exactly as the workflow that computed it reported it. Platform data: no tenant, no customer
    hostnames, no secrets.

        Attributes:
            id (UUID):
            kind (OpsDigestKind):
            severity (OpsDigestSeverity): `crit` means the digest found something that needs action.
            title (str):
            body (str): Markdown. Render escape-first; never as raw HTML.
            workflow_run_url (str): The GitHub Actions run that computed it.
            emailed (bool): Whether the mail provider accepted the e-mail copy, as the workflow reported it. `false` means
                the owner did not get this one by e-mail.
            reported_at (datetime.datetime):
    """

    id: UUID
    kind: OpsDigestKind
    severity: OpsDigestSeverity
    title: str
    body: str
    workflow_run_url: str
    emailed: bool
    reported_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        kind = self.kind.value

        severity = self.severity.value

        title = self.title

        body = self.body

        workflow_run_url = self.workflow_run_url

        emailed = self.emailed

        reported_at = self.reported_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "kind": kind,
                "severity": severity,
                "title": title,
                "body": body,
                "workflow_run_url": workflow_run_url,
                "emailed": emailed,
                "reported_at": reported_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        kind = OpsDigestKind(d.pop("kind"))

        severity = OpsDigestSeverity(d.pop("severity"))

        title = d.pop("title")

        body = d.pop("body")

        workflow_run_url = d.pop("workflow_run_url")

        emailed = d.pop("emailed")

        reported_at = datetime.datetime.fromisoformat(d.pop("reported_at"))

        ops_digest = cls(
            id=id,
            kind=kind,
            severity=severity,
            title=title,
            body=body,
            workflow_run_url=workflow_run_url,
            emailed=emailed,
            reported_at=reported_at,
        )

        ops_digest.additional_properties = d
        return ops_digest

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
