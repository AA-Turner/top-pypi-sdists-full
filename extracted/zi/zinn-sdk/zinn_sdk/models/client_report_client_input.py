from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.client_report_cadence import ClientReportCadence
from ..models.client_report_section_key import ClientReportSectionKey
from ..types import UNSET, Unset

T = TypeVar("T", bound="ClientReportClientInput")


@_attrs_define
class ClientReportClientInput:
    """
    Attributes:
        name (str | Unset):
        brand_id (None | Unset | UUID):
        domains (list[str] | Unset):
        ads_accounts (list[UUID] | Unset): Connected ad accounts (this organisation's own, not disconnected) the ads
            section reports on.
        recipients (list[str] | Unset):
        locale (str | Unset): The client's language — any enabled language code.
        sections (list[ClientReportSectionKey] | Unset):
        contact_name (str | Unset):
        notes (str | Unset): Your own notes; never printed.
        cadence (ClientReportCadence | Unset):
        send_email (bool | Unset):
        narrative (bool | Unset): zs-541: open each report with a few paragraphs in plain words, written by AI in the
            client's language from the report's own figures. Paid from Zinn® credits through the connected Zinn® SEO site
            the report covers (the plugin-AI meter); a report covering no connected site is made without it.
        active (bool | Unset):
    """

    name: str | Unset = UNSET
    brand_id: None | Unset | UUID = UNSET
    domains: list[str] | Unset = UNSET
    ads_accounts: list[UUID] | Unset = UNSET
    recipients: list[str] | Unset = UNSET
    locale: str | Unset = UNSET
    sections: list[ClientReportSectionKey] | Unset = UNSET
    contact_name: str | Unset = UNSET
    notes: str | Unset = UNSET
    cadence: ClientReportCadence | Unset = UNSET
    send_email: bool | Unset = UNSET
    narrative: bool | Unset = UNSET
    active: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        brand_id: None | str | Unset
        if isinstance(self.brand_id, Unset):
            brand_id = UNSET
        elif isinstance(self.brand_id, UUID):
            brand_id = str(self.brand_id)
        else:
            brand_id = self.brand_id

        domains: list[str] | Unset = UNSET
        if not isinstance(self.domains, Unset):
            domains = self.domains

        ads_accounts: list[str] | Unset = UNSET
        if not isinstance(self.ads_accounts, Unset):
            ads_accounts = []
            for ads_accounts_item_data in self.ads_accounts:
                ads_accounts_item = str(ads_accounts_item_data)
                ads_accounts.append(ads_accounts_item)

        recipients: list[str] | Unset = UNSET
        if not isinstance(self.recipients, Unset):
            recipients = self.recipients

        locale = self.locale

        sections: list[str] | Unset = UNSET
        if not isinstance(self.sections, Unset):
            sections = []
            for sections_item_data in self.sections:
                sections_item = sections_item_data.value
                sections.append(sections_item)

        contact_name = self.contact_name

        notes = self.notes

        cadence: str | Unset = UNSET
        if not isinstance(self.cadence, Unset):
            cadence = self.cadence.value

        send_email = self.send_email

        narrative = self.narrative

        active = self.active

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if name is not UNSET:
            field_dict["name"] = name
        if brand_id is not UNSET:
            field_dict["brand_id"] = brand_id
        if domains is not UNSET:
            field_dict["domains"] = domains
        if ads_accounts is not UNSET:
            field_dict["ads_accounts"] = ads_accounts
        if recipients is not UNSET:
            field_dict["recipients"] = recipients
        if locale is not UNSET:
            field_dict["locale"] = locale
        if sections is not UNSET:
            field_dict["sections"] = sections
        if contact_name is not UNSET:
            field_dict["contact_name"] = contact_name
        if notes is not UNSET:
            field_dict["notes"] = notes
        if cadence is not UNSET:
            field_dict["cadence"] = cadence
        if send_email is not UNSET:
            field_dict["send_email"] = send_email
        if narrative is not UNSET:
            field_dict["narrative"] = narrative
        if active is not UNSET:
            field_dict["active"] = active

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name", UNSET)

        def _parse_brand_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                brand_id_type_0 = UUID(data)

                return brand_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        brand_id = _parse_brand_id(d.pop("brand_id", UNSET))

        domains = cast(list[str], d.pop("domains", UNSET))

        _ads_accounts = d.pop("ads_accounts", UNSET)
        ads_accounts: list[UUID] | Unset = UNSET
        if _ads_accounts is not UNSET:
            ads_accounts = []
            for ads_accounts_item_data in _ads_accounts:
                ads_accounts_item = UUID(ads_accounts_item_data)

                ads_accounts.append(ads_accounts_item)

        recipients = cast(list[str], d.pop("recipients", UNSET))

        locale = d.pop("locale", UNSET)

        _sections = d.pop("sections", UNSET)
        sections: list[ClientReportSectionKey] | Unset = UNSET
        if _sections is not UNSET:
            sections = []
            for sections_item_data in _sections:
                sections_item = ClientReportSectionKey(sections_item_data)

                sections.append(sections_item)

        contact_name = d.pop("contact_name", UNSET)

        notes = d.pop("notes", UNSET)

        _cadence = d.pop("cadence", UNSET)
        cadence: ClientReportCadence | Unset
        if isinstance(_cadence, Unset):
            cadence = UNSET
        else:
            cadence = ClientReportCadence(_cadence)

        send_email = d.pop("send_email", UNSET)

        narrative = d.pop("narrative", UNSET)

        active = d.pop("active", UNSET)

        client_report_client_input = cls(
            name=name,
            brand_id=brand_id,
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
        )

        client_report_client_input.additional_properties = d
        return client_report_client_input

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
