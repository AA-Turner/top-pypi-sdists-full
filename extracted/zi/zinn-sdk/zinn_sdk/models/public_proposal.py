from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.proposal_status import ProposalStatus
from ..models.public_proposal_direction import PublicProposalDirection
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.proposal_event import ProposalEvent
    from ..models.proposal_invoice import ProposalInvoice
    from ..models.public_proposal_document_type_0 import PublicProposalDocumentType0
    from ..models.public_proposal_labels import PublicProposalLabels
    from ..models.public_proposal_project_type_0 import PublicProposalProjectType0


T = TypeVar("T", bound="PublicProposal")


@_attrs_define
class PublicProposal:
    """
    Attributes:
        reference (str):
        status (ProposalStatus):
        revision (int):
        expired (bool):
        answerable (bool):
        history (list[ProposalEvent]):
        labels (PublicProposalLabels):
        document (None | PublicProposalDocumentType0 | Unset): The frozen revision the recipient reads — title, message,
            lines, totals.
        invoice (None | ProposalInvoice | Unset):
        project (None | PublicProposalProjectType0 | Unset): The project room — cards, messages and files — once paid.
        locale (str | Unset):
        direction (PublicProposalDirection | Unset):
        issuer_name (str | Unset):
    """

    reference: str
    status: ProposalStatus
    revision: int
    expired: bool
    answerable: bool
    history: list[ProposalEvent]
    labels: PublicProposalLabels
    document: None | PublicProposalDocumentType0 | Unset = UNSET
    invoice: None | ProposalInvoice | Unset = UNSET
    project: None | PublicProposalProjectType0 | Unset = UNSET
    locale: str | Unset = UNSET
    direction: PublicProposalDirection | Unset = UNSET
    issuer_name: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.proposal_invoice import ProposalInvoice  # noqa: PLC0415
        from ..models.public_proposal_document_type_0 import PublicProposalDocumentType0  # noqa: PLC0415
        from ..models.public_proposal_project_type_0 import PublicProposalProjectType0  # noqa: PLC0415

        reference = self.reference

        status = self.status.value

        revision = self.revision

        expired = self.expired

        answerable = self.answerable

        history = []
        for history_item_data in self.history:
            history_item = history_item_data.to_dict()
            history.append(history_item)

        labels = self.labels.to_dict()

        document: dict[str, Any] | None | Unset
        if isinstance(self.document, Unset):
            document = UNSET
        elif isinstance(self.document, PublicProposalDocumentType0):
            document = self.document.to_dict()
        else:
            document = self.document

        invoice: dict[str, Any] | None | Unset
        if isinstance(self.invoice, Unset):
            invoice = UNSET
        elif isinstance(self.invoice, ProposalInvoice):
            invoice = self.invoice.to_dict()
        else:
            invoice = self.invoice

        project: dict[str, Any] | None | Unset
        if isinstance(self.project, Unset):
            project = UNSET
        elif isinstance(self.project, PublicProposalProjectType0):
            project = self.project.to_dict()
        else:
            project = self.project

        locale = self.locale

        direction: str | Unset = UNSET
        if not isinstance(self.direction, Unset):
            direction = self.direction.value

        issuer_name = self.issuer_name

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "reference": reference,
                "status": status,
                "revision": revision,
                "expired": expired,
                "answerable": answerable,
                "history": history,
                "labels": labels,
            }
        )
        if document is not UNSET:
            field_dict["document"] = document
        if invoice is not UNSET:
            field_dict["invoice"] = invoice
        if project is not UNSET:
            field_dict["project"] = project
        if locale is not UNSET:
            field_dict["locale"] = locale
        if direction is not UNSET:
            field_dict["direction"] = direction
        if issuer_name is not UNSET:
            field_dict["issuer_name"] = issuer_name

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.proposal_event import ProposalEvent  # noqa: PLC0415
        from ..models.proposal_invoice import ProposalInvoice  # noqa: PLC0415
        from ..models.public_proposal_document_type_0 import PublicProposalDocumentType0  # noqa: PLC0415
        from ..models.public_proposal_labels import PublicProposalLabels  # noqa: PLC0415
        from ..models.public_proposal_project_type_0 import PublicProposalProjectType0  # noqa: PLC0415

        d = dict(src_dict)
        reference = d.pop("reference")

        status = ProposalStatus(d.pop("status"))

        revision = d.pop("revision")

        expired = d.pop("expired")

        answerable = d.pop("answerable")

        history = []
        _history = d.pop("history")
        for history_item_data in _history:
            history_item = ProposalEvent.from_dict(history_item_data)

            history.append(history_item)

        labels = PublicProposalLabels.from_dict(d.pop("labels"))

        def _parse_document(data: object) -> None | PublicProposalDocumentType0 | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                document_type_0 = PublicProposalDocumentType0.from_dict(data)

                return document_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | PublicProposalDocumentType0 | Unset, data)

        document = _parse_document(d.pop("document", UNSET))

        def _parse_invoice(data: object) -> None | ProposalInvoice | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                invoice_type_0 = ProposalInvoice.from_dict(data)

                return invoice_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | ProposalInvoice | Unset, data)

        invoice = _parse_invoice(d.pop("invoice", UNSET))

        def _parse_project(data: object) -> None | PublicProposalProjectType0 | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                project_type_0 = PublicProposalProjectType0.from_dict(data)

                return project_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | PublicProposalProjectType0 | Unset, data)

        project = _parse_project(d.pop("project", UNSET))

        locale = d.pop("locale", UNSET)

        _direction = d.pop("direction", UNSET)
        direction: PublicProposalDirection | Unset
        if isinstance(_direction, Unset):
            direction = UNSET
        else:
            direction = PublicProposalDirection(_direction)

        issuer_name = d.pop("issuer_name", UNSET)

        public_proposal = cls(
            reference=reference,
            status=status,
            revision=revision,
            expired=expired,
            answerable=answerable,
            history=history,
            labels=labels,
            document=document,
            invoice=invoice,
            project=project,
            locale=locale,
            direction=direction,
            issuer_name=issuer_name,
        )

        public_proposal.additional_properties = d
        return public_proposal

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
