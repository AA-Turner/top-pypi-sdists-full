from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_offer_profile import AdsOfferProfile
    from ..models.ads_offer_profile_edit import AdsOfferProfileEdit


T = TypeVar("T", bound="AdsAccountConnectionOfferProfilesAdditionalProperty")


@_attrs_define
class AdsAccountConnectionOfferProfilesAdditionalProperty:
    """
    Attributes:
        auto (AdsOfferProfile | None):
        edit (AdsOfferProfileEdit | None):
        edited (bool):
    """

    auto: AdsOfferProfile | None
    edit: AdsOfferProfileEdit | None
    edited: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.ads_offer_profile import AdsOfferProfile  # noqa: PLC0415
        from ..models.ads_offer_profile_edit import AdsOfferProfileEdit  # noqa: PLC0415

        auto: dict[str, Any] | None
        if isinstance(self.auto, AdsOfferProfile):
            auto = self.auto.to_dict()
        else:
            auto = self.auto

        edit: dict[str, Any] | None
        if isinstance(self.edit, AdsOfferProfileEdit):
            edit = self.edit.to_dict()
        else:
            edit = self.edit

        edited = self.edited

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "auto": auto,
                "edit": edit,
                "edited": edited,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_offer_profile import AdsOfferProfile  # noqa: PLC0415
        from ..models.ads_offer_profile_edit import AdsOfferProfileEdit  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_auto(data: object) -> AdsOfferProfile | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                auto_type_1 = AdsOfferProfile.from_dict(data)

                return auto_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsOfferProfile | None, data)

        auto = _parse_auto(d.pop("auto"))

        def _parse_edit(data: object) -> AdsOfferProfileEdit | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                edit_type_1 = AdsOfferProfileEdit.from_dict(data)

                return edit_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsOfferProfileEdit | None, data)

        edit = _parse_edit(d.pop("edit"))

        edited = d.pop("edited")

        ads_account_connection_offer_profiles_additional_property = cls(
            auto=auto,
            edit=edit,
            edited=edited,
        )

        ads_account_connection_offer_profiles_additional_property.additional_properties = d
        return ads_account_connection_offer_profiles_additional_property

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
