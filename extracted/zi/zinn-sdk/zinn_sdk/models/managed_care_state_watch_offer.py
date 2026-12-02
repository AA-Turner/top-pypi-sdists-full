from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="ManagedCareStateWatchOffer")


@_attrs_define
class ManagedCareStateWatchOffer:
    """SERVERWATCH: the Server Watch add-on as offered for this machine — the LIVE `watch` catalogue row in the billed
    currency. `orderable` is false while it is off sale (`enabled=false`) or not priced in that currency; buy it with
    `buyComputeServerAddOn` (`code: watch`).

        Attributes:
            code (str):
            price_minor (int | None): Live price in minor units; null when not orderable.
            currency (str):
            orderable (bool):
            included_backup_gb (int):
    """

    code: str
    price_minor: int | None
    currency: str
    orderable: bool
    included_backup_gb: int

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        price_minor: int | None
        price_minor = self.price_minor

        currency = self.currency

        orderable = self.orderable

        included_backup_gb = self.included_backup_gb

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "code": code,
                "price_minor": price_minor,
                "currency": currency,
                "orderable": orderable,
                "included_backup_gb": included_backup_gb,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        def _parse_price_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        price_minor = _parse_price_minor(d.pop("price_minor"))

        currency = d.pop("currency")

        orderable = d.pop("orderable")

        included_backup_gb = d.pop("included_backup_gb")

        managed_care_state_watch_offer = cls(
            code=code,
            price_minor=price_minor,
            currency=currency,
            orderable=orderable,
            included_backup_gb=included_backup_gb,
        )

        return managed_care_state_watch_offer
