from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.list_app_store_credit_packs_response_200_packs_item import ListAppStoreCreditPacksResponse200PacksItem


T = TypeVar("T", bound="ListAppStoreCreditPacksResponse200")


@_attrs_define
class ListAppStoreCreditPacksResponse200:
    """
    Attributes:
        app_account_token (UUID):
        packs (list[ListAppStoreCreditPacksResponse200PacksItem]):
    """

    app_account_token: UUID
    packs: list[ListAppStoreCreditPacksResponse200PacksItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        app_account_token = str(self.app_account_token)

        packs = []
        for packs_item_data in self.packs:
            packs_item = packs_item_data.to_dict()
            packs.append(packs_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "app_account_token": app_account_token,
                "packs": packs,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.list_app_store_credit_packs_response_200_packs_item import (
            ListAppStoreCreditPacksResponse200PacksItem,  # noqa: PLC0415
        )

        d = dict(src_dict)
        app_account_token = UUID(d.pop("app_account_token"))

        packs = []
        _packs = d.pop("packs")
        for packs_item_data in _packs:
            packs_item = ListAppStoreCreditPacksResponse200PacksItem.from_dict(packs_item_data)

            packs.append(packs_item)

        list_app_store_credit_packs_response_200 = cls(
            app_account_token=app_account_token,
            packs=packs,
        )

        list_app_store_credit_packs_response_200.additional_properties = d
        return list_app_store_credit_packs_response_200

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
