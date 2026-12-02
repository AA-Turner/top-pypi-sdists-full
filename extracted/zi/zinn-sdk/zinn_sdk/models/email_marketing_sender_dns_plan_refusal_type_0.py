from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.email_marketing_sender_dns_plan_refusal_type_0_params import (
        EmailMarketingSenderDnsPlanRefusalType0Params,
    )


T = TypeVar("T", bound="EmailMarketingSenderDnsPlanRefusalType0")


@_attrs_define
class EmailMarketingSenderDnsPlanRefusalType0:
    """Why it is not writable, as a catalogue key the dashboard renders.

    Attributes:
        key (str):  Example: refusal.campaigns.dnsNotOurs.
        params (EmailMarketingSenderDnsPlanRefusalType0Params):
    """

    key: str
    params: EmailMarketingSenderDnsPlanRefusalType0Params
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        params = self.params.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "params": params,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.email_marketing_sender_dns_plan_refusal_type_0_params import (
            EmailMarketingSenderDnsPlanRefusalType0Params,  # noqa: PLC0415
        )

        d = dict(src_dict)
        key = d.pop("key")

        params = EmailMarketingSenderDnsPlanRefusalType0Params.from_dict(d.pop("params"))

        email_marketing_sender_dns_plan_refusal_type_0 = cls(
            key=key,
            params=params,
        )

        email_marketing_sender_dns_plan_refusal_type_0.additional_properties = d
        return email_marketing_sender_dns_plan_refusal_type_0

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
