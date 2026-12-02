from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.marketplace_own_freelancer_profile_profile_type_1 import MarketplaceOwnFreelancerProfileProfileType1


T = TypeVar("T", bound="MarketplaceOwnFreelancerProfile")


@_attrs_define
class MarketplaceOwnFreelancerProfile:
    """
    Attributes:
        exists (bool):
        profile (MarketplaceOwnFreelancerProfileProfileType1 | None):
    """

    exists: bool
    profile: MarketplaceOwnFreelancerProfileProfileType1 | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.marketplace_own_freelancer_profile_profile_type_1 import (
            MarketplaceOwnFreelancerProfileProfileType1,  # noqa: PLC0415
        )

        exists = self.exists

        profile: dict[str, Any] | None
        if isinstance(self.profile, MarketplaceOwnFreelancerProfileProfileType1):
            profile = self.profile.to_dict()
        else:
            profile = self.profile

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "exists": exists,
                "profile": profile,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_own_freelancer_profile_profile_type_1 import (
            MarketplaceOwnFreelancerProfileProfileType1,  # noqa: PLC0415
        )

        d = dict(src_dict)
        exists = d.pop("exists")

        def _parse_profile(data: object) -> MarketplaceOwnFreelancerProfileProfileType1 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                profile_type_1 = MarketplaceOwnFreelancerProfileProfileType1.from_dict(data)

                return profile_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(MarketplaceOwnFreelancerProfileProfileType1 | None, data)

        profile = _parse_profile(d.pop("profile"))

        marketplace_own_freelancer_profile = cls(
            exists=exists,
            profile=profile,
        )

        marketplace_own_freelancer_profile.additional_properties = d
        return marketplace_own_freelancer_profile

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
