from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.pbs_library_account import PbsLibraryAccount


T = TypeVar("T", bound="PbsLibrarySession")


@_attrs_define
class PbsLibrarySession:
    """
    Attributes:
        token (str): `zpl_…`, shown once.
        expires_at (datetime.datetime):
        account (PbsLibraryAccount):
    """

    token: str
    expires_at: datetime.datetime
    account: PbsLibraryAccount
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        token = self.token

        expires_at = self.expires_at.isoformat()

        account = self.account.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "token": token,
                "expires_at": expires_at,
                "account": account,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.pbs_library_account import PbsLibraryAccount  # noqa: PLC0415

        d = dict(src_dict)
        token = d.pop("token")

        expires_at = datetime.datetime.fromisoformat(d.pop("expires_at"))

        account = PbsLibraryAccount.from_dict(d.pop("account"))

        pbs_library_session = cls(
            token=token,
            expires_at=expires_at,
            account=account,
        )

        pbs_library_session.additional_properties = d
        return pbs_library_session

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
