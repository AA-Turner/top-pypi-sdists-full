from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.add_ads_checkout_source_body_provider import AddAdsCheckoutSourceBodyProvider
from ..types import UNSET, Unset

T = TypeVar("T", bound="AddAdsCheckoutSourceBody")


@_attrs_define
class AddAdsCheckoutSourceBody:
    """
    Attributes:
        provider (AddAdsCheckoutSourceBodyProvider):
        signing_secret (str | Unset): Optional here — Stripe and Paddle show it only after our URL is pasted in; send it
            later with PATCH. Until then deliveries answer 503 (the provider retries).
        label (str | Unset):
        test_mode (bool | Unset):  Default: False.
    """

    provider: AddAdsCheckoutSourceBodyProvider
    signing_secret: str | Unset = UNSET
    label: str | Unset = UNSET
    test_mode: bool | Unset = False
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        provider = self.provider.value

        signing_secret = self.signing_secret

        label = self.label

        test_mode = self.test_mode

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "provider": provider,
            }
        )
        if signing_secret is not UNSET:
            field_dict["signing_secret"] = signing_secret
        if label is not UNSET:
            field_dict["label"] = label
        if test_mode is not UNSET:
            field_dict["test_mode"] = test_mode

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        provider = AddAdsCheckoutSourceBodyProvider(d.pop("provider"))

        signing_secret = d.pop("signing_secret", UNSET)

        label = d.pop("label", UNSET)

        test_mode = d.pop("test_mode", UNSET)

        add_ads_checkout_source_body = cls(
            provider=provider,
            signing_secret=signing_secret,
            label=label,
            test_mode=test_mode,
        )

        add_ads_checkout_source_body.additional_properties = d
        return add_ads_checkout_source_body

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
