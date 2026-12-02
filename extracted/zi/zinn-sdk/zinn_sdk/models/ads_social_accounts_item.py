from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_social_accounts_item_platform import AdsSocialAccountsItemPlatform

if TYPE_CHECKING:
    from ..models.ads_social_accounts_item_levers_item import AdsSocialAccountsItemLeversItem
    from ..models.ads_social_accounts_item_review_type_0 import AdsSocialAccountsItemReviewType0


T = TypeVar("T", bound="AdsSocialAccountsItem")


@_attrs_define
class AdsSocialAccountsItem:
    """
    Attributes:
        connection_id (UUID):
        platform (AdsSocialAccountsItemPlatform):
        label (str):
        currency (str):
        levers (list[AdsSocialAccountsItemLeversItem]):
        review (AdsSocialAccountsItemReviewType0 | None):
        pending (int):
    """

    connection_id: UUID
    platform: AdsSocialAccountsItemPlatform
    label: str
    currency: str
    levers: list[AdsSocialAccountsItemLeversItem]
    review: AdsSocialAccountsItemReviewType0 | None
    pending: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.ads_social_accounts_item_review_type_0 import AdsSocialAccountsItemReviewType0  # noqa: PLC0415

        connection_id = str(self.connection_id)

        platform = self.platform.value

        label = self.label

        currency = self.currency

        levers = []
        for levers_item_data in self.levers:
            levers_item = levers_item_data.to_dict()
            levers.append(levers_item)

        review: dict[str, Any] | None
        if isinstance(self.review, AdsSocialAccountsItemReviewType0):
            review = self.review.to_dict()
        else:
            review = self.review

        pending = self.pending

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "connection_id": connection_id,
                "platform": platform,
                "label": label,
                "currency": currency,
                "levers": levers,
                "review": review,
                "pending": pending,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_social_accounts_item_levers_item import AdsSocialAccountsItemLeversItem  # noqa: PLC0415
        from ..models.ads_social_accounts_item_review_type_0 import AdsSocialAccountsItemReviewType0  # noqa: PLC0415

        d = dict(src_dict)
        connection_id = UUID(d.pop("connection_id"))

        platform = AdsSocialAccountsItemPlatform(d.pop("platform"))

        label = d.pop("label")

        currency = d.pop("currency")

        levers = []
        _levers = d.pop("levers")
        for levers_item_data in _levers:
            levers_item = AdsSocialAccountsItemLeversItem.from_dict(levers_item_data)

            levers.append(levers_item)

        def _parse_review(data: object) -> AdsSocialAccountsItemReviewType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                review_type_0 = AdsSocialAccountsItemReviewType0.from_dict(data)

                return review_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsSocialAccountsItemReviewType0 | None, data)

        review = _parse_review(d.pop("review"))

        pending = d.pop("pending")

        ads_social_accounts_item = cls(
            connection_id=connection_id,
            platform=platform,
            label=label,
            currency=currency,
            levers=levers,
            review=review,
            pending=pending,
        )

        ads_social_accounts_item.additional_properties = d
        return ads_social_accounts_item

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
