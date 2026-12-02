from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.public_compute_add_on_prices_item import PublicComputeAddOnPricesItem


T = TypeVar("T", bound="PublicComputeAddOn")


@_attrs_define
class PublicComputeAddOn:
    """One machine add-on as the public site shows it (`listCatalogComputeAddOns`). Sell prices only, in every currency the
    row is stored in.

        Attributes:
            code (str): Stable key (`managed` is managed server care, `cloudlinux`, `plesk_web_pro` …).
            kind (str): The add-on family (`managed`, `software`, …).
            applies_at (str): When the add-on takes effect (at order or on a running machine).
            is_free (bool):
            included_backup_gb (int): Backup storage in GB the add-on includes on the machine holding it (`watch`, Server
                Watch: 50), read from the catalogue row; 0 when it includes none.
            prices (list[PublicComputeAddOnPricesItem]): The stored monthly price per currency, in minor units (CLAUDE.md
                §2.8).
    """

    code: str
    kind: str
    applies_at: str
    is_free: bool
    included_backup_gb: int
    prices: list[PublicComputeAddOnPricesItem]

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        kind = self.kind

        applies_at = self.applies_at

        is_free = self.is_free

        included_backup_gb = self.included_backup_gb

        prices = []
        for prices_item_data in self.prices:
            prices_item = prices_item_data.to_dict()
            prices.append(prices_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "code": code,
                "kind": kind,
                "applies_at": applies_at,
                "is_free": is_free,
                "included_backup_gb": included_backup_gb,
                "prices": prices,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.public_compute_add_on_prices_item import PublicComputeAddOnPricesItem  # noqa: PLC0415

        d = dict(src_dict)
        code = d.pop("code")

        kind = d.pop("kind")

        applies_at = d.pop("applies_at")

        is_free = d.pop("is_free")

        included_backup_gb = d.pop("included_backup_gb")

        prices = []
        _prices = d.pop("prices")
        for prices_item_data in _prices:
            prices_item = PublicComputeAddOnPricesItem.from_dict(prices_item_data)

            prices.append(prices_item)

        public_compute_add_on = cls(
            code=code,
            kind=kind,
            applies_at=applies_at,
            is_free=is_free,
            included_backup_gb=included_backup_gb,
            prices=prices,
        )

        return public_compute_add_on
