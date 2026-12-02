from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ticket_deflection_answer import TicketDeflectionAnswer
    from ..models.ticket_deflection_articles_item import TicketDeflectionArticlesItem
    from ..models.ticket_deflection_finding import TicketDeflectionFinding
    from ..models.ticket_deflection_incident import TicketDeflectionIncident


T = TypeVar("T", bound="TicketDeflection")


@_attrs_define
class TicketDeflection:
    """
    Attributes:
        articles (list[TicketDeflectionArticlesItem]):
        findings (list[TicketDeflectionFinding]):
        applied (list[str]): Remedies applied automatically. ⛔ Only remedies on an explicit, audited allow-list are ever
            applied without a human.
        checks_incomplete (bool): ⛔ True when a live check could not run. "We found nothing wrong" and "we could not
            look" are different answers and must render differently.
        incidents (list[TicketDeflectionIncident]): Open public incidents affecting this customer. ⛔ NOTHING HERE BLOCKS
            THE FORM — owner ruling 2026-08-24 was *warn prominently, still let them submit*. A customer with a genuinely
            different problem must never be argued out of asking for help, and one who submits anyway has told us the
            incident copy did not answer them.
        status_url (str): The public status page in the reader's language, for the "follow this to resolution" link. ⛔ A
            separate origin with no shared fate with the platform (docs/121 §1), so it cannot read our locale — the language
            travels in the URL.
        deflection_id (UUID | Unset): Present when `ask_ai` was sent. Pass it to `POST /v1/tickets` as `deflection_id`
            when the customer still sends the ticket, or to `POST /v1/tickets/deflect/{deflectionId}/solved` when the answer
            solved it.
        answer (TicketDeflectionAnswer | Unset): The AI answer in front of the ticket form (s1014 L39). ⛔ Never blocks
            the ticket: the form always offers "Still need help? Send it to the team" beside it.
    """

    articles: list[TicketDeflectionArticlesItem]
    findings: list[TicketDeflectionFinding]
    applied: list[str]
    checks_incomplete: bool
    incidents: list[TicketDeflectionIncident]
    status_url: str
    deflection_id: UUID | Unset = UNSET
    answer: TicketDeflectionAnswer | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        articles = []
        for articles_item_data in self.articles:
            articles_item = articles_item_data.to_dict()
            articles.append(articles_item)

        findings = []
        for findings_item_data in self.findings:
            findings_item = findings_item_data.to_dict()
            findings.append(findings_item)

        applied = self.applied

        checks_incomplete = self.checks_incomplete

        incidents = []
        for incidents_item_data in self.incidents:
            incidents_item = incidents_item_data.to_dict()
            incidents.append(incidents_item)

        status_url = self.status_url

        deflection_id: str | Unset = UNSET
        if not isinstance(self.deflection_id, Unset):
            deflection_id = str(self.deflection_id)

        answer: dict[str, Any] | Unset = UNSET
        if not isinstance(self.answer, Unset):
            answer = self.answer.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "articles": articles,
                "findings": findings,
                "applied": applied,
                "checks_incomplete": checks_incomplete,
                "incidents": incidents,
                "status_url": status_url,
            }
        )
        if deflection_id is not UNSET:
            field_dict["deflection_id"] = deflection_id
        if answer is not UNSET:
            field_dict["answer"] = answer

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ticket_deflection_answer import TicketDeflectionAnswer  # noqa: PLC0415
        from ..models.ticket_deflection_articles_item import TicketDeflectionArticlesItem  # noqa: PLC0415
        from ..models.ticket_deflection_finding import TicketDeflectionFinding  # noqa: PLC0415
        from ..models.ticket_deflection_incident import TicketDeflectionIncident  # noqa: PLC0415

        d = dict(src_dict)
        articles = []
        _articles = d.pop("articles")
        for articles_item_data in _articles:
            articles_item = TicketDeflectionArticlesItem.from_dict(articles_item_data)

            articles.append(articles_item)

        findings = []
        _findings = d.pop("findings")
        for findings_item_data in _findings:
            findings_item = TicketDeflectionFinding.from_dict(findings_item_data)

            findings.append(findings_item)

        applied = cast(list[str], d.pop("applied"))

        checks_incomplete = d.pop("checks_incomplete")

        incidents = []
        _incidents = d.pop("incidents")
        for incidents_item_data in _incidents:
            incidents_item = TicketDeflectionIncident.from_dict(incidents_item_data)

            incidents.append(incidents_item)

        status_url = d.pop("status_url")

        _deflection_id = d.pop("deflection_id", UNSET)
        deflection_id: UUID | Unset
        if isinstance(_deflection_id, Unset):
            deflection_id = UNSET
        else:
            deflection_id = UUID(_deflection_id)

        _answer = d.pop("answer", UNSET)
        answer: TicketDeflectionAnswer | Unset
        if isinstance(_answer, Unset):
            answer = UNSET
        else:
            answer = TicketDeflectionAnswer.from_dict(_answer)

        ticket_deflection = cls(
            articles=articles,
            findings=findings,
            applied=applied,
            checks_incomplete=checks_incomplete,
            incidents=incidents,
            status_url=status_url,
            deflection_id=deflection_id,
            answer=answer,
        )

        ticket_deflection.additional_properties = d
        return ticket_deflection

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
