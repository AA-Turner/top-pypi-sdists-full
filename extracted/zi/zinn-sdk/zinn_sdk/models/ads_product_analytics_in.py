from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_product_analytics_in_region import AdsProductAnalyticsInRegion
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsProductAnalyticsIn")


@_attrs_define
class AdsProductAnalyticsIn:
    """
    Attributes:
        region (AdsProductAnalyticsInRegion):
        project_id (str):
        api_key (str):
        signup_event (str | Unset):
        activated_event (str | Unset):
        upgraded_event (str | Unset):
        active_event (str | Unset):
        value_property (str | Unset):
        currency (str | Unset):
    """

    region: AdsProductAnalyticsInRegion
    project_id: str
    api_key: str
    signup_event: str | Unset = UNSET
    activated_event: str | Unset = UNSET
    upgraded_event: str | Unset = UNSET
    active_event: str | Unset = UNSET
    value_property: str | Unset = UNSET
    currency: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        region = self.region.value

        project_id = self.project_id

        api_key = self.api_key

        signup_event = self.signup_event

        activated_event = self.activated_event

        upgraded_event = self.upgraded_event

        active_event = self.active_event

        value_property = self.value_property

        currency = self.currency

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "region": region,
                "project_id": project_id,
                "api_key": api_key,
            }
        )
        if signup_event is not UNSET:
            field_dict["signup_event"] = signup_event
        if activated_event is not UNSET:
            field_dict["activated_event"] = activated_event
        if upgraded_event is not UNSET:
            field_dict["upgraded_event"] = upgraded_event
        if active_event is not UNSET:
            field_dict["active_event"] = active_event
        if value_property is not UNSET:
            field_dict["value_property"] = value_property
        if currency is not UNSET:
            field_dict["currency"] = currency

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        region = AdsProductAnalyticsInRegion(d.pop("region"))

        project_id = d.pop("project_id")

        api_key = d.pop("api_key")

        signup_event = d.pop("signup_event", UNSET)

        activated_event = d.pop("activated_event", UNSET)

        upgraded_event = d.pop("upgraded_event", UNSET)

        active_event = d.pop("active_event", UNSET)

        value_property = d.pop("value_property", UNSET)

        currency = d.pop("currency", UNSET)

        ads_product_analytics_in = cls(
            region=region,
            project_id=project_id,
            api_key=api_key,
            signup_event=signup_event,
            activated_event=activated_event,
            upgraded_event=upgraded_event,
            active_event=active_event,
            value_property=value_property,
            currency=currency,
        )

        ads_product_analytics_in.additional_properties = d
        return ads_product_analytics_in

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
