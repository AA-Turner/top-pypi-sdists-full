from __future__ import annotations

from collections.abc import Mapping
from io import BytesIO
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from .. import types
from ..models.quote_request_input_kind import QuoteRequestInputKind
from ..models.quote_request_input_topic import QuoteRequestInputTopic
from ..types import UNSET, File, FileTypes, Unset

T = TypeVar("T", bound="SubmitQuoteRequestFilesBody")


@_attrs_define
class SubmitQuoteRequestFilesBody:
    """
    Attributes:
        name (str):
        email (str):
        description (str): What they need doing — the thing we actually price. ⛔ Bounded here as well as in the engine:
            a `TextField` has no length, and an operator has to READ this.
        kind (QuoteRequestInputKind | Unset): Which public form this came from. Default: QuoteRequestInputKind.QUOTE.
        topic (QuoteRequestInputTopic | Unset): Required when `kind` is `contact`; ignored otherwise.
        project_type (str | Unset): The shape of the work, from `project_types`. Deliberately not the technology — a
            WordPress build and a bespoke application are quoted by different people on different lead times; "PHP" and
            "Python" are not, which is what `stack` is for.
        company (str | Unset):
        phone (str | Unset):
        country (str | Unset): ISO 3166-1 alpha-2.
        stack (str | Unset):
        budget_band (str | Unset): A RANGE, never a figure. Somebody who has not been quoted does not have a number, and
            storing one invents a precision they never gave — which an operator then anchors their quote to. `unsure` is a
            first-class answer.
        timeline (str | Unset):
        website_url (str | Unset): The site the job is about. ⛔ Optional and may be blank: a broken site is one of the
            commonest reasons to be here, and refusing the enquiry over a URL loses exactly the customer in most trouble.
        locale (str | Unset): The language the form was filled in. ⛔ The confirmation is sent in it — without this a
            platform sold in 58 languages answers every enquiry in English, and nothing looks broken. Default: 'en'.
        source_page (str | Unset): Which page the form was submitted from — how we learn what converts.
        turnstile_token (str | Unset): Cloudflare's token. ⛔ Not marked required: whether it is needed is the engine's
            answer (is a secret configured?), not the schema's — hard-coding `required` would make an unconfigured
            environment reject every submission over a field its form does not render.
        website_confirm (str | Unset): ⛔ Leave this empty. It is a honeypot, and it is documented rather than hidden
            because an SDK consumer that populated every string field would otherwise be refused with no way to find out
            why.
        attachments (list[File] | Unset): Up to five files, 25 MB across the whole request.
    """

    name: str
    email: str
    description: str
    kind: QuoteRequestInputKind | Unset = QuoteRequestInputKind.QUOTE
    topic: QuoteRequestInputTopic | Unset = UNSET
    project_type: str | Unset = UNSET
    company: str | Unset = UNSET
    phone: str | Unset = UNSET
    country: str | Unset = UNSET
    stack: str | Unset = UNSET
    budget_band: str | Unset = UNSET
    timeline: str | Unset = UNSET
    website_url: str | Unset = UNSET
    locale: str | Unset = "en"
    source_page: str | Unset = UNSET
    turnstile_token: str | Unset = UNSET
    website_confirm: str | Unset = UNSET
    attachments: list[File] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        email = self.email

        description = self.description

        kind: str | Unset = UNSET
        if not isinstance(self.kind, Unset):
            kind = self.kind.value

        topic: str | Unset = UNSET
        if not isinstance(self.topic, Unset):
            topic = self.topic.value

        project_type = self.project_type

        company = self.company

        phone = self.phone

        country = self.country

        stack = self.stack

        budget_band = self.budget_band

        timeline = self.timeline

        website_url = self.website_url

        locale = self.locale

        source_page = self.source_page

        turnstile_token = self.turnstile_token

        website_confirm = self.website_confirm

        attachments: list[FileTypes] | Unset = UNSET
        if not isinstance(self.attachments, Unset):
            attachments = []
            for attachments_item_data in self.attachments:
                attachments_item = attachments_item_data.to_tuple()

                attachments.append(attachments_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "email": email,
                "description": description,
            }
        )
        if kind is not UNSET:
            field_dict["kind"] = kind
        if topic is not UNSET:
            field_dict["topic"] = topic
        if project_type is not UNSET:
            field_dict["project_type"] = project_type
        if company is not UNSET:
            field_dict["company"] = company
        if phone is not UNSET:
            field_dict["phone"] = phone
        if country is not UNSET:
            field_dict["country"] = country
        if stack is not UNSET:
            field_dict["stack"] = stack
        if budget_band is not UNSET:
            field_dict["budget_band"] = budget_band
        if timeline is not UNSET:
            field_dict["timeline"] = timeline
        if website_url is not UNSET:
            field_dict["website_url"] = website_url
        if locale is not UNSET:
            field_dict["locale"] = locale
        if source_page is not UNSET:
            field_dict["source_page"] = source_page
        if turnstile_token is not UNSET:
            field_dict["turnstile_token"] = turnstile_token
        if website_confirm is not UNSET:
            field_dict["website_confirm"] = website_confirm
        if attachments is not UNSET:
            field_dict["attachments"] = attachments

        return field_dict

    def to_multipart(self) -> types.RequestFiles:
        files: types.RequestFiles = []

        files.append(("name", (None, str(self.name).encode(), "text/plain")))

        files.append(("email", (None, str(self.email).encode(), "text/plain")))

        files.append(("description", (None, str(self.description).encode(), "text/plain")))

        if not isinstance(self.kind, Unset):
            files.append(("kind", (None, str(self.kind.value).encode(), "text/plain")))

        if not isinstance(self.topic, Unset):
            files.append(("topic", (None, str(self.topic.value).encode(), "text/plain")))

        if not isinstance(self.project_type, Unset):
            files.append(("project_type", (None, str(self.project_type).encode(), "text/plain")))

        if not isinstance(self.company, Unset):
            files.append(("company", (None, str(self.company).encode(), "text/plain")))

        if not isinstance(self.phone, Unset):
            files.append(("phone", (None, str(self.phone).encode(), "text/plain")))

        if not isinstance(self.country, Unset):
            files.append(("country", (None, str(self.country).encode(), "text/plain")))

        if not isinstance(self.stack, Unset):
            files.append(("stack", (None, str(self.stack).encode(), "text/plain")))

        if not isinstance(self.budget_band, Unset):
            files.append(("budget_band", (None, str(self.budget_band).encode(), "text/plain")))

        if not isinstance(self.timeline, Unset):
            files.append(("timeline", (None, str(self.timeline).encode(), "text/plain")))

        if not isinstance(self.website_url, Unset):
            files.append(("website_url", (None, str(self.website_url).encode(), "text/plain")))

        if not isinstance(self.locale, Unset):
            files.append(("locale", (None, str(self.locale).encode(), "text/plain")))

        if not isinstance(self.source_page, Unset):
            files.append(("source_page", (None, str(self.source_page).encode(), "text/plain")))

        if not isinstance(self.turnstile_token, Unset):
            files.append(("turnstile_token", (None, str(self.turnstile_token).encode(), "text/plain")))

        if not isinstance(self.website_confirm, Unset):
            files.append(("website_confirm", (None, str(self.website_confirm).encode(), "text/plain")))

        if not isinstance(self.attachments, Unset):
            for attachments_item_element in self.attachments:
                files.append(("attachments", attachments_item_element.to_tuple()))

        for prop_name, prop in self.additional_properties.items():
            files.append((prop_name, (None, str(prop).encode(), "text/plain")))

        return files

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        email = d.pop("email")

        description = d.pop("description")

        _kind = d.pop("kind", UNSET)
        kind: QuoteRequestInputKind | Unset
        if isinstance(_kind, Unset):
            kind = UNSET
        else:
            kind = QuoteRequestInputKind(_kind)

        _topic = d.pop("topic", UNSET)
        topic: QuoteRequestInputTopic | Unset
        if isinstance(_topic, Unset):
            topic = UNSET
        else:
            topic = QuoteRequestInputTopic(_topic)

        project_type = d.pop("project_type", UNSET)

        company = d.pop("company", UNSET)

        phone = d.pop("phone", UNSET)

        country = d.pop("country", UNSET)

        stack = d.pop("stack", UNSET)

        budget_band = d.pop("budget_band", UNSET)

        timeline = d.pop("timeline", UNSET)

        website_url = d.pop("website_url", UNSET)

        locale = d.pop("locale", UNSET)

        source_page = d.pop("source_page", UNSET)

        turnstile_token = d.pop("turnstile_token", UNSET)

        website_confirm = d.pop("website_confirm", UNSET)

        _attachments = d.pop("attachments", UNSET)
        attachments: list[File] | Unset = UNSET
        if _attachments is not UNSET:
            attachments = []
            for attachments_item_data in _attachments:
                attachments_item = File(payload=BytesIO(attachments_item_data))

                attachments.append(attachments_item)

        submit_quote_request_files_body = cls(
            name=name,
            email=email,
            description=description,
            kind=kind,
            topic=topic,
            project_type=project_type,
            company=company,
            phone=phone,
            country=country,
            stack=stack,
            budget_band=budget_band,
            timeline=timeline,
            website_url=website_url,
            locale=locale,
            source_page=source_page,
            turnstile_token=turnstile_token,
            website_confirm=website_confirm,
            attachments=attachments,
        )

        submit_quote_request_files_body.additional_properties = d
        return submit_quote_request_files_body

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
