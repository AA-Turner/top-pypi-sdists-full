from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.get_client_portal_response_200_ads_approvals_item import GetClientPortalResponse200AdsApprovalsItem
    from ..models.get_client_portal_response_200_invoices_item import GetClientPortalResponse200InvoicesItem
    from ..models.get_client_portal_response_200_outstanding_by_currency import (
        GetClientPortalResponse200OutstandingByCurrency,
    )
    from ..models.get_client_portal_response_200_reports_item import GetClientPortalResponse200ReportsItem


T = TypeVar("T", bound="GetClientPortalResponse200")


@_attrs_define
class GetClientPortalResponse200:
    """
    Attributes:
        providers (list[str]):
        ads_approvals (list[GetClientPortalResponse200AdsApprovalsItem]): The caller's own orgs with ad changes waiting
            for approval. Open the existing approval page with `POST /v1/client-portal/ads-approval-link`.
        outstanding_by_currency (GetClientPortalResponse200OutstandingByCurrency):
        invoices (list[GetClientPortalResponse200InvoicesItem]):
        reports (list[GetClientPortalResponse200ReportsItem]):
    """

    providers: list[str]
    ads_approvals: list[GetClientPortalResponse200AdsApprovalsItem]
    outstanding_by_currency: GetClientPortalResponse200OutstandingByCurrency
    invoices: list[GetClientPortalResponse200InvoicesItem]
    reports: list[GetClientPortalResponse200ReportsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        providers = self.providers

        ads_approvals = []
        for ads_approvals_item_data in self.ads_approvals:
            ads_approvals_item = ads_approvals_item_data.to_dict()
            ads_approvals.append(ads_approvals_item)

        outstanding_by_currency = self.outstanding_by_currency.to_dict()

        invoices = []
        for invoices_item_data in self.invoices:
            invoices_item = invoices_item_data.to_dict()
            invoices.append(invoices_item)

        reports = []
        for reports_item_data in self.reports:
            reports_item = reports_item_data.to_dict()
            reports.append(reports_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "providers": providers,
                "ads_approvals": ads_approvals,
                "outstanding_by_currency": outstanding_by_currency,
                "invoices": invoices,
                "reports": reports,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.get_client_portal_response_200_ads_approvals_item import (
            GetClientPortalResponse200AdsApprovalsItem,  # noqa: PLC0415
        )
        from ..models.get_client_portal_response_200_invoices_item import GetClientPortalResponse200InvoicesItem  # noqa: PLC0415
        from ..models.get_client_portal_response_200_outstanding_by_currency import (
            GetClientPortalResponse200OutstandingByCurrency,  # noqa: PLC0415
        )
        from ..models.get_client_portal_response_200_reports_item import GetClientPortalResponse200ReportsItem  # noqa: PLC0415

        d = dict(src_dict)
        providers = cast(list[str], d.pop("providers"))

        ads_approvals = []
        _ads_approvals = d.pop("ads_approvals")
        for ads_approvals_item_data in _ads_approvals:
            ads_approvals_item = GetClientPortalResponse200AdsApprovalsItem.from_dict(ads_approvals_item_data)

            ads_approvals.append(ads_approvals_item)

        outstanding_by_currency = GetClientPortalResponse200OutstandingByCurrency.from_dict(
            d.pop("outstanding_by_currency")
        )

        invoices = []
        _invoices = d.pop("invoices")
        for invoices_item_data in _invoices:
            invoices_item = GetClientPortalResponse200InvoicesItem.from_dict(invoices_item_data)

            invoices.append(invoices_item)

        reports = []
        _reports = d.pop("reports")
        for reports_item_data in _reports:
            reports_item = GetClientPortalResponse200ReportsItem.from_dict(reports_item_data)

            reports.append(reports_item)

        get_client_portal_response_200 = cls(
            providers=providers,
            ads_approvals=ads_approvals,
            outstanding_by_currency=outstanding_by_currency,
            invoices=invoices,
            reports=reports,
        )

        get_client_portal_response_200.additional_properties = d
        return get_client_portal_response_200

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
