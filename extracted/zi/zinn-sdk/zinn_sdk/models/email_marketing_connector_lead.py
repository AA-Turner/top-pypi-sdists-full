from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_connector_lead_consent import EmailMarketingConnectorLeadConsent
from ..models.email_marketing_connector_lead_outcome import EmailMarketingConnectorLeadOutcome
from ..models.email_marketing_connector_lead_via import EmailMarketingConnectorLeadVia

if TYPE_CHECKING:
    from ..models.email_marketing_connector_lead_fields import EmailMarketingConnectorLeadFields


T = TypeVar("T", bound="EmailMarketingConnectorLead")


@_attrs_define
class EmailMarketingConnectorLead:
    """
    Attributes:
        id (UUID):
        email (str):
        contact_id (None | UUID):
        via (EmailMarketingConnectorLeadVia):
        site (str):
        form (str):
        page_url (str):
        submitted_at (datetime.datetime):
        consent (EmailMarketingConnectorLeadConsent):
        outcome (EmailMarketingConnectorLeadOutcome):
        fields (EmailMarketingConnectorLeadFields):
        labels (list[str]):
    """

    id: UUID
    email: str
    contact_id: None | UUID
    via: EmailMarketingConnectorLeadVia
    site: str
    form: str
    page_url: str
    submitted_at: datetime.datetime
    consent: EmailMarketingConnectorLeadConsent
    outcome: EmailMarketingConnectorLeadOutcome
    fields: EmailMarketingConnectorLeadFields
    labels: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        email = self.email

        contact_id: None | str
        if isinstance(self.contact_id, UUID):
            contact_id = str(self.contact_id)
        else:
            contact_id = self.contact_id

        via = self.via.value

        site = self.site

        form = self.form

        page_url = self.page_url

        submitted_at = self.submitted_at.isoformat()

        consent = self.consent.value

        outcome = self.outcome.value

        fields = self.fields.to_dict()

        labels = self.labels

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "email": email,
                "contact_id": contact_id,
                "via": via,
                "site": site,
                "form": form,
                "page_url": page_url,
                "submitted_at": submitted_at,
                "consent": consent,
                "outcome": outcome,
                "fields": fields,
                "labels": labels,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.email_marketing_connector_lead_fields import EmailMarketingConnectorLeadFields  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        email = d.pop("email")

        def _parse_contact_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                contact_id_type_0 = UUID(data)

                return contact_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        contact_id = _parse_contact_id(d.pop("contact_id"))

        via = EmailMarketingConnectorLeadVia(d.pop("via"))

        site = d.pop("site")

        form = d.pop("form")

        page_url = d.pop("page_url")

        submitted_at = datetime.datetime.fromisoformat(d.pop("submitted_at"))

        consent = EmailMarketingConnectorLeadConsent(d.pop("consent"))

        outcome = EmailMarketingConnectorLeadOutcome(d.pop("outcome"))

        fields = EmailMarketingConnectorLeadFields.from_dict(d.pop("fields"))

        labels = cast(list[str], d.pop("labels"))

        email_marketing_connector_lead = cls(
            id=id,
            email=email,
            contact_id=contact_id,
            via=via,
            site=site,
            form=form,
            page_url=page_url,
            submitted_at=submitted_at,
            consent=consent,
            outcome=outcome,
            fields=fields,
            labels=labels,
        )

        email_marketing_connector_lead.additional_properties = d
        return email_marketing_connector_lead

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
