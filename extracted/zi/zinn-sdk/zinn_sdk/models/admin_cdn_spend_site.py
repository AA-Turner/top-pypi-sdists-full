from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_cdn_spend_site_status import AdminCdnSpendSiteStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminCdnSpendSite")


@_attrs_define
class AdminCdnSpendSite:
    """
    Attributes:
        site_id (UUID):
        org_id (UUID):
        domain (str):
        vendor (str):
        period (str): YYYY-MM, UTC
        spend_micros (int):
        cap_micros (int):
        cap_source (str):
        pct (int):
        status (AdminCdnSpendSiteStatus): `fallback` (DAY-0816): a Premium CDN site that used its allowance, could not
            pay the overage from Zinn® credit and is on the free CDN until it can.
        notified_pct (int):
        cap_override_micros (int | None):
        enforce_override (bool | None):
        protected (bool): The site's org is never paused (docs/1302 §3).
        last_error (str):
        last_checked_at (datetime.datetime | None):
        premium_code (str | Unset): DAY-0816: the Premium CDN rung (`cdn_premium_*`) the site holds, largest allowance
            first; empty when none.
    """

    site_id: UUID
    org_id: UUID
    domain: str
    vendor: str
    period: str
    spend_micros: int
    cap_micros: int
    cap_source: str
    pct: int
    status: AdminCdnSpendSiteStatus
    notified_pct: int
    cap_override_micros: int | None
    enforce_override: bool | None
    protected: bool
    last_error: str
    last_checked_at: datetime.datetime | None
    premium_code: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        org_id = str(self.org_id)

        domain = self.domain

        vendor = self.vendor

        period = self.period

        spend_micros = self.spend_micros

        cap_micros = self.cap_micros

        cap_source = self.cap_source

        pct = self.pct

        status = self.status.value

        notified_pct = self.notified_pct

        cap_override_micros: int | None
        cap_override_micros = self.cap_override_micros

        enforce_override: bool | None
        enforce_override = self.enforce_override

        protected = self.protected

        last_error = self.last_error

        last_checked_at: None | str
        if isinstance(self.last_checked_at, datetime.datetime):
            last_checked_at = self.last_checked_at.isoformat()
        else:
            last_checked_at = self.last_checked_at

        premium_code = self.premium_code

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "org_id": org_id,
                "domain": domain,
                "vendor": vendor,
                "period": period,
                "spend_micros": spend_micros,
                "cap_micros": cap_micros,
                "cap_source": cap_source,
                "pct": pct,
                "status": status,
                "notified_pct": notified_pct,
                "cap_override_micros": cap_override_micros,
                "enforce_override": enforce_override,
                "protected": protected,
                "last_error": last_error,
                "last_checked_at": last_checked_at,
            }
        )
        if premium_code is not UNSET:
            field_dict["premium_code"] = premium_code

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        org_id = UUID(d.pop("org_id"))

        domain = d.pop("domain")

        vendor = d.pop("vendor")

        period = d.pop("period")

        spend_micros = d.pop("spend_micros")

        cap_micros = d.pop("cap_micros")

        cap_source = d.pop("cap_source")

        pct = d.pop("pct")

        status = AdminCdnSpendSiteStatus(d.pop("status"))

        notified_pct = d.pop("notified_pct")

        def _parse_cap_override_micros(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        cap_override_micros = _parse_cap_override_micros(d.pop("cap_override_micros"))

        def _parse_enforce_override(data: object) -> bool | None:
            if data is None:
                return data
            return cast(bool | None, data)

        enforce_override = _parse_enforce_override(d.pop("enforce_override"))

        protected = d.pop("protected")

        last_error = d.pop("last_error")

        def _parse_last_checked_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_checked_at = _parse_last_checked_at(d.pop("last_checked_at"))

        premium_code = d.pop("premium_code", UNSET)

        admin_cdn_spend_site = cls(
            site_id=site_id,
            org_id=org_id,
            domain=domain,
            vendor=vendor,
            period=period,
            spend_micros=spend_micros,
            cap_micros=cap_micros,
            cap_source=cap_source,
            pct=pct,
            status=status,
            notified_pct=notified_pct,
            cap_override_micros=cap_override_micros,
            enforce_override=enforce_override,
            protected=protected,
            last_error=last_error,
            last_checked_at=last_checked_at,
            premium_code=premium_code,
        )

        admin_cdn_spend_site.additional_properties = d
        return admin_cdn_spend_site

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
