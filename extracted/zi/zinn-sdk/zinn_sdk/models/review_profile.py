from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.review_profile_platform import ReviewProfilePlatform
from ..types import UNSET, Unset

T = TypeVar("T", bound="ReviewProfile")


@_attrs_define
class ReviewProfile:
    """One business's identity on one review platform. `profile_id` is that platform's own identifier — a `place_id`, a
    domain, a `url_path` — and is opaque.

        Attributes:
            platform (ReviewProfilePlatform):
            profile_id (str):
            name (str | Unset):
            address (str | Unset):
            url (str | Unset):
    """

    platform: ReviewProfilePlatform
    profile_id: str
    name: str | Unset = UNSET
    address: str | Unset = UNSET
    url: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        platform = self.platform.value

        profile_id = self.profile_id

        name = self.name

        address = self.address

        url = self.url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "platform": platform,
                "profile_id": profile_id,
            }
        )
        if name is not UNSET:
            field_dict["name"] = name
        if address is not UNSET:
            field_dict["address"] = address
        if url is not UNSET:
            field_dict["url"] = url

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        platform = ReviewProfilePlatform(d.pop("platform"))

        profile_id = d.pop("profile_id")

        name = d.pop("name", UNSET)

        address = d.pop("address", UNSET)

        url = d.pop("url", UNSET)

        review_profile = cls(
            platform=platform,
            profile_id=profile_id,
            name=name,
            address=address,
            url=url,
        )

        review_profile.additional_properties = d
        return review_profile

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
