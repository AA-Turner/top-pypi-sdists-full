from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_merchant_feed import AdsMerchantFeed


T = TypeVar("T", bound="UpdateAdsMerchantFeedResponse200")


@_attrs_define
class UpdateAdsMerchantFeedResponse200:
    """
    Attributes:
        data (AdsMerchantFeed): za-188 (docs/1006 §80): a connection's Shopping feed audit. `result` is the last daily
            audit (empty before the first): `counts` (whole, never capped), `threshold` (`recommended_micros`,
            `customer_micros`, `used_micros`, `source`), `issues`, `mismatches`, `out_of_stock`, `waste` (each at most 50
            rows, most spend first), `stock_pause_link`, `disapprovals_reported` (false on Microsoft — its Content API
            reports no serving status), `merchant_api` (`off` · `read` · `refused` · `truncated`). Money in micros of the
            account's currency.
    """

    data: AdsMerchantFeed
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = self.data.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_merchant_feed import AdsMerchantFeed  # noqa: PLC0415

        d = dict(src_dict)
        data = AdsMerchantFeed.from_dict(d.pop("data"))

        update_ads_merchant_feed_response_200 = cls(
            data=data,
        )

        update_ads_merchant_feed_response_200.additional_properties = d
        return update_ads_merchant_feed_response_200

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
