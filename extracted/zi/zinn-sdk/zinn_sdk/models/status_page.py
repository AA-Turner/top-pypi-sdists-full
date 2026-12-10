from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.status_page_hostname_status import StatusPageHostnameStatus
from ..models.status_page_theme import StatusPageTheme
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.brand_hostname_claim import BrandHostnameClaim
    from ..models.status_page_colours import StatusPageColours
    from ..models.status_page_hostname_records_item import StatusPageHostnameRecordsItem


T = TypeVar("T", bound="StatusPage")


@_attrs_define
class StatusPage:
    """
    Attributes:
        id (UUID):
        org_id (UUID):
        slug (str):
        title (str):
        monitor_ids (list[str]):
        colours (StatusPageColours): Hex colours (#rrggbb). Text and background pairs need 4.5:1 contrast; brand needs
            3:1 on the background.
        theme (StatusPageTheme):
        timezone (str):
        default_locale (str):
        published (bool):
        hostname (str): The own address
        hostname_status (StatusPageHostnameStatus):
        fallback_url (str):
        public_url (str): The own address once active
        intro (str | Unset):
        show_response_times (bool | Unset):
        logo (str | Unset): The stored logo's path (empty when none).
        favicon (str | Unset): The stored favicon's path (empty when none).
        paid_features (bool | Unset): Whether the organisation holds paid Uptime (own address, incident posts and
            subscribers). The basic page is free.
        hostname_records (list[StatusPageHostnameRecordsItem] | Unset):
        hostname_claim (BrandHostnameClaim | None | Unset): An own address asked for and not yet proven (STATUSHOST),
            with the TXT record that proves it; `null` when there is none.
        updated_at (datetime.datetime | None | Unset):
    """

    id: UUID
    org_id: UUID
    slug: str
    title: str
    monitor_ids: list[str]
    colours: StatusPageColours
    theme: StatusPageTheme
    timezone: str
    default_locale: str
    published: bool
    hostname: str
    hostname_status: StatusPageHostnameStatus
    fallback_url: str
    public_url: str
    intro: str | Unset = UNSET
    show_response_times: bool | Unset = UNSET
    logo: str | Unset = UNSET
    favicon: str | Unset = UNSET
    paid_features: bool | Unset = UNSET
    hostname_records: list[StatusPageHostnameRecordsItem] | Unset = UNSET
    hostname_claim: BrandHostnameClaim | None | Unset = UNSET
    updated_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.brand_hostname_claim import BrandHostnameClaim  # noqa: PLC0415

        id = str(self.id)

        org_id = str(self.org_id)

        slug = self.slug

        title = self.title

        monitor_ids = self.monitor_ids

        colours = self.colours.to_dict()

        theme = self.theme.value

        timezone = self.timezone

        default_locale = self.default_locale

        published = self.published

        hostname = self.hostname

        hostname_status = self.hostname_status.value

        fallback_url = self.fallback_url

        public_url = self.public_url

        intro = self.intro

        show_response_times = self.show_response_times

        logo = self.logo

        favicon = self.favicon

        paid_features = self.paid_features

        hostname_records: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.hostname_records, Unset):
            hostname_records = []
            for hostname_records_item_data in self.hostname_records:
                hostname_records_item = hostname_records_item_data.to_dict()
                hostname_records.append(hostname_records_item)

        hostname_claim: dict[str, Any] | None | Unset
        if isinstance(self.hostname_claim, Unset):
            hostname_claim = UNSET
        elif isinstance(self.hostname_claim, BrandHostnameClaim):
            hostname_claim = self.hostname_claim.to_dict()
        else:
            hostname_claim = self.hostname_claim

        updated_at: None | str | Unset
        if isinstance(self.updated_at, Unset):
            updated_at = UNSET
        elif isinstance(self.updated_at, datetime.datetime):
            updated_at = self.updated_at.isoformat()
        else:
            updated_at = self.updated_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "slug": slug,
                "title": title,
                "monitor_ids": monitor_ids,
                "colours": colours,
                "theme": theme,
                "timezone": timezone,
                "default_locale": default_locale,
                "published": published,
                "hostname": hostname,
                "hostname_status": hostname_status,
                "fallback_url": fallback_url,
                "public_url": public_url,
            }
        )
        if intro is not UNSET:
            field_dict["intro"] = intro
        if show_response_times is not UNSET:
            field_dict["show_response_times"] = show_response_times
        if logo is not UNSET:
            field_dict["logo"] = logo
        if favicon is not UNSET:
            field_dict["favicon"] = favicon
        if paid_features is not UNSET:
            field_dict["paid_features"] = paid_features
        if hostname_records is not UNSET:
            field_dict["hostname_records"] = hostname_records
        if hostname_claim is not UNSET:
            field_dict["hostname_claim"] = hostname_claim
        if updated_at is not UNSET:
            field_dict["updated_at"] = updated_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.brand_hostname_claim import BrandHostnameClaim  # noqa: PLC0415
        from ..models.status_page_colours import StatusPageColours  # noqa: PLC0415
        from ..models.status_page_hostname_records_item import StatusPageHostnameRecordsItem  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        slug = d.pop("slug")

        title = d.pop("title")

        monitor_ids = cast(list[str], d.pop("monitor_ids"))

        colours = StatusPageColours.from_dict(d.pop("colours"))

        theme = StatusPageTheme(d.pop("theme"))

        timezone = d.pop("timezone")

        default_locale = d.pop("default_locale")

        published = d.pop("published")

        hostname = d.pop("hostname")

        hostname_status = StatusPageHostnameStatus(d.pop("hostname_status"))

        fallback_url = d.pop("fallback_url")

        public_url = d.pop("public_url")

        intro = d.pop("intro", UNSET)

        show_response_times = d.pop("show_response_times", UNSET)

        logo = d.pop("logo", UNSET)

        favicon = d.pop("favicon", UNSET)

        paid_features = d.pop("paid_features", UNSET)

        _hostname_records = d.pop("hostname_records", UNSET)
        hostname_records: list[StatusPageHostnameRecordsItem] | Unset = UNSET
        if _hostname_records is not UNSET:
            hostname_records = []
            for hostname_records_item_data in _hostname_records:
                hostname_records_item = StatusPageHostnameRecordsItem.from_dict(hostname_records_item_data)

                hostname_records.append(hostname_records_item)

        def _parse_hostname_claim(data: object) -> BrandHostnameClaim | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                hostname_claim_type_0 = BrandHostnameClaim.from_dict(data)

                return hostname_claim_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(BrandHostnameClaim | None | Unset, data)

        hostname_claim = _parse_hostname_claim(d.pop("hostname_claim", UNSET))

        def _parse_updated_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                updated_at_type_0 = datetime.datetime.fromisoformat(data)

                return updated_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        updated_at = _parse_updated_at(d.pop("updated_at", UNSET))

        status_page = cls(
            id=id,
            org_id=org_id,
            slug=slug,
            title=title,
            monitor_ids=monitor_ids,
            colours=colours,
            theme=theme,
            timezone=timezone,
            default_locale=default_locale,
            published=published,
            hostname=hostname,
            hostname_status=hostname_status,
            fallback_url=fallback_url,
            public_url=public_url,
            intro=intro,
            show_response_times=show_response_times,
            logo=logo,
            favicon=favicon,
            paid_features=paid_features,
            hostname_records=hostname_records,
            hostname_claim=hostname_claim,
            updated_at=updated_at,
        )

        status_page.additional_properties = d
        return status_page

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
