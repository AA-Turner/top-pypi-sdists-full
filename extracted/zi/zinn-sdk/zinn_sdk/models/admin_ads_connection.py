from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_ads_connection_status import AdminAdsConnectionStatus
from ..models.ads_platform import AdsPlatform

if TYPE_CHECKING:
    from ..models.ads_modes import AdsModes


T = TypeVar("T", bound="AdminAdsConnection")


@_attrs_define
class AdminAdsConnection:
    """One connected ad account. The OAuth token is never served; it lives in Vault at a path derived from the row.

    Attributes:
        id (UUID):
        org_id (UUID):
        platform (AdsPlatform): An advertising platform (docs/1006 §4.1).
        external_id (str):
        login_external_id (str):
        label (str):
        status (AdminAdsConnectionStatus):
        house (bool): The platform's own account.
        modes (AdsModes): The mode per action class. A class the account never set reads `approve`, except `negatives`,
            which reads `auto`: the audit blocks clear waste (searches that spent the money of a sale or the account's
            clicks with no conversion, off-intent consumer searches and wasteful clusters whose negatives pass the collision
            guard) by itself, each with its 30-day Undo (owner 2026-10-30, WASTEFIX, docs/1006 §36.10a). A stored mode is
            kept.
        daily_ceiling_minor (int | None):
        monthly_ceiling_minor (int | None):
        ceiling_currency (str): ISO 4217 code
        ops_today (int):
        created_at (datetime.datetime):
        updated_at (datetime.datetime | None):
        disconnected_at (datetime.datetime | None):
    """

    id: UUID
    org_id: UUID
    platform: AdsPlatform
    external_id: str
    login_external_id: str
    label: str
    status: AdminAdsConnectionStatus
    house: bool
    modes: AdsModes
    daily_ceiling_minor: int | None
    monthly_ceiling_minor: int | None
    ceiling_currency: str
    ops_today: int
    created_at: datetime.datetime
    updated_at: datetime.datetime | None
    disconnected_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        org_id = str(self.org_id)

        platform = self.platform.value

        external_id = self.external_id

        login_external_id = self.login_external_id

        label = self.label

        status = self.status.value

        house = self.house

        modes = self.modes.to_dict()

        daily_ceiling_minor: int | None
        daily_ceiling_minor = self.daily_ceiling_minor

        monthly_ceiling_minor: int | None
        monthly_ceiling_minor = self.monthly_ceiling_minor

        ceiling_currency = self.ceiling_currency

        ops_today = self.ops_today

        created_at = self.created_at.isoformat()

        updated_at: None | str
        if isinstance(self.updated_at, datetime.datetime):
            updated_at = self.updated_at.isoformat()
        else:
            updated_at = self.updated_at

        disconnected_at: None | str
        if isinstance(self.disconnected_at, datetime.datetime):
            disconnected_at = self.disconnected_at.isoformat()
        else:
            disconnected_at = self.disconnected_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "platform": platform,
                "external_id": external_id,
                "login_external_id": login_external_id,
                "label": label,
                "status": status,
                "house": house,
                "modes": modes,
                "daily_ceiling_minor": daily_ceiling_minor,
                "monthly_ceiling_minor": monthly_ceiling_minor,
                "ceiling_currency": ceiling_currency,
                "ops_today": ops_today,
                "created_at": created_at,
                "updated_at": updated_at,
                "disconnected_at": disconnected_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_modes import AdsModes  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        platform = AdsPlatform(d.pop("platform"))

        external_id = d.pop("external_id")

        login_external_id = d.pop("login_external_id")

        label = d.pop("label")

        status = AdminAdsConnectionStatus(d.pop("status"))

        house = d.pop("house")

        modes = AdsModes.from_dict(d.pop("modes"))

        def _parse_daily_ceiling_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        daily_ceiling_minor = _parse_daily_ceiling_minor(d.pop("daily_ceiling_minor"))

        def _parse_monthly_ceiling_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        monthly_ceiling_minor = _parse_monthly_ceiling_minor(d.pop("monthly_ceiling_minor"))

        ceiling_currency = d.pop("ceiling_currency")

        ops_today = d.pop("ops_today")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_updated_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                updated_at_type_0 = datetime.datetime.fromisoformat(data)

                return updated_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        updated_at = _parse_updated_at(d.pop("updated_at"))

        def _parse_disconnected_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                disconnected_at_type_0 = datetime.datetime.fromisoformat(data)

                return disconnected_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        disconnected_at = _parse_disconnected_at(d.pop("disconnected_at"))

        admin_ads_connection = cls(
            id=id,
            org_id=org_id,
            platform=platform,
            external_id=external_id,
            login_external_id=login_external_id,
            label=label,
            status=status,
            house=house,
            modes=modes,
            daily_ceiling_minor=daily_ceiling_minor,
            monthly_ceiling_minor=monthly_ceiling_minor,
            ceiling_currency=ceiling_currency,
            ops_today=ops_today,
            created_at=created_at,
            updated_at=updated_at,
            disconnected_at=disconnected_at,
        )

        admin_ads_connection.additional_properties = d
        return admin_ads_connection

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
