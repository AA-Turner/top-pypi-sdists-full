from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.client_report_cadence import ClientReportCadence
from ..models.client_report_section_key import ClientReportSectionKey

T = TypeVar("T", bound="ClientReportClient")


@_attrs_define
class ClientReportClient:
    """
    Attributes:
        id (UUID):
        name (str):
        brand_id (None | UUID):
        logo_sha256 (str): The client's own mark (E5); empty when none.
        domains (list[str]):
        ads_accounts (list[UUID]): The connected ad accounts whose results the ads section shows.
        recipients (list[str]):
        locale (str):
        sections (list[ClientReportSectionKey]):
        contact_name (str):
        notes (str):
        cadence (ClientReportCadence):
        send_email (bool):
        narrative (bool): zs-541: reports open with a summary in plain words.
        active (bool):
        next_run_at (datetime.datetime | None):
        last_run_at (datetime.datetime | None):
        created_at (datetime.datetime):
    """

    id: UUID
    name: str
    brand_id: None | UUID
    logo_sha256: str
    domains: list[str]
    ads_accounts: list[UUID]
    recipients: list[str]
    locale: str
    sections: list[ClientReportSectionKey]
    contact_name: str
    notes: str
    cadence: ClientReportCadence
    send_email: bool
    narrative: bool
    active: bool
    next_run_at: datetime.datetime | None
    last_run_at: datetime.datetime | None
    created_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        name = self.name

        brand_id: None | str
        if isinstance(self.brand_id, UUID):
            brand_id = str(self.brand_id)
        else:
            brand_id = self.brand_id

        logo_sha256 = self.logo_sha256

        domains = self.domains

        ads_accounts = []
        for ads_accounts_item_data in self.ads_accounts:
            ads_accounts_item = str(ads_accounts_item_data)
            ads_accounts.append(ads_accounts_item)

        recipients = self.recipients

        locale = self.locale

        sections = []
        for sections_item_data in self.sections:
            sections_item = sections_item_data.value
            sections.append(sections_item)

        contact_name = self.contact_name

        notes = self.notes

        cadence = self.cadence.value

        send_email = self.send_email

        narrative = self.narrative

        active = self.active

        next_run_at: None | str
        if isinstance(self.next_run_at, datetime.datetime):
            next_run_at = self.next_run_at.isoformat()
        else:
            next_run_at = self.next_run_at

        last_run_at: None | str
        if isinstance(self.last_run_at, datetime.datetime):
            last_run_at = self.last_run_at.isoformat()
        else:
            last_run_at = self.last_run_at

        created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "brand_id": brand_id,
                "logo_sha256": logo_sha256,
                "domains": domains,
                "ads_accounts": ads_accounts,
                "recipients": recipients,
                "locale": locale,
                "sections": sections,
                "contact_name": contact_name,
                "notes": notes,
                "cadence": cadence,
                "send_email": send_email,
                "narrative": narrative,
                "active": active,
                "next_run_at": next_run_at,
                "last_run_at": last_run_at,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        name = d.pop("name")

        def _parse_brand_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                brand_id_type_0 = UUID(data)

                return brand_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        brand_id = _parse_brand_id(d.pop("brand_id"))

        logo_sha256 = d.pop("logo_sha256")

        domains = cast(list[str], d.pop("domains"))

        ads_accounts = []
        _ads_accounts = d.pop("ads_accounts")
        for ads_accounts_item_data in _ads_accounts:
            ads_accounts_item = UUID(ads_accounts_item_data)

            ads_accounts.append(ads_accounts_item)

        recipients = cast(list[str], d.pop("recipients"))

        locale = d.pop("locale")

        sections = []
        _sections = d.pop("sections")
        for sections_item_data in _sections:
            sections_item = ClientReportSectionKey(sections_item_data)

            sections.append(sections_item)

        contact_name = d.pop("contact_name")

        notes = d.pop("notes")

        cadence = ClientReportCadence(d.pop("cadence"))

        send_email = d.pop("send_email")

        narrative = d.pop("narrative")

        active = d.pop("active")

        def _parse_next_run_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                next_run_at_type_0 = datetime.datetime.fromisoformat(data)

                return next_run_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        next_run_at = _parse_next_run_at(d.pop("next_run_at"))

        def _parse_last_run_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_run_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_run_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_run_at = _parse_last_run_at(d.pop("last_run_at"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        client_report_client = cls(
            id=id,
            name=name,
            brand_id=brand_id,
            logo_sha256=logo_sha256,
            domains=domains,
            ads_accounts=ads_accounts,
            recipients=recipients,
            locale=locale,
            sections=sections,
            contact_name=contact_name,
            notes=notes,
            cadence=cadence,
            send_email=send_email,
            narrative=narrative,
            active=active,
            next_run_at=next_run_at,
            last_run_at=last_run_at,
            created_at=created_at,
        )

        client_report_client.additional_properties = d
        return client_report_client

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
