from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsReportAccount")


@_attrs_define
class AdsReportAccount:
    """
    Attributes:
        cost_micros (int):
        clicks (int):
        impressions (int):
        conversions_milli (int): RECORDED conversions x 1000 (MSALLCONV-FU2): every conversion the network recorded,
            biddable goal or not (Microsoft `AllConversions`, Google `metrics.all_conversions`; a day stored before that
            column read its biddable figure).
        value_micros (int):
        roas_bp (int | None):
        connection_id (UUID):
        org_id (UUID): The client organisation it sits under.
        platform (str):
        external_id (str):
        label (str):
        status (str):
        currency (str):
        fraud_exclusions (int):
        fraud_clicks (int):
        fraud_cost_minor (int):
        recovered_minor (int):
        changes_applied (int):
        changes_pending (int):
    """

    cost_micros: int
    clicks: int
    impressions: int
    conversions_milli: int
    value_micros: int
    roas_bp: int | None
    connection_id: UUID
    org_id: UUID
    platform: str
    external_id: str
    label: str
    status: str
    currency: str
    fraud_exclusions: int
    fraud_clicks: int
    fraud_cost_minor: int
    recovered_minor: int
    changes_applied: int
    changes_pending: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        cost_micros = self.cost_micros

        clicks = self.clicks

        impressions = self.impressions

        conversions_milli = self.conversions_milli

        value_micros = self.value_micros

        roas_bp: int | None
        roas_bp = self.roas_bp

        connection_id = str(self.connection_id)

        org_id = str(self.org_id)

        platform = self.platform

        external_id = self.external_id

        label = self.label

        status = self.status

        currency = self.currency

        fraud_exclusions = self.fraud_exclusions

        fraud_clicks = self.fraud_clicks

        fraud_cost_minor = self.fraud_cost_minor

        recovered_minor = self.recovered_minor

        changes_applied = self.changes_applied

        changes_pending = self.changes_pending

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "cost_micros": cost_micros,
                "clicks": clicks,
                "impressions": impressions,
                "conversions_milli": conversions_milli,
                "value_micros": value_micros,
                "roas_bp": roas_bp,
                "connection_id": connection_id,
                "org_id": org_id,
                "platform": platform,
                "external_id": external_id,
                "label": label,
                "status": status,
                "currency": currency,
                "fraud_exclusions": fraud_exclusions,
                "fraud_clicks": fraud_clicks,
                "fraud_cost_minor": fraud_cost_minor,
                "recovered_minor": recovered_minor,
                "changes_applied": changes_applied,
                "changes_pending": changes_pending,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        cost_micros = d.pop("cost_micros")

        clicks = d.pop("clicks")

        impressions = d.pop("impressions")

        conversions_milli = d.pop("conversions_milli")

        value_micros = d.pop("value_micros")

        def _parse_roas_bp(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        roas_bp = _parse_roas_bp(d.pop("roas_bp"))

        connection_id = UUID(d.pop("connection_id"))

        org_id = UUID(d.pop("org_id"))

        platform = d.pop("platform")

        external_id = d.pop("external_id")

        label = d.pop("label")

        status = d.pop("status")

        currency = d.pop("currency")

        fraud_exclusions = d.pop("fraud_exclusions")

        fraud_clicks = d.pop("fraud_clicks")

        fraud_cost_minor = d.pop("fraud_cost_minor")

        recovered_minor = d.pop("recovered_minor")

        changes_applied = d.pop("changes_applied")

        changes_pending = d.pop("changes_pending")

        ads_report_account = cls(
            cost_micros=cost_micros,
            clicks=clicks,
            impressions=impressions,
            conversions_milli=conversions_milli,
            value_micros=value_micros,
            roas_bp=roas_bp,
            connection_id=connection_id,
            org_id=org_id,
            platform=platform,
            external_id=external_id,
            label=label,
            status=status,
            currency=currency,
            fraud_exclusions=fraud_exclusions,
            fraud_clicks=fraud_clicks,
            fraud_cost_minor=fraud_cost_minor,
            recovered_minor=recovered_minor,
            changes_applied=changes_applied,
            changes_pending=changes_pending,
        )

        ads_report_account.additional_properties = d
        return ads_report_account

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
