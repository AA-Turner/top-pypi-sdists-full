from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="CreditAppStorePurchaseBody")


@_attrs_define
class CreditAppStorePurchaseBody:
    """
    Attributes:
        signed_transaction (str): The App Store signed transaction (JWSTransaction) from StoreKit 2.
        app_instance_id (str | Unset): The Firebase Analytics app instance id, for the GA4 purchase event.
    """

    signed_transaction: str
    app_instance_id: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        signed_transaction = self.signed_transaction

        app_instance_id = self.app_instance_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "signed_transaction": signed_transaction,
            }
        )
        if app_instance_id is not UNSET:
            field_dict["app_instance_id"] = app_instance_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        signed_transaction = d.pop("signed_transaction")

        app_instance_id = d.pop("app_instance_id", UNSET)

        credit_app_store_purchase_body = cls(
            signed_transaction=signed_transaction,
            app_instance_id=app_instance_id,
        )

        credit_app_store_purchase_body.additional_properties = d
        return credit_app_store_purchase_body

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
