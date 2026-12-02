from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.domain_vet_summary_status import DomainVetSummaryStatus
from ..models.domain_vet_summary_verdict_type_1 import DomainVetSummaryVerdictType1
from ..models.domain_vet_summary_verdict_type_2_type_1 import DomainVetSummaryVerdictType2Type1
from ..models.domain_vet_summary_verdict_type_3_type_1 import DomainVetSummaryVerdictType3Type1

if TYPE_CHECKING:
    from ..models.domain_vet_reason import DomainVetReason
    from ..models.domain_vet_report_parts import DomainVetReportParts


T = TypeVar("T", bound="DomainVetReport")


@_attrs_define
class DomainVetReport:
    """
    Attributes:
        id (UUID):
        domain (str):
        location_code (int):
        status (DomainVetSummaryStatus):
        score (int | None):
        verdict (DomainVetSummaryVerdictType1 | DomainVetSummaryVerdictType2Type1 | DomainVetSummaryVerdictType3Type1 |
            None):
        created_at (datetime.datetime):
        finished_at (datetime.datetime | None):
        reasons (list[DomainVetReason]):
        parts (DomainVetReportParts): The evidence, keyed by part (`links`, `history`, `anchors`, `refdomains`,
            `overview`, `organic`, `lost`, `traffic`, `index`, `whois` — the registry's own RDAP record — and `archive`).
        missing (list[str]):
        credits_ (int):
        error_code (None | str):
        started_at (datetime.datetime | None):
    """

    id: UUID
    domain: str
    location_code: int
    status: DomainVetSummaryStatus
    score: int | None
    verdict: DomainVetSummaryVerdictType1 | DomainVetSummaryVerdictType2Type1 | DomainVetSummaryVerdictType3Type1 | None
    created_at: datetime.datetime
    finished_at: datetime.datetime | None
    reasons: list[DomainVetReason]
    parts: DomainVetReportParts
    missing: list[str]
    credits_: int
    error_code: None | str
    started_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        domain = self.domain

        location_code = self.location_code

        status = self.status.value

        score: int | None
        score = self.score

        verdict: None | str
        if isinstance(self.verdict, DomainVetSummaryVerdictType1):
            verdict = self.verdict.value
        elif isinstance(self.verdict, DomainVetSummaryVerdictType2Type1):
            verdict = self.verdict.value
        elif isinstance(self.verdict, DomainVetSummaryVerdictType3Type1):
            verdict = self.verdict.value
        else:
            verdict = self.verdict

        created_at = self.created_at.isoformat()

        finished_at: None | str
        if isinstance(self.finished_at, datetime.datetime):
            finished_at = self.finished_at.isoformat()
        else:
            finished_at = self.finished_at

        reasons = []
        for reasons_item_data in self.reasons:
            reasons_item = reasons_item_data.to_dict()
            reasons.append(reasons_item)

        parts = self.parts.to_dict()

        missing = self.missing

        credits_ = self.credits_

        error_code: None | str
        error_code = self.error_code

        started_at: None | str
        if isinstance(self.started_at, datetime.datetime):
            started_at = self.started_at.isoformat()
        else:
            started_at = self.started_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "domain": domain,
                "location_code": location_code,
                "status": status,
                "score": score,
                "verdict": verdict,
                "created_at": created_at,
                "finished_at": finished_at,
                "reasons": reasons,
                "parts": parts,
                "missing": missing,
                "credits": credits_,
                "error_code": error_code,
                "started_at": started_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.domain_vet_reason import DomainVetReason  # noqa: PLC0415
        from ..models.domain_vet_report_parts import DomainVetReportParts  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        domain = d.pop("domain")

        location_code = d.pop("location_code")

        status = DomainVetSummaryStatus(d.pop("status"))

        def _parse_score(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        score = _parse_score(d.pop("score"))

        def _parse_verdict(
            data: object,
        ) -> (
            DomainVetSummaryVerdictType1 | DomainVetSummaryVerdictType2Type1 | DomainVetSummaryVerdictType3Type1 | None
        ):
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                verdict_type_1 = DomainVetSummaryVerdictType1(data)

                return verdict_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                verdict_type_2_type_1 = DomainVetSummaryVerdictType2Type1(data)

                return verdict_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                verdict_type_3_type_1 = DomainVetSummaryVerdictType3Type1(data)

                return verdict_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                DomainVetSummaryVerdictType1
                | DomainVetSummaryVerdictType2Type1
                | DomainVetSummaryVerdictType3Type1
                | None,
                data,
            )

        verdict = _parse_verdict(d.pop("verdict"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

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

        reasons = []
        _reasons = d.pop("reasons")
        for reasons_item_data in _reasons:
            reasons_item = DomainVetReason.from_dict(reasons_item_data)

            reasons.append(reasons_item)

        parts = DomainVetReportParts.from_dict(d.pop("parts"))

        missing = cast(list[str], d.pop("missing"))

        credits_ = d.pop("credits")

        def _parse_error_code(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        error_code = _parse_error_code(d.pop("error_code"))

        def _parse_started_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                started_at_type_0 = datetime.datetime.fromisoformat(data)

                return started_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        started_at = _parse_started_at(d.pop("started_at"))

        domain_vet_report = cls(
            id=id,
            domain=domain,
            location_code=location_code,
            status=status,
            score=score,
            verdict=verdict,
            created_at=created_at,
            finished_at=finished_at,
            reasons=reasons,
            parts=parts,
            missing=missing,
            credits_=credits_,
            error_code=error_code,
            started_at=started_at,
        )

        domain_vet_report.additional_properties = d
        return domain_vet_report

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
