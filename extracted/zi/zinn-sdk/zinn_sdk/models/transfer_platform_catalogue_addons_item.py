from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.transfer_addon_code import TransferAddonCode
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.transfer_platform_catalogue_addons_item_only_pairs_type_0 import (
        TransferPlatformCatalogueAddonsItemOnlyPairsType0,
    )
    from ..models.transfer_platform_catalogue_addons_item_unavailable_pairs import (
        TransferPlatformCatalogueAddonsItemUnavailablePairs,
    )


T = TypeVar("T", bound="TransferPlatformCatalogueAddonsItem")


@_attrs_define
class TransferPlatformCatalogueAddonsItem:
    """
    Attributes:
        code (TransferAddonCode): `seo_urls` keeps product and category URLs and 301-redirects every old URL;
            `preserve_order_ids` keeps order numbers; `content_images` moves images inside descriptions;
            `customer_passwords` lets customers keep logging in with their password.
        default (bool): Pre-ticked on a new quote.
        unavailable_from (list[str]): Source platforms this add-on cannot be delivered from. Do not offer it for them; a
            quote that asks for it anyway is priced without it.
        unavailable_pairs (TransferPlatformCatalogueAddonsItemUnavailablePairs | Unset): Target platform to the source
            platforms this add-on is not offered from on that target. Same rule as unavailable_from, for single moves.
        only_pairs (None | TransferPlatformCatalogueAddonsItemOnlyPairsType0 | Unset): When set, the add-on is offered
            only on these moves (target platform to its source platforms) and on no other. Null means no such limit.
    """

    code: TransferAddonCode
    default: bool
    unavailable_from: list[str]
    unavailable_pairs: TransferPlatformCatalogueAddonsItemUnavailablePairs | Unset = UNSET
    only_pairs: None | TransferPlatformCatalogueAddonsItemOnlyPairsType0 | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.transfer_platform_catalogue_addons_item_only_pairs_type_0 import (
            TransferPlatformCatalogueAddonsItemOnlyPairsType0,  # noqa: PLC0415
        )

        code = self.code.value

        default = self.default

        unavailable_from = self.unavailable_from

        unavailable_pairs: dict[str, Any] | Unset = UNSET
        if not isinstance(self.unavailable_pairs, Unset):
            unavailable_pairs = self.unavailable_pairs.to_dict()

        only_pairs: dict[str, Any] | None | Unset
        if isinstance(self.only_pairs, Unset):
            only_pairs = UNSET
        elif isinstance(self.only_pairs, TransferPlatformCatalogueAddonsItemOnlyPairsType0):
            only_pairs = self.only_pairs.to_dict()
        else:
            only_pairs = self.only_pairs

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "default": default,
                "unavailable_from": unavailable_from,
            }
        )
        if unavailable_pairs is not UNSET:
            field_dict["unavailable_pairs"] = unavailable_pairs
        if only_pairs is not UNSET:
            field_dict["only_pairs"] = only_pairs

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.transfer_platform_catalogue_addons_item_only_pairs_type_0 import (
            TransferPlatformCatalogueAddonsItemOnlyPairsType0,  # noqa: PLC0415
        )
        from ..models.transfer_platform_catalogue_addons_item_unavailable_pairs import (
            TransferPlatformCatalogueAddonsItemUnavailablePairs,  # noqa: PLC0415
        )

        d = dict(src_dict)
        code = TransferAddonCode(d.pop("code"))

        default = d.pop("default")

        unavailable_from = cast(list[str], d.pop("unavailable_from"))

        _unavailable_pairs = d.pop("unavailable_pairs", UNSET)
        unavailable_pairs: TransferPlatformCatalogueAddonsItemUnavailablePairs | Unset
        if isinstance(_unavailable_pairs, Unset):
            unavailable_pairs = UNSET
        else:
            unavailable_pairs = TransferPlatformCatalogueAddonsItemUnavailablePairs.from_dict(_unavailable_pairs)

        def _parse_only_pairs(data: object) -> None | TransferPlatformCatalogueAddonsItemOnlyPairsType0 | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                only_pairs_type_0 = TransferPlatformCatalogueAddonsItemOnlyPairsType0.from_dict(data)

                return only_pairs_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | TransferPlatformCatalogueAddonsItemOnlyPairsType0 | Unset, data)

        only_pairs = _parse_only_pairs(d.pop("only_pairs", UNSET))

        transfer_platform_catalogue_addons_item = cls(
            code=code,
            default=default,
            unavailable_from=unavailable_from,
            unavailable_pairs=unavailable_pairs,
            only_pairs=only_pairs,
        )

        transfer_platform_catalogue_addons_item.additional_properties = d
        return transfer_platform_catalogue_addons_item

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
