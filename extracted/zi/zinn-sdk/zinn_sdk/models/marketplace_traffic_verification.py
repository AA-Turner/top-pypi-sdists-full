from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_traffic_verification_status import MarketplaceTrafficVerificationStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.marketplace_verified_traffic import MarketplaceVerifiedTraffic


T = TypeVar("T", bound="MarketplaceTrafficVerification")


@_attrs_define
class MarketplaceTrafficVerification:
    """
    Attributes:
        status (MarketplaceTrafficVerificationStatus):
        provider (str | Unset):
        property_id (str | Unset):
        property_name (str | Unset):
        matched_host (str | Unset):
        last_error (str | Unset): The last refusal code, empty when healthy.
        traffic (MarketplaceVerifiedTraffic | None | Unset):
    """

    status: MarketplaceTrafficVerificationStatus
    provider: str | Unset = UNSET
    property_id: str | Unset = UNSET
    property_name: str | Unset = UNSET
    matched_host: str | Unset = UNSET
    last_error: str | Unset = UNSET
    traffic: MarketplaceVerifiedTraffic | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.marketplace_verified_traffic import MarketplaceVerifiedTraffic  # noqa: PLC0415

        status = self.status.value

        provider = self.provider

        property_id = self.property_id

        property_name = self.property_name

        matched_host = self.matched_host

        last_error = self.last_error

        traffic: dict[str, Any] | None | Unset
        if isinstance(self.traffic, Unset):
            traffic = UNSET
        elif isinstance(self.traffic, MarketplaceVerifiedTraffic):
            traffic = self.traffic.to_dict()
        else:
            traffic = self.traffic

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "status": status,
            }
        )
        if provider is not UNSET:
            field_dict["provider"] = provider
        if property_id is not UNSET:
            field_dict["property_id"] = property_id
        if property_name is not UNSET:
            field_dict["property_name"] = property_name
        if matched_host is not UNSET:
            field_dict["matched_host"] = matched_host
        if last_error is not UNSET:
            field_dict["last_error"] = last_error
        if traffic is not UNSET:
            field_dict["traffic"] = traffic

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_verified_traffic import MarketplaceVerifiedTraffic  # noqa: PLC0415

        d = dict(src_dict)
        status = MarketplaceTrafficVerificationStatus(d.pop("status"))

        provider = d.pop("provider", UNSET)

        property_id = d.pop("property_id", UNSET)

        property_name = d.pop("property_name", UNSET)

        matched_host = d.pop("matched_host", UNSET)

        last_error = d.pop("last_error", UNSET)

        def _parse_traffic(data: object) -> MarketplaceVerifiedTraffic | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                traffic_type_1 = MarketplaceVerifiedTraffic.from_dict(data)

                return traffic_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(MarketplaceVerifiedTraffic | None | Unset, data)

        traffic = _parse_traffic(d.pop("traffic", UNSET))

        marketplace_traffic_verification = cls(
            status=status,
            provider=provider,
            property_id=property_id,
            property_name=property_name,
            matched_host=matched_host,
            last_error=last_error,
            traffic=traffic,
        )

        marketplace_traffic_verification.additional_properties = d
        return marketplace_traffic_verification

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
