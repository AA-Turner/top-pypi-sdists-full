from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.get_marketplace_listing_nda_response_200_nda_type_0 import GetMarketplaceListingNdaResponse200NdaType0


T = TypeVar("T", bound="GetMarketplaceListingNdaResponse200")


@_attrs_define
class GetMarketplaceListingNdaResponse200:
    """
    Attributes:
        required (bool):
        hide_identity (bool):
        signed (bool):
        own_listing (bool):
        nda (GetMarketplaceListingNdaResponse200NdaType0 | None):
    """

    required: bool
    hide_identity: bool
    signed: bool
    own_listing: bool
    nda: GetMarketplaceListingNdaResponse200NdaType0 | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.get_marketplace_listing_nda_response_200_nda_type_0 import (
            GetMarketplaceListingNdaResponse200NdaType0,  # noqa: PLC0415
        )

        required = self.required

        hide_identity = self.hide_identity

        signed = self.signed

        own_listing = self.own_listing

        nda: dict[str, Any] | None
        if isinstance(self.nda, GetMarketplaceListingNdaResponse200NdaType0):
            nda = self.nda.to_dict()
        else:
            nda = self.nda

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "required": required,
                "hide_identity": hide_identity,
                "signed": signed,
                "own_listing": own_listing,
                "nda": nda,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.get_marketplace_listing_nda_response_200_nda_type_0 import (
            GetMarketplaceListingNdaResponse200NdaType0,  # noqa: PLC0415
        )

        d = dict(src_dict)
        required = d.pop("required")

        hide_identity = d.pop("hide_identity")

        signed = d.pop("signed")

        own_listing = d.pop("own_listing")

        def _parse_nda(data: object) -> GetMarketplaceListingNdaResponse200NdaType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                nda_type_0 = GetMarketplaceListingNdaResponse200NdaType0.from_dict(data)

                return nda_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(GetMarketplaceListingNdaResponse200NdaType0 | None, data)

        nda = _parse_nda(d.pop("nda"))

        get_marketplace_listing_nda_response_200 = cls(
            required=required,
            hide_identity=hide_identity,
            signed=signed,
            own_listing=own_listing,
            nda=nda,
        )

        get_marketplace_listing_nda_response_200.additional_properties = d
        return get_marketplace_listing_nda_response_200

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
