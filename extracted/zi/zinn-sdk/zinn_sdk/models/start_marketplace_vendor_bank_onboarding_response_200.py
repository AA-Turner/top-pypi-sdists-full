from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.marketplace_payout_method import MarketplacePayoutMethod


T = TypeVar("T", bound="StartMarketplaceVendorBankOnboardingResponse200")


@_attrs_define
class StartMarketplaceVendorBankOnboardingResponse200:
    """
    Attributes:
        url (str):
        method (MarketplacePayoutMethod): One destination a seller may be paid to, and the proof that it is theirs.
    """

    url: str
    method: MarketplacePayoutMethod
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        url = self.url

        method = self.method.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "url": url,
                "method": method,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_payout_method import MarketplacePayoutMethod  # noqa: PLC0415

        d = dict(src_dict)
        url = d.pop("url")

        method = MarketplacePayoutMethod.from_dict(d.pop("method"))

        start_marketplace_vendor_bank_onboarding_response_200 = cls(
            url=url,
            method=method,
        )

        start_marketplace_vendor_bank_onboarding_response_200.additional_properties = d
        return start_marketplace_vendor_bank_onboarding_response_200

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
