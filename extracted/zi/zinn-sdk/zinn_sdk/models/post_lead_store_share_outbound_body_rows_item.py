from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.post_lead_store_share_outbound_body_rows_item_steps_item import (
        PostLeadStoreShareOutboundBodyRowsItemStepsItem,
    )


T = TypeVar("T", bound="PostLeadStoreShareOutboundBodyRowsItem")


@_attrs_define
class PostLeadStoreShareOutboundBodyRowsItem:
    """
    Attributes:
        request_id (str): The caller's idempotency key (its own reference for the row).
        email (str):
        campaign (str): Must start with one of the project's pool prefixes (`zh_jobs`, `zh_launch_*`, `zh_market_`),
            e.g. `zh_jobs_a` or `zh_market_A_en`.
        first_name (str | Unset):
        company (str | Unset):
        country (str | Unset): ISO 3166-1 alpha-2. Optional: a blank country is judged per row by the address ccTLD (a
            `zh_launch_*` row outside the allowed list is refused `country_not_allowed`); a bad row never refuses the rest
            of the call.
        language (str | Unset): Optional ISO 639-1 language (a BCP 47 tag is cut to its primary subtag; nb/nn -> no).
            The mail is sent in it when the pool has approved copy in that language, else in the country's main approved
            language, else English; a `zh_launch` lead whose language has no copy and would get English stays queued
            (`held_no_language_copy`).
        copy_variant (str | Unset): Optional, `zh_launch` rows: "1".."4" picks the mail's wording. Missing, unknown or
            untranslated falls back to "1" in the lead's language.
        legal_form (str | Unset): Optional, `zh_launch` rows (ZH LAUNCHLEGAL1): the lead's legal form: `entity`,
            `individual` or blank. Stored for the record; never a refusal reason.
        owner_override (str | Unset): Optional, `zh_launch` GB seed CLAIM rows:
            `owner_override:gb_seed_claim_personal_2026-12-11T21:16Z` releases a UK personal address under the owner's
            21:16Z ruling. Any other non-blank value is not the override.
        address_source (str | Unset): Optional, `zh_launch` rows (ZH LAUNCHLEGAL1): where the address was found:
            `published_on_site`, `role_address`, `person_on_own_domain`, `free_mail` or `other`. In CA/AU/NZ (published-
            address law) any value other than the first two stops the send `address_not_published`.
        job_title (str | Unset):
        job_url (str | Unset): https only.
        job_ref (str | Unset):
        steps (list[PostLeadStoreShareOutboundBodyRowsItemStepsItem] | Unset): Required on every `zh_market_*` row: the
            caller's own rendered mail, sent VERBATIM (no merge, no spin, no V2 wrapper). Step 1 is day 0; each later step
            is a follow-up in the same thread on its `day` (days after step 1, strictly rising, at most 60) and is not sent
            after a reply, bounce or unsubscribe.
        unsubscribe_url (str | Unset): Required on every `zh_market_*` row: https one-click opt-out, sent as List-
            Unsubscribe (+ RFC 8058 List-Unsubscribe-Post).
    """

    request_id: str
    email: str
    campaign: str
    first_name: str | Unset = UNSET
    company: str | Unset = UNSET
    country: str | Unset = UNSET
    language: str | Unset = UNSET
    copy_variant: str | Unset = UNSET
    legal_form: str | Unset = UNSET
    owner_override: str | Unset = UNSET
    address_source: str | Unset = UNSET
    job_title: str | Unset = UNSET
    job_url: str | Unset = UNSET
    job_ref: str | Unset = UNSET
    steps: list[PostLeadStoreShareOutboundBodyRowsItemStepsItem] | Unset = UNSET
    unsubscribe_url: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        request_id = self.request_id

        email = self.email

        campaign = self.campaign

        first_name = self.first_name

        company = self.company

        country = self.country

        language = self.language

        copy_variant = self.copy_variant

        legal_form = self.legal_form

        owner_override = self.owner_override

        address_source = self.address_source

        job_title = self.job_title

        job_url = self.job_url

        job_ref = self.job_ref

        steps: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.steps, Unset):
            steps = []
            for steps_item_data in self.steps:
                steps_item = steps_item_data.to_dict()
                steps.append(steps_item)

        unsubscribe_url = self.unsubscribe_url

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
        if copy_variant is not UNSET:
            field_dict["copy_variant"] = copy_variant
        if legal_form is not UNSET:
            field_dict["legal_form"] = legal_form
        if owner_override is not UNSET:
            field_dict["owner_override"] = owner_override
        if address_source is not UNSET:
            field_dict["address_source"] = address_source
        if job_title is not UNSET:
            field_dict["job_title"] = job_title
        if job_url is not UNSET:
            field_dict["job_url"] = job_url
        if job_ref is not UNSET:
            field_dict["job_ref"] = job_ref
        if steps is not UNSET:
            field_dict["steps"] = steps
        if unsubscribe_url is not UNSET:
            field_dict["unsubscribe_url"] = unsubscribe_url

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.post_lead_store_share_outbound_body_rows_item_steps_item import (
            PostLeadStoreShareOutboundBodyRowsItemStepsItem,  # noqa: PLC0415
        )

        d = dict(src_dict)
        request_id = d.pop("request_id")

        email = d.pop("email")

        campaign = d.pop("campaign")

        first_name = d.pop("first_name", UNSET)

        company = d.pop("company", UNSET)

        country = d.pop("country", UNSET)

        language = d.pop("language", UNSET)

        copy_variant = d.pop("copy_variant", UNSET)

        legal_form = d.pop("legal_form", UNSET)

        owner_override = d.pop("owner_override", UNSET)

        address_source = d.pop("address_source", UNSET)

        job_title = d.pop("job_title", UNSET)

        job_url = d.pop("job_url", UNSET)

        job_ref = d.pop("job_ref", UNSET)

        _steps = d.pop("steps", UNSET)
        steps: list[PostLeadStoreShareOutboundBodyRowsItemStepsItem] | Unset = UNSET
        if _steps is not UNSET:
            steps = []
            for steps_item_data in _steps:
                steps_item = PostLeadStoreShareOutboundBodyRowsItemStepsItem.from_dict(steps_item_data)

                steps.append(steps_item)

        unsubscribe_url = d.pop("unsubscribe_url", UNSET)

        post_lead_store_share_outbound_body_rows_item = cls(
            request_id=request_id,
            email=email,
            campaign=campaign,
            first_name=first_name,
            company=company,
            country=country,
            language=language,
            copy_variant=copy_variant,
            legal_form=legal_form,
            owner_override=owner_override,
            address_source=address_source,
            job_title=job_title,
            job_url=job_url,
            job_ref=job_ref,
            steps=steps,
            unsubscribe_url=unsubscribe_url,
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
