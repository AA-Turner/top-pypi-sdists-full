from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.transfer_access_method import TransferAccessMethod
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.transfer_platform_catalogue_addons_item import TransferPlatformCatalogueAddonsItem
    from ..models.transfer_platform_catalogue_aftercare_item import TransferPlatformCatalogueAftercareItem
    from ..models.transfer_platform_catalogue_minimum_prices_minor import TransferPlatformCatalogueMinimumPricesMinor
    from ..models.transfer_platform_group import TransferPlatformGroup


T = TypeVar("T", bound="TransferPlatformCatalogue")


@_attrs_define
class TransferPlatformCatalogue:
    """
    Attributes:
        sources (list[TransferPlatformGroup]):
        targets (list[TransferPlatformGroup]):
        addons (list[TransferPlatformCatalogueAddonsItem]):
        aftercare (list[TransferPlatformCatalogueAftercareItem]):
        access_methods (list[TransferAccessMethod]):
        minimum_price_minor (int): The lowest price any move is sold at ("from"), in `currency`.
        currency (str):
        minimum_prices_minor (TransferPlatformCatalogueMinimumPricesMinor | Unset): The minimum in every currency the
            engine sells in (ISO code -> integer minor units, USD included), each the figure checkout charges. A currency
            with no stored FX rate is absent, never filled with the USD figure.
    """

    sources: list[TransferPlatformGroup]
    targets: list[TransferPlatformGroup]
    addons: list[TransferPlatformCatalogueAddonsItem]
    aftercare: list[TransferPlatformCatalogueAftercareItem]
    access_methods: list[TransferAccessMethod]
    minimum_price_minor: int
    currency: str
    minimum_prices_minor: TransferPlatformCatalogueMinimumPricesMinor | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        sources = []
        for sources_item_data in self.sources:
            sources_item = sources_item_data.to_dict()
            sources.append(sources_item)

        targets = []
        for targets_item_data in self.targets:
            targets_item = targets_item_data.to_dict()
            targets.append(targets_item)

        addons = []
        for addons_item_data in self.addons:
            addons_item = addons_item_data.to_dict()
            addons.append(addons_item)

        aftercare = []
        for aftercare_item_data in self.aftercare:
            aftercare_item = aftercare_item_data.to_dict()
            aftercare.append(aftercare_item)

        access_methods = []
        for access_methods_item_data in self.access_methods:
            access_methods_item = access_methods_item_data.value
            access_methods.append(access_methods_item)

        minimum_price_minor = self.minimum_price_minor

        currency = self.currency

        minimum_prices_minor: dict[str, Any] | Unset = UNSET
        if not isinstance(self.minimum_prices_minor, Unset):
            minimum_prices_minor = self.minimum_prices_minor.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "sources": sources,
                "targets": targets,
                "addons": addons,
                "aftercare": aftercare,
                "access_methods": access_methods,
                "minimum_price_minor": minimum_price_minor,
                "currency": currency,
            }
        )
        if minimum_prices_minor is not UNSET:
            field_dict["minimum_prices_minor"] = minimum_prices_minor

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.transfer_platform_catalogue_addons_item import TransferPlatformCatalogueAddonsItem  # noqa: PLC0415
        from ..models.transfer_platform_catalogue_aftercare_item import TransferPlatformCatalogueAftercareItem  # noqa: PLC0415
        from ..models.transfer_platform_catalogue_minimum_prices_minor import (
            TransferPlatformCatalogueMinimumPricesMinor,  # noqa: PLC0415
        )
        from ..models.transfer_platform_group import TransferPlatformGroup  # noqa: PLC0415

        d = dict(src_dict)
        sources = []
        _sources = d.pop("sources")
        for sources_item_data in _sources:
            sources_item = TransferPlatformGroup.from_dict(sources_item_data)

            sources.append(sources_item)

        targets = []
        _targets = d.pop("targets")
        for targets_item_data in _targets:
            targets_item = TransferPlatformGroup.from_dict(targets_item_data)

            targets.append(targets_item)

        addons = []
        _addons = d.pop("addons")
        for addons_item_data in _addons:
            addons_item = TransferPlatformCatalogueAddonsItem.from_dict(addons_item_data)

            addons.append(addons_item)

        aftercare = []
        _aftercare = d.pop("aftercare")
        for aftercare_item_data in _aftercare:
            aftercare_item = TransferPlatformCatalogueAftercareItem.from_dict(aftercare_item_data)

            aftercare.append(aftercare_item)

        access_methods = []
        _access_methods = d.pop("access_methods")
        for access_methods_item_data in _access_methods:
            access_methods_item = TransferAccessMethod(access_methods_item_data)

            access_methods.append(access_methods_item)

        minimum_price_minor = d.pop("minimum_price_minor")

        currency = d.pop("currency")

        _minimum_prices_minor = d.pop("minimum_prices_minor", UNSET)
        minimum_prices_minor: TransferPlatformCatalogueMinimumPricesMinor | Unset
        if isinstance(_minimum_prices_minor, Unset):
            minimum_prices_minor = UNSET
        else:
            minimum_prices_minor = TransferPlatformCatalogueMinimumPricesMinor.from_dict(_minimum_prices_minor)

        transfer_platform_catalogue = cls(
            sources=sources,
            targets=targets,
            addons=addons,
            aftercare=aftercare,
            access_methods=access_methods,
            minimum_price_minor=minimum_price_minor,
            currency=currency,
            minimum_prices_minor=minimum_prices_minor,
        )

        transfer_platform_catalogue.additional_properties = d
        return transfer_platform_catalogue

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
