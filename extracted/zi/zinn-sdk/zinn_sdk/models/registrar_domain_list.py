from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.registrar_account import RegistrarAccount
    from ..models.registrar_domain import RegistrarDomain


T = TypeVar("T", bound="RegistrarDomainList")


@_attrs_define
class RegistrarDomainList:
    """
    Attributes:
        items (list[RegistrarDomain]):
        total (int): How many domains match **before** the page limit. ⛔ Compare it with `items.length` before telling a
            customer this is all of them.
        accounts (list[RegistrarAccount]): The linked accounts these domains came from — served here because an account
            with zero domains is a state the screen must render and a domain list cannot express.
    """

    items: list[RegistrarDomain]
    total: int
    accounts: list[RegistrarAccount]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        total = self.total

        accounts = []
        for accounts_item_data in self.accounts:
            accounts_item = accounts_item_data.to_dict()
            accounts.append(accounts_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "items": items,
                "total": total,
                "accounts": accounts,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.registrar_account import RegistrarAccount  # noqa: PLC0415
        from ..models.registrar_domain import RegistrarDomain  # noqa: PLC0415

        d = dict(src_dict)
        items = []
        _items = d.pop("items")
        for items_item_data in _items:
            items_item = RegistrarDomain.from_dict(items_item_data)

            items.append(items_item)

        total = d.pop("total")

        accounts = []
        _accounts = d.pop("accounts")
        for accounts_item_data in _accounts:
            accounts_item = RegistrarAccount.from_dict(accounts_item_data)

            accounts.append(accounts_item)

        registrar_domain_list = cls(
            items=items,
            total=total,
            accounts=accounts,
        )

        registrar_domain_list.additional_properties = d
        return registrar_domain_list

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
