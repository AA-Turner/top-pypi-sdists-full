from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.testing_account_mode import TestingAccountMode
from ..types import UNSET, Unset

T = TypeVar("T", bound="TestingRequestCreate")


@_attrs_define
class TestingRequestCreate:
    """Exactly one of site_id and app_id.

    Attributes:
        site_id (UUID | Unset):
        app_id (UUID | Unset):
        account_mode (TestingAccountMode | Unset): Whether testers need an account: `none`, they sign up and make their
            own (`own_signup`), or the customer gives test logins on the order page of Zinn Hub® (`given`). Never send a
            login here.
    """

    site_id: UUID | Unset = UNSET
    app_id: UUID | Unset = UNSET
    account_mode: TestingAccountMode | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id: str | Unset = UNSET
        if not isinstance(self.site_id, Unset):
            site_id = str(self.site_id)

        app_id: str | Unset = UNSET
        if not isinstance(self.app_id, Unset):
            app_id = str(self.app_id)

        account_mode: str | Unset = UNSET
        if not isinstance(self.account_mode, Unset):
            account_mode = self.account_mode.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if site_id is not UNSET:
            field_dict["site_id"] = site_id
        if app_id is not UNSET:
            field_dict["app_id"] = app_id
        if account_mode is not UNSET:
            field_dict["account_mode"] = account_mode

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _site_id = d.pop("site_id", UNSET)
        site_id: UUID | Unset
        if isinstance(_site_id, Unset):
            site_id = UNSET
        else:
            site_id = UUID(_site_id)

        _app_id = d.pop("app_id", UNSET)
        app_id: UUID | Unset
        if isinstance(_app_id, Unset):
            app_id = UNSET
        else:
            app_id = UUID(_app_id)

        _account_mode = d.pop("account_mode", UNSET)
        account_mode: TestingAccountMode | Unset
        if isinstance(_account_mode, Unset):
            account_mode = UNSET
        else:
            account_mode = TestingAccountMode(_account_mode)

        testing_request_create = cls(
            site_id=site_id,
            app_id=app_id,
            account_mode=account_mode,
        )

        testing_request_create.additional_properties = d
        return testing_request_create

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
