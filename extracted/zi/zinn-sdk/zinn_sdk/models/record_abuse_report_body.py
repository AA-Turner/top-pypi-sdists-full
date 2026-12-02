from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.abuse_category import AbuseCategory
from ..types import UNSET, Unset

T = TypeVar("T", bound="RecordAbuseReportBody")


@_attrs_define
class RecordAbuseReportBody:
    """
    Attributes:
        provider (str): Who reported it, e.g. `cloudflare`, `bunny_dns`, `twentyi`.
        category (AbuseCategory): What the provider says the site did. Deliberately coarse — a provider's own taxonomy
            is theirs and changes without notice, so adapters normalise into these and keep the vendor's raw label alongside
            in `reporter_category`.
        site (None | Unset | UUID): The reported site. Any tenant's — this is a staff surface. Name exactly one of
            `site` and `compute_server`.
        compute_server (None | Unset | UUID): The reported server on our cloud (W43-50).
        received_at (datetime.datetime | Unset): When the provider sent it. Defaults to now.
        provider_ref (str | Unset): The provider's own reference. Optional, but it is what makes a re-delivery collapse
            onto one row instead of growing the queue.
        reporter_category (str | Unset): The provider's raw label, kept beside our coarse `category`.
        target_url (str | Unset):
        reporter_body (str | Unset): The complainant's raw text. Staff-only — never forwarded to the customer, and
            absent from the queue list payload.
        respond_by (datetime.datetime | None | Unset): The provider's deadline, if it set one.
    """

    provider: str
    category: AbuseCategory
    site: None | Unset | UUID = UNSET
    compute_server: None | Unset | UUID = UNSET
    received_at: datetime.datetime | Unset = UNSET
    provider_ref: str | Unset = UNSET
    reporter_category: str | Unset = UNSET
    target_url: str | Unset = UNSET
    reporter_body: str | Unset = UNSET
    respond_by: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        provider = self.provider

        category = self.category.value

        site: None | str | Unset
        if isinstance(self.site, Unset):
            site = UNSET
        elif isinstance(self.site, UUID):
            site = str(self.site)
        else:
            site = self.site

        compute_server: None | str | Unset
        if isinstance(self.compute_server, Unset):
            compute_server = UNSET
        elif isinstance(self.compute_server, UUID):
            compute_server = str(self.compute_server)
        else:
            compute_server = self.compute_server

        received_at: str | Unset = UNSET
        if not isinstance(self.received_at, Unset):
            received_at = self.received_at.isoformat()

        provider_ref = self.provider_ref

        reporter_category = self.reporter_category

        target_url = self.target_url

        reporter_body = self.reporter_body

        respond_by: None | str | Unset
        if isinstance(self.respond_by, Unset):
            respond_by = UNSET
        elif isinstance(self.respond_by, datetime.datetime):
            respond_by = self.respond_by.isoformat()
        else:
            respond_by = self.respond_by

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "provider": provider,
                "category": category,
            }
        )
        if site is not UNSET:
            field_dict["site"] = site
        if compute_server is not UNSET:
            field_dict["compute_server"] = compute_server
        if received_at is not UNSET:
            field_dict["received_at"] = received_at
        if provider_ref is not UNSET:
            field_dict["provider_ref"] = provider_ref
        if reporter_category is not UNSET:
            field_dict["reporter_category"] = reporter_category
        if target_url is not UNSET:
            field_dict["target_url"] = target_url
        if reporter_body is not UNSET:
            field_dict["reporter_body"] = reporter_body
        if respond_by is not UNSET:
            field_dict["respond_by"] = respond_by

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        provider = d.pop("provider")

        category = AbuseCategory(d.pop("category"))

        def _parse_site(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                site_type_0 = UUID(data)

                return site_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        site = _parse_site(d.pop("site", UNSET))

        def _parse_compute_server(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                compute_server_type_0 = UUID(data)

                return compute_server_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        compute_server = _parse_compute_server(d.pop("compute_server", UNSET))

        _received_at = d.pop("received_at", UNSET)
        received_at: datetime.datetime | Unset
        if isinstance(_received_at, Unset):
            received_at = UNSET
        else:
            received_at = datetime.datetime.fromisoformat(_received_at)

        provider_ref = d.pop("provider_ref", UNSET)

        reporter_category = d.pop("reporter_category", UNSET)

        target_url = d.pop("target_url", UNSET)

        reporter_body = d.pop("reporter_body", UNSET)

        def _parse_respond_by(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                respond_by_type_0 = datetime.datetime.fromisoformat(data)

                return respond_by_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        respond_by = _parse_respond_by(d.pop("respond_by", UNSET))

        record_abuse_report_body = cls(
            provider=provider,
            category=category,
            site=site,
            compute_server=compute_server,
            received_at=received_at,
            provider_ref=provider_ref,
            reporter_category=reporter_category,
            target_url=target_url,
            reporter_body=reporter_body,
            respond_by=respond_by,
        )

        record_abuse_report_body.additional_properties = d
        return record_abuse_report_body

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
