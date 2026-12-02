from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.crypto_auto_renew_admin_overview_would_reach import CryptoAutoRenewAdminOverviewWouldReach
    from ..models.crypto_auto_renew_admin_payment import CryptoAutoRenewAdminPayment
    from ..models.crypto_auto_renew_admin_row import CryptoAutoRenewAdminRow
    from ..models.crypto_auto_renew_settings import CryptoAutoRenewSettings


T = TypeVar("T", bound="CryptoAutoRenewAdminOverview")


@_attrs_define
class CryptoAutoRenewAdminOverview:
    """
    Attributes:
        settings (CryptoAutoRenewSettings):
        would_reach (CryptoAutoRenewAdminOverviewWouldReach):
        total (int):
        items (list[CryptoAutoRenewAdminRow]):
        payments (list[CryptoAutoRenewAdminPayment]):
    """

    settings: CryptoAutoRenewSettings
    would_reach: CryptoAutoRenewAdminOverviewWouldReach
    total: int
    items: list[CryptoAutoRenewAdminRow]
    payments: list[CryptoAutoRenewAdminPayment]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        settings = self.settings.to_dict()

        would_reach = self.would_reach.to_dict()

        total = self.total

        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        payments = []
        for payments_item_data in self.payments:
            payments_item = payments_item_data.to_dict()
            payments.append(payments_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "settings": settings,
                "would_reach": would_reach,
                "total": total,
                "items": items,
                "payments": payments,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.crypto_auto_renew_admin_overview_would_reach import CryptoAutoRenewAdminOverviewWouldReach  # noqa: PLC0415
        from ..models.crypto_auto_renew_admin_payment import CryptoAutoRenewAdminPayment  # noqa: PLC0415
        from ..models.crypto_auto_renew_admin_row import CryptoAutoRenewAdminRow  # noqa: PLC0415
        from ..models.crypto_auto_renew_settings import CryptoAutoRenewSettings  # noqa: PLC0415

        d = dict(src_dict)
        settings = CryptoAutoRenewSettings.from_dict(d.pop("settings"))

        would_reach = CryptoAutoRenewAdminOverviewWouldReach.from_dict(d.pop("would_reach"))

        total = d.pop("total")

        items = []
        _items = d.pop("items")
        for items_item_data in _items:
            items_item = CryptoAutoRenewAdminRow.from_dict(items_item_data)

            items.append(items_item)

        payments = []
        _payments = d.pop("payments")
        for payments_item_data in _payments:
            payments_item = CryptoAutoRenewAdminPayment.from_dict(payments_item_data)

            payments.append(payments_item)

        crypto_auto_renew_admin_overview = cls(
            settings=settings,
            would_reach=would_reach,
            total=total,
            items=items,
            payments=payments,
        )

        crypto_auto_renew_admin_overview.additional_properties = d
        return crypto_auto_renew_admin_overview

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
