from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_verification_state import MarketplaceVerificationState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.admin_customer_seller_status_vendor_type_0 import AdminCustomerSellerStatusVendorType0
    from ..models.marketplace_payout_readiness import MarketplacePayoutReadiness


T = TypeVar("T", bound="AdminCustomerSellerStatus")


@_attrs_define
class AdminCustomerSellerStatus:
    """
    Attributes:
        is_seller (bool):
        vendor (AdminCustomerSellerStatusVendorType0 | None | Unset):
        verification_id (None | Unset | UUID):
        verification_state (MarketplaceVerificationState | None | Unset):
        payout (MarketplacePayoutReadiness | None | Unset):
    """

    is_seller: bool
    vendor: AdminCustomerSellerStatusVendorType0 | None | Unset = UNSET
    verification_id: None | Unset | UUID = UNSET
    verification_state: MarketplaceVerificationState | None | Unset = UNSET
    payout: MarketplacePayoutReadiness | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.admin_customer_seller_status_vendor_type_0 import AdminCustomerSellerStatusVendorType0  # noqa: PLC0415
        from ..models.marketplace_payout_readiness import MarketplacePayoutReadiness  # noqa: PLC0415

        is_seller = self.is_seller

        vendor: dict[str, Any] | None | Unset
        if isinstance(self.vendor, Unset):
            vendor = UNSET
        elif isinstance(self.vendor, AdminCustomerSellerStatusVendorType0):
            vendor = self.vendor.to_dict()
        else:
            vendor = self.vendor

        verification_id: None | str | Unset
        if isinstance(self.verification_id, Unset):
            verification_id = UNSET
        elif isinstance(self.verification_id, UUID):
            verification_id = str(self.verification_id)
        else:
            verification_id = self.verification_id

        verification_state: None | str | Unset
        if isinstance(self.verification_state, Unset):
            verification_state = UNSET
        elif isinstance(self.verification_state, MarketplaceVerificationState):
            verification_state = self.verification_state.value
        else:
            verification_state = self.verification_state

        payout: dict[str, Any] | None | Unset
        if isinstance(self.payout, Unset):
            payout = UNSET
        elif isinstance(self.payout, MarketplacePayoutReadiness):
            payout = self.payout.to_dict()
        else:
            payout = self.payout

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "is_seller": is_seller,
            }
        )
        if vendor is not UNSET:
            field_dict["vendor"] = vendor
        if verification_id is not UNSET:
            field_dict["verification_id"] = verification_id
        if verification_state is not UNSET:
            field_dict["verification_state"] = verification_state
        if payout is not UNSET:
            field_dict["payout"] = payout

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_customer_seller_status_vendor_type_0 import AdminCustomerSellerStatusVendorType0  # noqa: PLC0415
        from ..models.marketplace_payout_readiness import MarketplacePayoutReadiness  # noqa: PLC0415

        d = dict(src_dict)
        is_seller = d.pop("is_seller")

        def _parse_vendor(data: object) -> AdminCustomerSellerStatusVendorType0 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                vendor_type_0 = AdminCustomerSellerStatusVendorType0.from_dict(data)

                return vendor_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdminCustomerSellerStatusVendorType0 | None | Unset, data)

        vendor = _parse_vendor(d.pop("vendor", UNSET))

        def _parse_verification_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                verification_id_type_0 = UUID(data)

                return verification_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        verification_id = _parse_verification_id(d.pop("verification_id", UNSET))

        def _parse_verification_state(data: object) -> MarketplaceVerificationState | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                verification_state_type_1 = MarketplaceVerificationState(data)

                return verification_state_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(MarketplaceVerificationState | None | Unset, data)

        verification_state = _parse_verification_state(d.pop("verification_state", UNSET))

        def _parse_payout(data: object) -> MarketplacePayoutReadiness | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                payout_type_1 = MarketplacePayoutReadiness.from_dict(data)

                return payout_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(MarketplacePayoutReadiness | None | Unset, data)

        payout = _parse_payout(d.pop("payout", UNSET))

        admin_customer_seller_status = cls(
            is_seller=is_seller,
            vendor=vendor,
            verification_id=verification_id,
            verification_state=verification_state,
            payout=payout,
        )

        admin_customer_seller_status.additional_properties = d
        return admin_customer_seller_status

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
