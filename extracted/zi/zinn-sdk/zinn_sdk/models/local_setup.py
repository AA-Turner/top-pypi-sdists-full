from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.local_business import LocalBusiness
    from ..models.local_keyword import LocalKeyword
    from ..models.local_place import LocalPlace


T = TypeVar("T", bound="LocalSetup")


@_attrs_define
class LocalSetup:
    """
    Attributes:
        places (list[LocalPlace]):
        keywords (list[LocalKeyword]):
        business (LocalBusiness | Unset):
    """

    places: list[LocalPlace]
    keywords: list[LocalKeyword]
    business: LocalBusiness | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        places = []
        for places_item_data in self.places:
            places_item = places_item_data.to_dict()
            places.append(places_item)

        keywords = []
        for keywords_item_data in self.keywords:
            keywords_item = keywords_item_data.to_dict()
            keywords.append(keywords_item)

        business: dict[str, Any] | Unset = UNSET
        if not isinstance(self.business, Unset):
            business = self.business.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "places": places,
                "keywords": keywords,
            }
        )
        if business is not UNSET:
            field_dict["business"] = business

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.local_business import LocalBusiness  # noqa: PLC0415
        from ..models.local_keyword import LocalKeyword  # noqa: PLC0415
        from ..models.local_place import LocalPlace  # noqa: PLC0415

        d = dict(src_dict)
        places = []
        _places = d.pop("places")
        for places_item_data in _places:
            places_item = LocalPlace.from_dict(places_item_data)

            places.append(places_item)

        keywords = []
        _keywords = d.pop("keywords")
        for keywords_item_data in _keywords:
            keywords_item = LocalKeyword.from_dict(keywords_item_data)

            keywords.append(keywords_item)

        _business = d.pop("business", UNSET)
        business: LocalBusiness | Unset
        if isinstance(_business, Unset):
            business = UNSET
        else:
            business = LocalBusiness.from_dict(_business)

        local_setup = cls(
            places=places,
            keywords=keywords,
            business=business,
        )

        local_setup.additional_properties = d
        return local_setup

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
