from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.get_public_social_approval_page_response_200_brand import GetPublicSocialApprovalPageResponse200Brand
    from ..models.social_approval_post import SocialApprovalPost


T = TypeVar("T", bound="GetPublicSocialApprovalPageResponse200")


@_attrs_define
class GetPublicSocialApprovalPageResponse200:
    """
    Attributes:
        brand (GetPublicSocialApprovalPageResponse200Brand):
        expires_at (datetime.datetime):
        pending (list[SocialApprovalPost]):
    """

    brand: GetPublicSocialApprovalPageResponse200Brand
    expires_at: datetime.datetime
    pending: list[SocialApprovalPost]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        brand = self.brand.to_dict()

        expires_at = self.expires_at.isoformat()

        pending = []
        for pending_item_data in self.pending:
            pending_item = pending_item_data.to_dict()
            pending.append(pending_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "brand": brand,
                "expires_at": expires_at,
                "pending": pending,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.get_public_social_approval_page_response_200_brand import (
            GetPublicSocialApprovalPageResponse200Brand,  # noqa: PLC0415
        )
        from ..models.social_approval_post import SocialApprovalPost  # noqa: PLC0415

        d = dict(src_dict)
        brand = GetPublicSocialApprovalPageResponse200Brand.from_dict(d.pop("brand"))

        expires_at = datetime.datetime.fromisoformat(d.pop("expires_at"))

        pending = []
        _pending = d.pop("pending")
        for pending_item_data in _pending:
            pending_item = SocialApprovalPost.from_dict(pending_item_data)

            pending.append(pending_item)

        get_public_social_approval_page_response_200 = cls(
            brand=brand,
            expires_at=expires_at,
            pending=pending,
        )

        get_public_social_approval_page_response_200.additional_properties = d
        return get_public_social_approval_page_response_200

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
