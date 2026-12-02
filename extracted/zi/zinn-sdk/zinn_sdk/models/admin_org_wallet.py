from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.client_wallet_top_up import ClientWalletTopUp
    from ..models.wallet_purse import WalletPurse
    from ..models.wallet_settings import WalletSettings


T = TypeVar("T", bound="AdminOrgWallet")


@_attrs_define
class AdminOrgWallet:
    """The staff view of one customer's credit wallet. Read-only.

    Attributes:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        currency (str):
        purses (list[WalletPurse]):
        top_ups (list[ClientWalletTopUp]): Newest first. Each carries the four money figures, so a support agent can
            answer "I paid 100 and only got 97.40" from the row rather than from the gateway.
        settings (WalletSettings): A customer's own low-balance warning and standing top-up instruction.
    """

    org_id: UUID
    currency: str
    purses: list[WalletPurse]
    top_ups: list[ClientWalletTopUp]
    settings: WalletSettings
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        org_id = str(self.org_id)

        currency = self.currency

        purses = []
        for purses_item_data in self.purses:
            purses_item = purses_item_data.to_dict()
            purses.append(purses_item)

        top_ups = []
        for top_ups_item_data in self.top_ups:
            top_ups_item = top_ups_item_data.to_dict()
            top_ups.append(top_ups_item)

        settings = self.settings.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "org_id": org_id,
                "currency": currency,
                "purses": purses,
                "top_ups": top_ups,
                "settings": settings,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.client_wallet_top_up import ClientWalletTopUp  # noqa: PLC0415
        from ..models.wallet_purse import WalletPurse  # noqa: PLC0415
        from ..models.wallet_settings import WalletSettings  # noqa: PLC0415

        d = dict(src_dict)
        org_id = UUID(d.pop("org_id"))

        currency = d.pop("currency")

        purses = []
        _purses = d.pop("purses")
        for purses_item_data in _purses:
            purses_item = WalletPurse.from_dict(purses_item_data)

            purses.append(purses_item)

        top_ups = []
        _top_ups = d.pop("top_ups")
        for top_ups_item_data in _top_ups:
            top_ups_item = ClientWalletTopUp.from_dict(top_ups_item_data)

            top_ups.append(top_ups_item)

        settings = WalletSettings.from_dict(d.pop("settings"))

        admin_org_wallet = cls(
            org_id=org_id,
            currency=currency,
            purses=purses,
            top_ups=top_ups,
            settings=settings,
        )

        admin_org_wallet.additional_properties = d
        return admin_org_wallet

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
