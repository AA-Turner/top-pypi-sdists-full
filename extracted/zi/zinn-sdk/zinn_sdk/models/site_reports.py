from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.client_report_section_key import ClientReportSectionKey

if TYPE_CHECKING:
    from ..models.client_portal_link import ClientPortalLink
    from ..models.client_report import ClientReport
    from ..models.client_report_allowance import ClientReportAllowance
    from ..models.client_report_brand import ClientReportBrand
    from ..models.client_report_client import ClientReportClient
    from ..models.client_report_sink import ClientReportSink


T = TypeVar("T", bound="SiteReports")


@_attrs_define
class SiteReports:
    """Zinn® SEO stage P12 — everything the connected site's Reports screen shows, for THIS site's client only.

    Attributes:
        site (str): The site's bare host — the only domain its report names.
        client (ClientReportClient | None):
        brand (ClientReportBrand | None):
        allowance (ClientReportAllowance):
        sections (list[ClientReportSectionKey]):
        sections_with_data (list[ClientReportSectionKey]):
        reports (list[ClientReport]):
        sinks (list[ClientReportSink]):
        portal_links (list[ClientPortalLink]):
        app_reports_url (str): The app's Reports screen (every client).
        app_agency_url (str): zs-422: the agency overview of every connected site in the app.
    """

    site: str
    client: ClientReportClient | None
    brand: ClientReportBrand | None
    allowance: ClientReportAllowance
    sections: list[ClientReportSectionKey]
    sections_with_data: list[ClientReportSectionKey]
    reports: list[ClientReport]
    sinks: list[ClientReportSink]
    portal_links: list[ClientPortalLink]
    app_reports_url: str
    app_agency_url: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.client_report_brand import ClientReportBrand  # noqa: PLC0415
        from ..models.client_report_client import ClientReportClient  # noqa: PLC0415

        site = self.site

        client: dict[str, Any] | None
        if isinstance(self.client, ClientReportClient):
            client = self.client.to_dict()
        else:
            client = self.client

        brand: dict[str, Any] | None
        if isinstance(self.brand, ClientReportBrand):
            brand = self.brand.to_dict()
        else:
            brand = self.brand

        allowance = self.allowance.to_dict()

        sections = []
        for sections_item_data in self.sections:
            sections_item = sections_item_data.value
            sections.append(sections_item)

        sections_with_data = []
        for sections_with_data_item_data in self.sections_with_data:
            sections_with_data_item = sections_with_data_item_data.value
            sections_with_data.append(sections_with_data_item)

        reports = []
        for reports_item_data in self.reports:
            reports_item = reports_item_data.to_dict()
            reports.append(reports_item)

        sinks = []
        for sinks_item_data in self.sinks:
            sinks_item = sinks_item_data.to_dict()
            sinks.append(sinks_item)

        portal_links = []
        for portal_links_item_data in self.portal_links:
            portal_links_item = portal_links_item_data.to_dict()
            portal_links.append(portal_links_item)

        app_reports_url = self.app_reports_url

        app_agency_url = self.app_agency_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site": site,
                "client": client,
                "brand": brand,
                "allowance": allowance,
                "sections": sections,
                "sections_with_data": sections_with_data,
                "reports": reports,
                "sinks": sinks,
                "portal_links": portal_links,
                "app_reports_url": app_reports_url,
                "app_agency_url": app_agency_url,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.client_portal_link import ClientPortalLink  # noqa: PLC0415
        from ..models.client_report import ClientReport  # noqa: PLC0415
        from ..models.client_report_allowance import ClientReportAllowance  # noqa: PLC0415
        from ..models.client_report_brand import ClientReportBrand  # noqa: PLC0415
        from ..models.client_report_client import ClientReportClient  # noqa: PLC0415
        from ..models.client_report_sink import ClientReportSink  # noqa: PLC0415

        d = dict(src_dict)
        site = d.pop("site")

        def _parse_client(data: object) -> ClientReportClient | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                client_type_0 = ClientReportClient.from_dict(data)

                return client_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ClientReportClient | None, data)

        client = _parse_client(d.pop("client"))

        def _parse_brand(data: object) -> ClientReportBrand | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                brand_type_0 = ClientReportBrand.from_dict(data)

                return brand_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ClientReportBrand | None, data)

        brand = _parse_brand(d.pop("brand"))

        allowance = ClientReportAllowance.from_dict(d.pop("allowance"))

        sections = []
        _sections = d.pop("sections")
        for sections_item_data in _sections:
            sections_item = ClientReportSectionKey(sections_item_data)

            sections.append(sections_item)

        sections_with_data = []
        _sections_with_data = d.pop("sections_with_data")
        for sections_with_data_item_data in _sections_with_data:
            sections_with_data_item = ClientReportSectionKey(sections_with_data_item_data)

            sections_with_data.append(sections_with_data_item)

        reports = []
        _reports = d.pop("reports")
        for reports_item_data in _reports:
            reports_item = ClientReport.from_dict(reports_item_data)

            reports.append(reports_item)

        sinks = []
        _sinks = d.pop("sinks")
        for sinks_item_data in _sinks:
            sinks_item = ClientReportSink.from_dict(sinks_item_data)

            sinks.append(sinks_item)

        portal_links = []
        _portal_links = d.pop("portal_links")
        for portal_links_item_data in _portal_links:
            portal_links_item = ClientPortalLink.from_dict(portal_links_item_data)

            portal_links.append(portal_links_item)

        app_reports_url = d.pop("app_reports_url")

        app_agency_url = d.pop("app_agency_url")

        site_reports = cls(
            site=site,
            client=client,
            brand=brand,
            allowance=allowance,
            sections=sections,
            sections_with_data=sections_with_data,
            reports=reports,
            sinks=sinks,
            portal_links=portal_links,
            app_reports_url=app_reports_url,
            app_agency_url=app_agency_url,
        )

        site_reports.additional_properties = d
        return site_reports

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
