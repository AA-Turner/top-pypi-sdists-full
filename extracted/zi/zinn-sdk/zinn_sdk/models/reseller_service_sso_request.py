from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="ResellerServiceSsoRequest")


@_attrs_define
class ResellerServiceSsoRequest:
    """The billing client's own details. Used only when the client organization has nobody in it yet; ignored otherwise.

    Attributes:
        client_email (str | Unset): The billing client's email address. Creates the client's account (owner of this
            client organization only) on the first sign-on. No email is sent.
        client_name (str | Unset): The billing client's name, for the account it creates.
    """

    client_email: str | Unset = UNSET
    client_name: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        client_email = self.client_email

        client_name = self.client_name

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if client_email is not UNSET:
            field_dict["client_email"] = client_email
        if client_name is not UNSET:
            field_dict["client_name"] = client_name

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        client_email = d.pop("client_email", UNSET)

        client_name = d.pop("client_name", UNSET)

        reseller_service_sso_request = cls(
            client_email=client_email,
            client_name=client_name,
        )

        return reseller_service_sso_request
