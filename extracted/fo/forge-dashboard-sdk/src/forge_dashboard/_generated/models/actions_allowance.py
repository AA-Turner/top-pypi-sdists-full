from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from typing import cast

if TYPE_CHECKING:
  from ..models.actions_allowance_account import ActionsAllowanceAccount





T = TypeVar("T", bound="ActionsAllowance")



@_attrs_define
class ActionsAllowance:
    """ 
        Attributes:
            month (str): The calendar month in UTC, as `2026-03`.
            accounts (list[ActionsAllowanceAccount]):
     """

    month: str
    accounts: list[ActionsAllowanceAccount]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        from ..models.actions_allowance_account import ActionsAllowanceAccount # noqa: PLC0415
        month = self.month

        accounts = []
        for accounts_item_data in self.accounts:
            accounts_item = accounts_item_data.to_dict()
            accounts.append(accounts_item)




        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "month": month,
            "accounts": accounts,
        })

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.actions_allowance_account import ActionsAllowanceAccount # noqa: PLC0415
        d = dict(src_dict)
        month = d.pop("month")

        accounts = []
        _accounts = d.pop("accounts")
        for accounts_item_data in (_accounts):
            accounts_item = ActionsAllowanceAccount.from_dict(accounts_item_data)



            accounts.append(accounts_item)


        actions_allowance = cls(
            month=month,
            accounts=accounts,
        )


        actions_allowance.additional_properties = d
        return actions_allowance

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
