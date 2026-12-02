from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.seo_business_reviews_reviews_item import SeoBusinessReviewsReviewsItem


T = TypeVar("T", bound="SeoBusinessReviews")


@_attrs_define
class SeoBusinessReviews:
    """
    Attributes:
        location (str):
        reviews (list[SeoBusinessReviewsReviewsItem]):
        average (float):
        total (int):
        next_ (str):
    """

    location: str
    reviews: list[SeoBusinessReviewsReviewsItem]
    average: float
    total: int
    next_: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        location = self.location

        reviews = []
        for reviews_item_data in self.reviews:
            reviews_item = reviews_item_data.to_dict()
            reviews.append(reviews_item)

        average = self.average

        total = self.total

        next_ = self.next_

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "location": location,
                "reviews": reviews,
                "average": average,
                "total": total,
                "next": next_,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_business_reviews_reviews_item import SeoBusinessReviewsReviewsItem  # noqa: PLC0415

        d = dict(src_dict)
        location = d.pop("location")

        reviews = []
        _reviews = d.pop("reviews")
        for reviews_item_data in _reviews:
            reviews_item = SeoBusinessReviewsReviewsItem.from_dict(reviews_item_data)

            reviews.append(reviews_item)

        average = d.pop("average")

        total = d.pop("total")

        next_ = d.pop("next")

        seo_business_reviews = cls(
            location=location,
            reviews=reviews,
            average=average,
            total=total,
            next_=next_,
        )

        seo_business_reviews.additional_properties = d
        return seo_business_reviews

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
