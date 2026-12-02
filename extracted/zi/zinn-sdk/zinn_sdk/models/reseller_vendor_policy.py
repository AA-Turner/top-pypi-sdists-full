from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.reseller_vendor_policy_seo_data_mode import ResellerVendorPolicySeoDataMode

if TYPE_CHECKING:
    from ..models.reseller_client_vendor_row import ResellerClientVendorRow


T = TypeVar("T", bound="ResellerVendorPolicy")


@_attrs_define
class ResellerVendorPolicy:
    """
    Attributes:
        seo_data_mode (ResellerVendorPolicySeoDataMode): `own_keys` runs client SEO and indexing lookups on credentials
            you connect yourself and is free of charge from us. `platform_pool` runs them on Zinn®'s accounts against your
            monthly allowance.
        monthly_pool_micros (int | None): Your monthly allowance of Zinn-funded vendor spend, in USD micros (1,000,000 =
            $1). Read-only — it is a commercial term of your programme. `null` means **no pool has been set**, which is
            unbounded; it is not the same as `0`, which would mean you may draw nothing.
        alert_at_bps (int): Basis points of the pool at which you are warned. 8000 = 80%.
        client_overrides (list[ResellerClientVendorRow]): Every one of your clients, including those you have never
            capped — a client with no cap set appears with `daily_lookup_cap: null`.
    """

    seo_data_mode: ResellerVendorPolicySeoDataMode
    monthly_pool_micros: int | None
    alert_at_bps: int
    client_overrides: list[ResellerClientVendorRow]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        seo_data_mode = self.seo_data_mode.value

        monthly_pool_micros: int | None
        monthly_pool_micros = self.monthly_pool_micros

        alert_at_bps = self.alert_at_bps

        client_overrides = []
        for client_overrides_item_data in self.client_overrides:
            client_overrides_item = client_overrides_item_data.to_dict()
            client_overrides.append(client_overrides_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "seo_data_mode": seo_data_mode,
                "monthly_pool_micros": monthly_pool_micros,
                "alert_at_bps": alert_at_bps,
                "client_overrides": client_overrides,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.reseller_client_vendor_row import ResellerClientVendorRow  # noqa: PLC0415

        d = dict(src_dict)
        seo_data_mode = ResellerVendorPolicySeoDataMode(d.pop("seo_data_mode"))

        def _parse_monthly_pool_micros(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        monthly_pool_micros = _parse_monthly_pool_micros(d.pop("monthly_pool_micros"))

        alert_at_bps = d.pop("alert_at_bps")

        client_overrides = []
        _client_overrides = d.pop("client_overrides")
        for client_overrides_item_data in _client_overrides:
            client_overrides_item = ResellerClientVendorRow.from_dict(client_overrides_item_data)

            client_overrides.append(client_overrides_item)

        reseller_vendor_policy = cls(
            seo_data_mode=seo_data_mode,
            monthly_pool_micros=monthly_pool_micros,
            alert_at_bps=alert_at_bps,
            client_overrides=client_overrides,
        )

        reseller_vendor_policy.additional_properties = d
        return reseller_vendor_policy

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
