from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_organic_bounds import AdsOrganicBounds
    from ..models.ads_organic_row import AdsOrganicRow
    from ..models.ads_organic_settings import AdsOrganicSettings


T = TypeVar("T", bound="AdsOrganic")


@_attrs_define
class AdsOrganic:
    """za-191 / za-N3 (docs/1006 §78): paid beside organic for one Google Ads account, and the saver's thresholds.

    Attributes:
        connection_id (UUID):
        site (str):
        granted (bool):
        scope_offered (bool):
        currency (str):
        window_days (int):
        settings (AdsOrganicSettings): The paid-vs-organic saver's thresholds (za-N3) — the customer's own values.
        recommended (AdsOrganicSettings): The paid-vs-organic saver's thresholds (za-N3) — the customer's own values.
        bounds (AdsOrganicBounds): `[min, max]` per numeric threshold.
        rows (list[AdsOrganicRow]):
    """

    connection_id: UUID
    site: str
    granted: bool
    scope_offered: bool
    currency: str
    window_days: int
    settings: AdsOrganicSettings
    recommended: AdsOrganicSettings
    bounds: AdsOrganicBounds
    rows: list[AdsOrganicRow]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        connection_id = str(self.connection_id)

        site = self.site

        granted = self.granted

        scope_offered = self.scope_offered

        currency = self.currency

        window_days = self.window_days

        settings = self.settings.to_dict()

        recommended = self.recommended.to_dict()

        bounds = self.bounds.to_dict()

        rows = []
        for rows_item_data in self.rows:
            rows_item = rows_item_data.to_dict()
            rows.append(rows_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "connection_id": connection_id,
                "site": site,
                "granted": granted,
                "scope_offered": scope_offered,
                "currency": currency,
                "window_days": window_days,
                "settings": settings,
                "recommended": recommended,
                "bounds": bounds,
                "rows": rows,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_organic_bounds import AdsOrganicBounds  # noqa: PLC0415
        from ..models.ads_organic_row import AdsOrganicRow  # noqa: PLC0415
        from ..models.ads_organic_settings import AdsOrganicSettings  # noqa: PLC0415

        d = dict(src_dict)
        connection_id = UUID(d.pop("connection_id"))

        site = d.pop("site")

        granted = d.pop("granted")

        scope_offered = d.pop("scope_offered")

        currency = d.pop("currency")

        window_days = d.pop("window_days")

        settings = AdsOrganicSettings.from_dict(d.pop("settings"))

        recommended = AdsOrganicSettings.from_dict(d.pop("recommended"))

        bounds = AdsOrganicBounds.from_dict(d.pop("bounds"))

        rows = []
        _rows = d.pop("rows")
        for rows_item_data in _rows:
            rows_item = AdsOrganicRow.from_dict(rows_item_data)

            rows.append(rows_item)

        ads_organic = cls(
            connection_id=connection_id,
            site=site,
            granted=granted,
            scope_offered=scope_offered,
            currency=currency,
            window_days=window_days,
            settings=settings,
            recommended=recommended,
            bounds=bounds,
            rows=rows,
        )

        ads_organic.additional_properties = d
        return ads_organic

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
