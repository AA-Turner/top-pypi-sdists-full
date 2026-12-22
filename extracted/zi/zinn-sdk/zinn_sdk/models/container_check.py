from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.container_check_status import ContainerCheckStatus

if TYPE_CHECKING:
    from ..models.container_check_finding import ContainerCheckFinding
    from ..models.container_check_meta import ContainerCheckMeta


T = TypeVar("T", bound="ContainerCheck")


@_attrs_define
class ContainerCheck:
    """
    Attributes:
        kind (str): The check: `dependencies` (packages), `browser` (the home page and up to four of its own links
            rendered in a real browser on a phone (390px) and a desktop (1440px) screen) or `speed` (Lighthouse scores,
            speed hints and failing accessibility audits).
        status (ContainerCheckStatus):
        summary (str): A one-line English summary (the UI builds its own from `meta`).
        findings (list[ContainerCheckFinding]):
        meta (ContainerCheckMeta): Counts and context. `dependencies`: `packages`, `advisories`, `bad`,
            `packages_affected`, `outdated`, `major_behind`, `not_published`, `lookalike`, `files`, `git_url`, `git_ref`,
            `reason`. `browser`: `url`, `pages`, `console_errors`, `page_errors`, `failed_requests`, `bad_status`,
            `not_rendered`, and `results[]` (one per page and screen: `path`, `viewport` phone|desktop, `status`,
            `console_errors[]`, `page_errors[]`, `failed_requests[]`, `error`, and a `screenshot` data URL kept only for a
            page with a problem). `speed`: `url`, `scores` (`performance`, `accessibility`, `best_practices`, 0-100 or
            null), `hints[]` (`id`, `savings_ms`, `savings_bytes`; ids are stable advice keys such as `renderBlocking`,
            `images`, `unusedJs`), `a11y[]` (advice keys such as `contrast`, `imageAlt`) and `reason` when the check could
            not run.
        checked_at (datetime.datetime):
    """

    kind: str
    status: ContainerCheckStatus
    summary: str
    findings: list[ContainerCheckFinding]
    meta: ContainerCheckMeta
    checked_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind

        status = self.status.value

        summary = self.summary

        findings = []
        for findings_item_data in self.findings:
            findings_item = findings_item_data.to_dict()
            findings.append(findings_item)

        meta = self.meta.to_dict()

        checked_at = self.checked_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "status": status,
                "summary": summary,
                "findings": findings,
                "meta": meta,
                "checked_at": checked_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.container_check_finding import ContainerCheckFinding  # noqa: PLC0415
        from ..models.container_check_meta import ContainerCheckMeta  # noqa: PLC0415

        d = dict(src_dict)
        kind = d.pop("kind")

        status = ContainerCheckStatus(d.pop("status"))

        summary = d.pop("summary")

        findings = []
        _findings = d.pop("findings")
        for findings_item_data in _findings:
            findings_item = ContainerCheckFinding.from_dict(findings_item_data)

            findings.append(findings_item)

        meta = ContainerCheckMeta.from_dict(d.pop("meta"))

        checked_at = datetime.datetime.fromisoformat(d.pop("checked_at"))

        container_check = cls(
            kind=kind,
            status=status,
            summary=summary,
            findings=findings,
            meta=meta,
            checked_at=checked_at,
        )

        container_check.additional_properties = d
        return container_check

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
