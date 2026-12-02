from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ResizeFleetWorkerResponse202")


@_attrs_define
class ResizeFleetWorkerResponse202:
    """
    Attributes:
        hostname (str):
        server_type (str):
        apply (str): Outcome of asking CI to run the fleet apply.
        detail (str): Operator-facing sentence, including that the box goes down.
        monthly_price (float | Unset): Gross price per month
        currency (str | Unset): The provider account's billing currency (ISO 4217)
    """

    hostname: str
    server_type: str
    apply: str
    detail: str
    monthly_price: float | Unset = UNSET
    currency: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        hostname = self.hostname

        server_type = self.server_type

        apply = self.apply

        detail = self.detail

        monthly_price = self.monthly_price

        currency = self.currency

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "hostname": hostname,
                "server_type": server_type,
                "apply": apply,
                "detail": detail,
            }
        )
        if monthly_price is not UNSET:
            field_dict["monthly_price"] = monthly_price
        if currency is not UNSET:
            field_dict["currency"] = currency

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        hostname = d.pop("hostname")

        server_type = d.pop("server_type")

        apply = d.pop("apply")

        detail = d.pop("detail")

        monthly_price = d.pop("monthly_price", UNSET)

        currency = d.pop("currency", UNSET)

        resize_fleet_worker_response_202 = cls(
            hostname=hostname,
            server_type=server_type,
            apply=apply,
            detail=detail,
            monthly_price=monthly_price,
            currency=currency,
        )

        resize_fleet_worker_response_202.additional_properties = d
        return resize_fleet_worker_response_202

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
