from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.page_meta import PageMeta
    from ..models.translation_document import TranslationDocument
    from ..models.translation_document_kind import TranslationDocumentKind


T = TypeVar("T", bound="TranslationDocumentList")


@_attrs_define
class TranslationDocumentList:
    """
    Attributes:
        items (list[TranslationDocument]):
        page (PageMeta):
        kinds (list[TranslationDocumentKind]): Every document family across the whole corpus (not just this page),
            family-sorted.
    """

    items: list[TranslationDocument]
    page: PageMeta
    kinds: list[TranslationDocumentKind]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        page = self.page.to_dict()

        kinds = []
        for kinds_item_data in self.kinds:
            kinds_item = kinds_item_data.to_dict()
            kinds.append(kinds_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "items": items,
                "page": page,
                "kinds": kinds,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.page_meta import PageMeta  # noqa: PLC0415
        from ..models.translation_document import TranslationDocument  # noqa: PLC0415
        from ..models.translation_document_kind import TranslationDocumentKind  # noqa: PLC0415

        d = dict(src_dict)
        items = []
        _items = d.pop("items")
        for items_item_data in _items:
            items_item = TranslationDocument.from_dict(items_item_data)

            items.append(items_item)

        page = PageMeta.from_dict(d.pop("page"))

        kinds = []
        _kinds = d.pop("kinds")
        for kinds_item_data in _kinds:
            kinds_item = TranslationDocumentKind.from_dict(kinds_item_data)

            kinds.append(kinds_item)

        translation_document_list = cls(
            items=items,
            page=page,
            kinds=kinds,
        )

        translation_document_list.additional_properties = d
        return translation_document_list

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
