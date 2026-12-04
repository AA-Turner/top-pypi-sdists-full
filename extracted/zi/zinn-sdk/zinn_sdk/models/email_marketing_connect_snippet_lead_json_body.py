from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.email_marketing_connect_snippet_lead_json_body_fields import (
        EmailMarketingConnectSnippetLeadJsonBodyFields,
    )


T = TypeVar("T", bound="EmailMarketingConnectSnippetLeadJsonBody")


@_attrs_define
class EmailMarketingConnectSnippetLeadJsonBody:
    """
    Attributes:
        email (str):
        idempotency_key (str | Unset): Required unless the Idempotency-Key header is sent. The same key twice writes one
            lead.
        consent (bool | str | Unset): The person ticked a marketing-consent box (true, or yes/1/on).
        consent_text (str | Unset):
        form (str | Unset): The form's name or id on the site.
        page_url (str | Unset):
        submitted_at (datetime.datetime | Unset):
        first_name (str | Unset):
        last_name (str | Unset):
        name (str | Unset):
        labels (list[str] | Unset): e.g. `Moodle: Algebra 1`; merged into the contact's labels.
        fields (EmailMarketingConnectSnippetLeadJsonBodyFields | Unset): Other form fields (at most 25 kept; password
            and card fields are dropped).
    """

    email: str
    idempotency_key: str | Unset = UNSET
    consent: bool | str | Unset = UNSET
    consent_text: str | Unset = UNSET
    form: str | Unset = UNSET
    page_url: str | Unset = UNSET
    submitted_at: datetime.datetime | Unset = UNSET
    first_name: str | Unset = UNSET
    last_name: str | Unset = UNSET
    name: str | Unset = UNSET
    labels: list[str] | Unset = UNSET
    fields: EmailMarketingConnectSnippetLeadJsonBodyFields | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        email = self.email

        idempotency_key = self.idempotency_key

        consent: bool | str | Unset
        if isinstance(self.consent, Unset):
            consent = UNSET
        else:
            consent = self.consent

        consent_text = self.consent_text

        form = self.form

        page_url = self.page_url

        submitted_at: str | Unset = UNSET
        if not isinstance(self.submitted_at, Unset):
            submitted_at = self.submitted_at.isoformat()

        first_name = self.first_name

        last_name = self.last_name

        name = self.name

        labels: list[str] | Unset = UNSET
        if not isinstance(self.labels, Unset):
            labels = self.labels

        fields: dict[str, Any] | Unset = UNSET
        if not isinstance(self.fields, Unset):
            fields = self.fields.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "email": email,
            }
        )
        if idempotency_key is not UNSET:
            field_dict["idempotency_key"] = idempotency_key
        if consent is not UNSET:
            field_dict["consent"] = consent
        if consent_text is not UNSET:
            field_dict["consent_text"] = consent_text
        if form is not UNSET:
            field_dict["form"] = form
        if page_url is not UNSET:
            field_dict["page_url"] = page_url
        if submitted_at is not UNSET:
            field_dict["submitted_at"] = submitted_at
        if first_name is not UNSET:
            field_dict["first_name"] = first_name
        if last_name is not UNSET:
            field_dict["last_name"] = last_name
        if name is not UNSET:
            field_dict["name"] = name
        if labels is not UNSET:
            field_dict["labels"] = labels
        if fields is not UNSET:
            field_dict["fields"] = fields

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.email_marketing_connect_snippet_lead_json_body_fields import (
            EmailMarketingConnectSnippetLeadJsonBodyFields,  # noqa: PLC0415
        )

        d = dict(src_dict)
        email = d.pop("email")

        idempotency_key = d.pop("idempotency_key", UNSET)

        def _parse_consent(data: object) -> bool | str | Unset:
            if isinstance(data, Unset):
                return data
            return cast(bool | str | Unset, data)

        consent = _parse_consent(d.pop("consent", UNSET))

        consent_text = d.pop("consent_text", UNSET)

        form = d.pop("form", UNSET)

        page_url = d.pop("page_url", UNSET)

        _submitted_at = d.pop("submitted_at", UNSET)
        submitted_at: datetime.datetime | Unset
        if isinstance(_submitted_at, Unset):
            submitted_at = UNSET
        else:
            submitted_at = datetime.datetime.fromisoformat(_submitted_at)

        first_name = d.pop("first_name", UNSET)

        last_name = d.pop("last_name", UNSET)

        name = d.pop("name", UNSET)

        labels = cast(list[str], d.pop("labels", UNSET))

        _fields = d.pop("fields", UNSET)
        fields: EmailMarketingConnectSnippetLeadJsonBodyFields | Unset
        if isinstance(_fields, Unset):
            fields = UNSET
        else:
            fields = EmailMarketingConnectSnippetLeadJsonBodyFields.from_dict(_fields)

        email_marketing_connect_snippet_lead_json_body = cls(
            email=email,
            idempotency_key=idempotency_key,
            consent=consent,
            consent_text=consent_text,
            form=form,
            page_url=page_url,
            submitted_at=submitted_at,
            first_name=first_name,
            last_name=last_name,
            name=name,
            labels=labels,
            fields=fields,
        )

        email_marketing_connect_snippet_lead_json_body.additional_properties = d
        return email_marketing_connect_snippet_lead_json_body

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
