from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.domain_vet_summary_status import DomainVetSummaryStatus
from ..models.domain_vet_summary_verdict_type_1 import DomainVetSummaryVerdictType1
from ..models.domain_vet_summary_verdict_type_2_type_1 import DomainVetSummaryVerdictType2Type1
from ..models.domain_vet_summary_verdict_type_3_type_1 import DomainVetSummaryVerdictType3Type1
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminDomainVetReport")


@_attrs_define
class AdminDomainVetReport:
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
        cost_usd (str):
        org_id (UUID | Unset):
        org_name (str | Unset): The organisation's name, on the summary's recent list (DAY-0881); empty when the org no
            longer exists.
    """

    id: UUID
    domain: str
    location_code: int
    status: DomainVetSummaryStatus
    score: int | None
    verdict: DomainVetSummaryVerdictType1 | DomainVetSummaryVerdictType2Type1 | DomainVetSummaryVerdictType3Type1 | None
    created_at: datetime.datetime
    finished_at: datetime.datetime | None
    cost_usd: str
    org_id: UUID | Unset = UNSET
    org_name: str | Unset = UNSET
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

        cost_usd = self.cost_usd

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        org_name = self.org_name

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
                "cost_usd": cost_usd,
            }
        )
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if org_name is not UNSET:
            field_dict["org_name"] = org_name

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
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

        cost_usd = d.pop("cost_usd")

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        org_name = d.pop("org_name", UNSET)

        admin_domain_vet_report = cls(
            id=id,
            domain=domain,
            location_code=location_code,
            status=status,
            score=score,
            verdict=verdict,
            created_at=created_at,
            finished_at=finished_at,
            cost_usd=cost_usd,
            org_id=org_id,
            org_name=org_name,
        )

        admin_domain_vet_report.additional_properties = d
        return admin_domain_vet_report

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
