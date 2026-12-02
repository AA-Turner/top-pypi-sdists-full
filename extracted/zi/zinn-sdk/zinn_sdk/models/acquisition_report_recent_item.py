from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.acquisition_report_recent_item_kind import AcquisitionReportRecentItemKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="AcquisitionReportRecentItem")


@_attrs_define
class AcquisitionReportRecentItem:
    """
    Attributes:
        id (UUID):
        org_id (UUID):
        kind (AcquisitionReportRecentItemKind):
        occurred_at (datetime.datetime):
        invoice_number (str):
        amount_usd_minor (int):
        refunded (bool):
        first_payment (bool):
        first_source (str):
        first_campaign (str):
        first_landing_page (str):
        last_source (str):
        last_campaign (str):
        channel (str | Unset): docs/1002 §7 — the first touch's channel class; blank until classified.
        ads_campaign (str | Unset): Google Ads' own campaign name for the click id, when resolved.
        ads_keyword (str | Unset):
    """

    id: UUID
    org_id: UUID
    kind: AcquisitionReportRecentItemKind
    occurred_at: datetime.datetime
    invoice_number: str
    amount_usd_minor: int
    refunded: bool
    first_payment: bool
    first_source: str
    first_campaign: str
    first_landing_page: str
    last_source: str
    last_campaign: str
    channel: str | Unset = UNSET
    ads_campaign: str | Unset = UNSET
    ads_keyword: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        org_id = str(self.org_id)

        kind = self.kind.value

        occurred_at = self.occurred_at.isoformat()

        invoice_number = self.invoice_number

        amount_usd_minor = self.amount_usd_minor

        refunded = self.refunded

        first_payment = self.first_payment

        first_source = self.first_source

        first_campaign = self.first_campaign

        first_landing_page = self.first_landing_page

        last_source = self.last_source

        last_campaign = self.last_campaign

        channel = self.channel

        ads_campaign = self.ads_campaign

        ads_keyword = self.ads_keyword

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "kind": kind,
                "occurred_at": occurred_at,
                "invoice_number": invoice_number,
                "amount_usd_minor": amount_usd_minor,
                "refunded": refunded,
                "first_payment": first_payment,
                "first_source": first_source,
                "first_campaign": first_campaign,
                "first_landing_page": first_landing_page,
                "last_source": last_source,
                "last_campaign": last_campaign,
            }
        )
        if channel is not UNSET:
            field_dict["channel"] = channel
        if ads_campaign is not UNSET:
            field_dict["ads_campaign"] = ads_campaign
        if ads_keyword is not UNSET:
            field_dict["ads_keyword"] = ads_keyword

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        kind = AcquisitionReportRecentItemKind(d.pop("kind"))

        occurred_at = datetime.datetime.fromisoformat(d.pop("occurred_at"))

        invoice_number = d.pop("invoice_number")

        amount_usd_minor = d.pop("amount_usd_minor")

        refunded = d.pop("refunded")

        first_payment = d.pop("first_payment")

        first_source = d.pop("first_source")

        first_campaign = d.pop("first_campaign")

        first_landing_page = d.pop("first_landing_page")

        last_source = d.pop("last_source")

        last_campaign = d.pop("last_campaign")

        channel = d.pop("channel", UNSET)

        ads_campaign = d.pop("ads_campaign", UNSET)

        ads_keyword = d.pop("ads_keyword", UNSET)

        acquisition_report_recent_item = cls(
            id=id,
            org_id=org_id,
            kind=kind,
            occurred_at=occurred_at,
            invoice_number=invoice_number,
            amount_usd_minor=amount_usd_minor,
            refunded=refunded,
            first_payment=first_payment,
            first_source=first_source,
            first_campaign=first_campaign,
            first_landing_page=first_landing_page,
            last_source=last_source,
            last_campaign=last_campaign,
            channel=channel,
            ads_campaign=ads_campaign,
            ads_keyword=ads_keyword,
        )

        acquisition_report_recent_item.additional_properties = d
        return acquisition_report_recent_item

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
