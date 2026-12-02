from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_meta_adset import AdsMetaAdset


T = TypeVar("T", bound="ListAdsMetaAdsetsResponse200")


@_attrs_define
class ListAdsMetaAdsetsResponse200:
    """
    Attributes:
        connection_id (UUID):
        currency (str): ISO 4217 code of the ad account.
        offset (int): Meta's minor-unit offset for the currency (1 or 100; 0 = unknown, budgets cannot be changed here).
        days (int):
        adsets (list[AdsMetaAdset]):
    """

    connection_id: UUID
    currency: str
    offset: int
    days: int
    adsets: list[AdsMetaAdset]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        connection_id = str(self.connection_id)

        currency = self.currency

        offset = self.offset

        days = self.days

        adsets = []
        for adsets_item_data in self.adsets:
            adsets_item = adsets_item_data.to_dict()
            adsets.append(adsets_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "connection_id": connection_id,
                "currency": currency,
                "offset": offset,
                "days": days,
                "adsets": adsets,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_meta_adset import AdsMetaAdset  # noqa: PLC0415

        d = dict(src_dict)
        connection_id = UUID(d.pop("connection_id"))

        currency = d.pop("currency")

        offset = d.pop("offset")

        days = d.pop("days")

        adsets = []
        _adsets = d.pop("adsets")
        for adsets_item_data in _adsets:
            adsets_item = AdsMetaAdset.from_dict(adsets_item_data)

            adsets.append(adsets_item)

        list_ads_meta_adsets_response_200 = cls(
            connection_id=connection_id,
            currency=currency,
            offset=offset,
            days=days,
            adsets=adsets,
        )

        list_ads_meta_adsets_response_200.additional_properties = d
        return list_ads_meta_adsets_response_200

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
