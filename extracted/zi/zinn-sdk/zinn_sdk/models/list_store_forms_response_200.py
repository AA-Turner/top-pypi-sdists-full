from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.list_store_forms_response_200_forms_item import ListStoreFormsResponse200FormsItem


T = TypeVar("T", bound="ListStoreFormsResponse200")


@_attrs_define
class ListStoreFormsResponse200:
    """
    Attributes:
        forms (list[ListStoreFormsResponse200FormsItem]):
    """

    forms: list[ListStoreFormsResponse200FormsItem]

    def to_dict(self) -> dict[str, Any]:
        forms = []
        for forms_item_data in self.forms:
            forms_item = forms_item_data.to_dict()
            forms.append(forms_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "forms": forms,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.list_store_forms_response_200_forms_item import ListStoreFormsResponse200FormsItem  # noqa: PLC0415

        d = dict(src_dict)
        forms = []
        _forms = d.pop("forms")
        for forms_item_data in _forms:
            forms_item = ListStoreFormsResponse200FormsItem.from_dict(forms_item_data)

            forms.append(forms_item)

        list_store_forms_response_200 = cls(
            forms=forms,
        )

        return list_store_forms_response_200
