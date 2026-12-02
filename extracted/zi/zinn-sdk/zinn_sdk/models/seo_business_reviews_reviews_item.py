from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_business_reviews_reviews_item_rating import SeoBusinessReviewsReviewsItemRating
from ..types import UNSET, Unset

T = TypeVar("T", bound="SeoBusinessReviewsReviewsItem")


@_attrs_define
class SeoBusinessReviewsReviewsItem:
    """
    Attributes:
        id (str | Unset):
        author (str | Unset):
        rating (SeoBusinessReviewsReviewsItemRating | Unset):
        comment (str | Unset):
        created (str | Unset):
        reply (str | Unset):
        replied (str | Unset):
    """

    id: str | Unset = UNSET
    author: str | Unset = UNSET
    rating: SeoBusinessReviewsReviewsItemRating | Unset = UNSET
    comment: str | Unset = UNSET
    created: str | Unset = UNSET
    reply: str | Unset = UNSET
    replied: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        author = self.author

        rating: str | Unset = UNSET
        if not isinstance(self.rating, Unset):
            rating = self.rating.value

        comment = self.comment

        created = self.created

        reply = self.reply

        replied = self.replied

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if id is not UNSET:
            field_dict["id"] = id
        if author is not UNSET:
            field_dict["author"] = author
        if rating is not UNSET:
            field_dict["rating"] = rating
        if comment is not UNSET:
            field_dict["comment"] = comment
        if created is not UNSET:
            field_dict["created"] = created
        if reply is not UNSET:
            field_dict["reply"] = reply
        if replied is not UNSET:
            field_dict["replied"] = replied

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id", UNSET)

        author = d.pop("author", UNSET)

        _rating = d.pop("rating", UNSET)
        rating: SeoBusinessReviewsReviewsItemRating | Unset
        if isinstance(_rating, Unset):
            rating = UNSET
        else:
            rating = SeoBusinessReviewsReviewsItemRating(_rating)

        comment = d.pop("comment", UNSET)

        created = d.pop("created", UNSET)

        reply = d.pop("reply", UNSET)

        replied = d.pop("replied", UNSET)

        seo_business_reviews_reviews_item = cls(
            id=id,
            author=author,
            rating=rating,
            comment=comment,
            created=created,
            reply=reply,
            replied=replied,
        )

        seo_business_reviews_reviews_item.additional_properties = d
        return seo_business_reviews_reviews_item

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
