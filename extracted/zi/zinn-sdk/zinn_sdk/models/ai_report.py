from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ai_report_kind import AiReportKind
from ..models.extra_purchase_status import ExtraPurchaseStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.agent_proposal import AgentProposal


T = TypeVar("T", bound="AiReport")


@_attrs_define
class AiReport:
    """One report written by an AI product the customer bought.

    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        kind (AiReportKind): Which AI product wrote this report. ⛔ Both products write to the same store and arrive in
            the same list, so without this a $19 update pre-flight and a $39 site review render as indistinguishable
            paragraphs and the customer cannot tell which thing they paid for.
        status (ExtraPurchaseStatus): An extra purchase's lifecycle state. `awaiting_payment` (Q225): placed by a one-
            click buy with nothing on file to charge, waiting for the customer to pay its order on-session — never charged,
            never a failure, and not a product the customer holds until it moves to `fulfilling`. `superseded` (Q321): an
            SEO tool tier replaced by an upgrade of the same tool — paid for the periods it covered, its renewal stopped,
            and it no longer grants anything.
        report (str): The written review. ⛔ Empty while fulfilment is still running — which a client must render as "in
            progress", never as "no problems found".
        failure_reason (str): Why the review was refused, when it was. Surfaced rather than swallowed: a refused review
            is refunded, and a customer whose charge came back with no explanation opens a ticket asking why.
        created_at (datetime.datetime):
        proposals (list[AgentProposal]):
        site_id (None | Unset | UUID):
        completed_at (datetime.datetime | None | Unset):
    """

    id: UUID
    kind: AiReportKind
    status: ExtraPurchaseStatus
    report: str
    failure_reason: str
    created_at: datetime.datetime
    proposals: list[AgentProposal]
    site_id: None | Unset | UUID = UNSET
    completed_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        kind = self.kind.value

        status = self.status.value

        report = self.report

        failure_reason = self.failure_reason

        created_at = self.created_at.isoformat()

        proposals = []
        for proposals_item_data in self.proposals:
            proposals_item = proposals_item_data.to_dict()
            proposals.append(proposals_item)

        site_id: None | str | Unset
        if isinstance(self.site_id, Unset):
            site_id = UNSET
        elif isinstance(self.site_id, UUID):
            site_id = str(self.site_id)
        else:
            site_id = self.site_id

        completed_at: None | str | Unset
        if isinstance(self.completed_at, Unset):
            completed_at = UNSET
        elif isinstance(self.completed_at, datetime.datetime):
            completed_at = self.completed_at.isoformat()
        else:
            completed_at = self.completed_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "kind": kind,
                "status": status,
                "report": report,
                "failure_reason": failure_reason,
                "created_at": created_at,
                "proposals": proposals,
            }
        )
        if site_id is not UNSET:
            field_dict["site_id"] = site_id
        if completed_at is not UNSET:
            field_dict["completed_at"] = completed_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.agent_proposal import AgentProposal  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        kind = AiReportKind(d.pop("kind"))

        status = ExtraPurchaseStatus(d.pop("status"))

        report = d.pop("report")

        failure_reason = d.pop("failure_reason")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        proposals = []
        _proposals = d.pop("proposals")
        for proposals_item_data in _proposals:
            proposals_item = AgentProposal.from_dict(proposals_item_data)

            proposals.append(proposals_item)

        def _parse_site_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                site_id_type_0 = UUID(data)

                return site_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        site_id = _parse_site_id(d.pop("site_id", UNSET))

        def _parse_completed_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                completed_at_type_0 = datetime.datetime.fromisoformat(data)

                return completed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        completed_at = _parse_completed_at(d.pop("completed_at", UNSET))

        ai_report = cls(
            id=id,
            kind=kind,
            status=status,
            report=report,
            failure_reason=failure_reason,
            created_at=created_at,
            proposals=proposals,
            site_id=site_id,
            completed_at=completed_at,
        )

        ai_report.additional_properties = d
        return ai_report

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
