from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.marketplace_vendor_self import MarketplaceVendorSelf
    from ..models.marketplace_verification import MarketplaceVerification


T = TypeVar("T", bound="MarketplaceVendorProfile")


@_attrs_define
class MarketplaceVendorProfile:
    """Whether this account sells, and the state of its identity file.

    Attributes:
        registered (bool): `false` is a normal answer — most customers are not sellers — and the other two fields are
            then `null`.
        vendor (MarketplaceVendorSelf | None):
        verification (MarketplaceVerification | None):
    """

    registered: bool
    vendor: MarketplaceVendorSelf | None
    verification: MarketplaceVerification | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.marketplace_vendor_self import MarketplaceVendorSelf  # noqa: PLC0415
        from ..models.marketplace_verification import MarketplaceVerification  # noqa: PLC0415

        registered = self.registered

        vendor: dict[str, Any] | None
        if isinstance(self.vendor, MarketplaceVendorSelf):
            vendor = self.vendor.to_dict()
        else:
            vendor = self.vendor

        verification: dict[str, Any] | None
        if isinstance(self.verification, MarketplaceVerification):
            verification = self.verification.to_dict()
        else:
            verification = self.verification

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "registered": registered,
                "vendor": vendor,
                "verification": verification,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_vendor_self import MarketplaceVendorSelf  # noqa: PLC0415
        from ..models.marketplace_verification import MarketplaceVerification  # noqa: PLC0415

        d = dict(src_dict)
        registered = d.pop("registered")

        def _parse_vendor(data: object) -> MarketplaceVendorSelf | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                vendor_type_1 = MarketplaceVendorSelf.from_dict(data)

                return vendor_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(MarketplaceVendorSelf | None, data)

        vendor = _parse_vendor(d.pop("vendor"))

        def _parse_verification(data: object) -> MarketplaceVerification | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                verification_type_1 = MarketplaceVerification.from_dict(data)

                return verification_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(MarketplaceVerification | None, data)

        verification = _parse_verification(d.pop("verification"))

        marketplace_vendor_profile = cls(
            registered=registered,
            vendor=vendor,
            verification=verification,
        )

        marketplace_vendor_profile.additional_properties = d
        return marketplace_vendor_profile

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
