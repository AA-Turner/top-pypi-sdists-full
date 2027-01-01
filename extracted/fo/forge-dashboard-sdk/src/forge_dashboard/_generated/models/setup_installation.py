from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..types import UNSET, Unset






T = TypeVar("T", bound="SetupInstallation")



@_attrs_define
class SetupInstallation:
    """ 
        Attributes:
            id (int):
            account_login (str): The account or organization the App is installed on. It can be
                empty when `installationsUnavailable` is true, for an installation
                saved without its account name.
            saved (bool): Whether this server has saved the installation.
            suspended (bool): Whether GitHub has the installation suspended, as GitHub lists it
                on this read. When `installationsUnavailable` is true, it is what
                this server last stored.
            show_on_board (bool | Unset): Whether reads use this installation. Present only when `saved` is
                true. Set with `PUT /api/v1/settings/installations/{id}`.
     """

    id: int
    account_login: str
    saved: bool
    suspended: bool
    show_on_board: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        id = self.id

        account_login = self.account_login

        saved = self.saved

        suspended = self.suspended

        show_on_board = self.show_on_board


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "id": id,
            "accountLogin": account_login,
            "saved": saved,
            "suspended": suspended,
        })
        if show_on_board is not UNSET:
            field_dict["showOnBoard"] = show_on_board

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        account_login = d.pop("accountLogin")

        saved = d.pop("saved")

        suspended = d.pop("suspended")

        show_on_board = d.pop("showOnBoard", UNSET)

        setup_installation = cls(
            id=id,
            account_login=account_login,
            saved=saved,
            suspended=suspended,
            show_on_board=show_on_board,
        )


        setup_installation.additional_properties = d
        return setup_installation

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
