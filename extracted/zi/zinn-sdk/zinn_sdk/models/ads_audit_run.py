from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_audit_run_summary import AdsAuditRunSummary


T = TypeVar("T", bound="AdsAuditRun")


@_attrs_define
class AdsAuditRun:
    """One audit of one ad account (za-39: the platform-neutral audit for Microsoft Advertising; the Google audit for
    Google). Counts only, never vendor text.

        Attributes:
            id (UUID):
            started_at (datetime.datetime):
            finished_at (datetime.datetime | None):
            ok (bool):
            summary (AdsAuditRunSummary):
    """

    id: UUID
    started_at: datetime.datetime
    finished_at: datetime.datetime | None
    ok: bool
    summary: AdsAuditRunSummary
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        started_at = self.started_at.isoformat()

        finished_at: None | str
        if isinstance(self.finished_at, datetime.datetime):
            finished_at = self.finished_at.isoformat()
        else:
            finished_at = self.finished_at

        ok = self.ok

        summary = self.summary.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "started_at": started_at,
                "finished_at": finished_at,
                "ok": ok,
                "summary": summary,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_audit_run_summary import AdsAuditRunSummary  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        started_at = datetime.datetime.fromisoformat(d.pop("started_at"))

        def _parse_finished_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                finished_at_type_0 = datetime.datetime.fromisoformat(data)

                return finished_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        finished_at = _parse_finished_at(d.pop("finished_at"))

        ok = d.pop("ok")

        summary = AdsAuditRunSummary.from_dict(d.pop("summary"))

        ads_audit_run = cls(
            id=id,
            started_at=started_at,
            finished_at=finished_at,
            ok=ok,
            summary=summary,
        )

        ads_audit_run.additional_properties = d
        return ads_audit_run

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
