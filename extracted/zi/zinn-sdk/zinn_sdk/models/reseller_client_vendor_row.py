from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ResellerClientVendorRow")


@_attrs_define
class ResellerClientVendorRow:
    """
    Attributes:
        client_org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        client_name (str):
        daily_lookup_cap (int | None): Your cap for this client's daily research lookups. `null` means no cap — they get
            whatever their plan grants. A cap can only ever reduce that: the smaller of the two is applied, so a number
            above their plan allowance changes nothing.
        billed_data_enabled (bool): `false` stops this client drawing on your pool. Their plan, sites and history are
            untouched and they still see readings already paid for.
        plan_daily_allowance (int): What their own plan grants per day today, so a cap can be shown against something.
            `-1` means unlimited.
    """

    client_org_id: UUID
    client_name: str
    daily_lookup_cap: int | None
    billed_data_enabled: bool
    plan_daily_allowance: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        client_org_id = str(self.client_org_id)

        client_name = self.client_name

        daily_lookup_cap: int | None
        daily_lookup_cap = self.daily_lookup_cap

        billed_data_enabled = self.billed_data_enabled

        plan_daily_allowance = self.plan_daily_allowance

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "client_org_id": client_org_id,
                "client_name": client_name,
                "daily_lookup_cap": daily_lookup_cap,
                "billed_data_enabled": billed_data_enabled,
                "plan_daily_allowance": plan_daily_allowance,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        client_org_id = UUID(d.pop("client_org_id"))

        client_name = d.pop("client_name")

        def _parse_daily_lookup_cap(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        daily_lookup_cap = _parse_daily_lookup_cap(d.pop("daily_lookup_cap"))

        billed_data_enabled = d.pop("billed_data_enabled")

        plan_daily_allowance = d.pop("plan_daily_allowance")

        reseller_client_vendor_row = cls(
            client_org_id=client_org_id,
            client_name=client_name,
            daily_lookup_cap=daily_lookup_cap,
            billed_data_enabled=billed_data_enabled,
            plan_daily_allowance=plan_daily_allowance,
        )

        reseller_client_vendor_row.additional_properties = d
        return reseller_client_vendor_row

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
