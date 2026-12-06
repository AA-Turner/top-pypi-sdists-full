from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.whmcs_licence_state import WhmcsLicenceState

T = TypeVar("T", bound="WhmcsLicence")


@_attrs_define
class WhmcsLicence:
    """One WHMCS licence the org holds through us (CP-WHMCS, owner A326).

    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        tier_code (str): The tier (`starter_250`, `plus_250`, `professional_500`, `business_1000` …
            `business_unlimited`).
        tier_name (str):
        active_clients (int): The tier's active-client limit; `0` means unlimited.
        state (WhmcsLicenceState):
        site_id (None | UUID): The site it is installed on, or null for a licence used anywhere.
        extra_purchase_id (None | UUID): The add-on purchase that pays for it, or null for one chosen at site create.
        price_monthly_minor (int): The monthly price in integer minor units of `currency`.
        currency (str):
        renews_at (datetime.datetime):
        created_at (datetime.datetime):
    """

    id: UUID
    tier_code: str
    tier_name: str
    active_clients: int
    state: WhmcsLicenceState
    site_id: None | UUID
    extra_purchase_id: None | UUID
    price_monthly_minor: int
    currency: str
    renews_at: datetime.datetime
    created_at: datetime.datetime

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        tier_code = self.tier_code

        tier_name = self.tier_name

        active_clients = self.active_clients

        state = self.state.value

        site_id: None | str
        if isinstance(self.site_id, UUID):
            site_id = str(self.site_id)
        else:
            site_id = self.site_id

        extra_purchase_id: None | str
        if isinstance(self.extra_purchase_id, UUID):
            extra_purchase_id = str(self.extra_purchase_id)
        else:
            extra_purchase_id = self.extra_purchase_id

        price_monthly_minor = self.price_monthly_minor

        currency = self.currency

        renews_at = self.renews_at.isoformat()

        created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "tier_code": tier_code,
                "tier_name": tier_name,
                "active_clients": active_clients,
                "state": state,
                "site_id": site_id,
                "extra_purchase_id": extra_purchase_id,
                "price_monthly_minor": price_monthly_minor,
                "currency": currency,
                "renews_at": renews_at,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        tier_code = d.pop("tier_code")

        tier_name = d.pop("tier_name")

        active_clients = d.pop("active_clients")

        state = WhmcsLicenceState(d.pop("state"))

        def _parse_site_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                site_id_type_0 = UUID(data)

                return site_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        site_id = _parse_site_id(d.pop("site_id"))

        def _parse_extra_purchase_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                extra_purchase_id_type_0 = UUID(data)

                return extra_purchase_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        extra_purchase_id = _parse_extra_purchase_id(d.pop("extra_purchase_id"))

        price_monthly_minor = d.pop("price_monthly_minor")

        currency = d.pop("currency")

        renews_at = datetime.datetime.fromisoformat(d.pop("renews_at"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        whmcs_licence = cls(
            id=id,
            tier_code=tier_code,
            tier_name=tier_name,
            active_clients=active_clients,
            state=state,
            site_id=site_id,
            extra_purchase_id=extra_purchase_id,
            price_monthly_minor=price_monthly_minor,
            currency=currency,
            renews_at=renews_at,
            created_at=created_at,
        )

        return whmcs_licence
