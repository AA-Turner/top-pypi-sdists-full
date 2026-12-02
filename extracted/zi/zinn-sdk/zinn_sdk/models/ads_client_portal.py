from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_client_portal_brand import AdsClientPortalBrand
    from ..models.ads_client_portal_change import AdsClientPortalChange


T = TypeVar("T", bound="AdsClientPortal")


@_attrs_define
class AdsClientPortal:
    """
    Attributes:
        brand (AdsClientPortalBrand): The brand the client org renders under — the agency's, when it has one.
        expires_at (datetime.datetime):
        pending (list[AdsClientPortalChange]):
        decided (list[AdsClientPortalChange]): What this link decided in the last 30 days.
    """

    brand: AdsClientPortalBrand
    expires_at: datetime.datetime
    pending: list[AdsClientPortalChange]
    decided: list[AdsClientPortalChange]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        brand = self.brand.to_dict()

        expires_at = self.expires_at.isoformat()

        pending = []
        for pending_item_data in self.pending:
            pending_item = pending_item_data.to_dict()
            pending.append(pending_item)

        decided = []
        for decided_item_data in self.decided:
            decided_item = decided_item_data.to_dict()
            decided.append(decided_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "brand": brand,
                "expires_at": expires_at,
                "pending": pending,
                "decided": decided,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_client_portal_brand import AdsClientPortalBrand  # noqa: PLC0415
        from ..models.ads_client_portal_change import AdsClientPortalChange  # noqa: PLC0415

        d = dict(src_dict)
        brand = AdsClientPortalBrand.from_dict(d.pop("brand"))

        expires_at = datetime.datetime.fromisoformat(d.pop("expires_at"))

        pending = []
        _pending = d.pop("pending")
        for pending_item_data in _pending:
            pending_item = AdsClientPortalChange.from_dict(pending_item_data)

            pending.append(pending_item)

        decided = []
        _decided = d.pop("decided")
        for decided_item_data in _decided:
            decided_item = AdsClientPortalChange.from_dict(decided_item_data)

            decided.append(decided_item)

        ads_client_portal = cls(
            brand=brand,
            expires_at=expires_at,
            pending=pending,
            decided=decided,
        )

        ads_client_portal.additional_properties = d
        return ads_client_portal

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
