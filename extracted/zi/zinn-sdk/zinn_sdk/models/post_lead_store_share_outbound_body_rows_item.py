from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="PostLeadStoreShareOutboundBodyRowsItem")


@_attrs_define
class PostLeadStoreShareOutboundBodyRowsItem:
    """
    Attributes:
        request_id (str): The caller's idempotency key (its own reference for the row).
        email (str):
        campaign (str): Must start with the project's pool prefix (`zh_jobs`), e.g. `zh_jobs_a`.
        first_name (str | Unset):
        company (str | Unset):
        country (str | Unset): ISO 3166-1 alpha-2. Required on every `zh_launch_*` row (400 `COUNTRY_REQUIRED`
            otherwise).
        language (str | Unset): Optional ISO 639-1 language (a BCP 47 tag is cut to its primary subtag; nb/nn -> no).
            The mail is sent in it when the pool has approved copy in that language, else in the country's main approved
            language, else English.
        job_title (str | Unset):
        job_url (str | Unset): https only.
        job_ref (str | Unset):
    """

    request_id: str
    email: str
    campaign: str
    first_name: str | Unset = UNSET
    company: str | Unset = UNSET
    country: str | Unset = UNSET
    language: str | Unset = UNSET
    job_title: str | Unset = UNSET
    job_url: str | Unset = UNSET
    job_ref: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        request_id = self.request_id

        email = self.email

        campaign = self.campaign

        first_name = self.first_name

        company = self.company

        country = self.country

        language = self.language

        job_title = self.job_title

        job_url = self.job_url

        job_ref = self.job_ref

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "request_id": request_id,
                "email": email,
                "campaign": campaign,
            }
        )
        if first_name is not UNSET:
            field_dict["first_name"] = first_name
        if company is not UNSET:
            field_dict["company"] = company
        if country is not UNSET:
            field_dict["country"] = country
        if language is not UNSET:
            field_dict["language"] = language
        if job_title is not UNSET:
            field_dict["job_title"] = job_title
        if job_url is not UNSET:
            field_dict["job_url"] = job_url
        if job_ref is not UNSET:
            field_dict["job_ref"] = job_ref

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        request_id = d.pop("request_id")

        email = d.pop("email")

        campaign = d.pop("campaign")

        first_name = d.pop("first_name", UNSET)

        company = d.pop("company", UNSET)

        country = d.pop("country", UNSET)

        language = d.pop("language", UNSET)

        job_title = d.pop("job_title", UNSET)

        job_url = d.pop("job_url", UNSET)

        job_ref = d.pop("job_ref", UNSET)

        post_lead_store_share_outbound_body_rows_item = cls(
            request_id=request_id,
            email=email,
            campaign=campaign,
            first_name=first_name,
            company=company,
            country=country,
            language=language,
            job_title=job_title,
            job_url=job_url,
            job_ref=job_ref,
        )

        post_lead_store_share_outbound_body_rows_item.additional_properties = d
        return post_lead_store_share_outbound_body_rows_item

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
